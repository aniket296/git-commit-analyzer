"""Zero-dependency local Git log --numstat and branch/tag metadata extractor."""

from __future__ import annotations

import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

from src.models.git_models import CommitRecord, FileChange, RepoMetadata


RECORD_SEP = "\x1e"
FIELD_SEP = "\x1f"

# Shorthand relative date patterns like "30d", "12w", "6m", "1y"
_RELATIVE_DATE_RE = re.compile(r"^(\d+)\s*([dwmy])$", re.IGNORECASE)
_UNIT_MAP = {"d": "days", "w": "weeks", "m": "months", "y": "years"}


class GitParserError(RuntimeError):
    """Raised when a target directory is not a valid Git repository or git fails."""


def normalize_since_spec(since: str | None) -> str | None:
    """Convert shorthand windows like '30d' or '6m' into git-compatible '--since' expressions."""
    if not since:
        return None
    cleaned = since.strip()
    if not cleaned or cleaned.lower() in {"all", "0", "0d", "none"}:
        return None
    match = _RELATIVE_DATE_RE.match(cleaned)
    if match:
        amount, unit = match.group(1), match.group(2).lower()
        return f"{amount} {_UNIT_MAP[unit]} ago"
    return cleaned


def _run_git_command(repo_path: Path, args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        return subprocess.run(
            ["git", *args],
            cwd=str(repo_path),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=check,
            creationflags=creationflags,
        )
    except FileNotFoundError as exc:
        raise GitParserError("Git executable was not found on PATH. Please install Git for Windows.") from exc
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or "").strip()
        raise GitParserError(f"Git command failed ({' '.join(args[:3])}): {stderr or exc}") from exc


def validate_git_repo(repo_path: str | Path) -> Path:
    """Verify the path exists and resides inside a valid Git working tree or bare repo."""
    target = Path(repo_path).expanduser().resolve()
    if not target.exists():
        raise GitParserError(f"Repository path does not exist: {target}")
    if not target.is_dir():
        raise GitParserError(f"Repository path is not a directory: {target}")

    proc = _run_git_command(target, ["rev-parse", "--is-inside-work-tree"], check=False)
    if proc.returncode == 0 and proc.stdout.strip().lower() == "true":
        top = _run_git_command(target, ["rev-parse", "--show-toplevel"], check=False)
        if top.returncode == 0 and top.stdout.strip():
            return Path(top.stdout.strip()).resolve()
        return target

    bare = _run_git_command(target, ["rev-parse", "--is-bare-repository"], check=False)
    if bare.returncode == 0 and bare.stdout.strip().lower() == "true":
        return target

    raise GitParserError(f"Not a Git repository: {target}")


def extract_repo_metadata(repo_path: str | Path) -> RepoMetadata:
    """Extract current branch, local branches, tags, and remote URL."""
    root = validate_git_repo(repo_path)

    branch_proc = _run_git_command(root, ["rev-parse", "--abbrev-ref", "HEAD"], check=False)
    current_branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 and branch_proc.stdout.strip() else "HEAD"

    branches_proc = _run_git_command(
        root,
        ["for-each-ref", "--format=%(refname:short)", "refs/heads"],
        check=False,
    )
    branches = [line.strip() for line in branches_proc.stdout.splitlines() if line.strip()]
    if current_branch and current_branch != "HEAD" and current_branch not in branches:
        branches.insert(0, current_branch)

    tags_proc = _run_git_command(root, ["tag", "--sort=-creatordate"], check=False)
    tags = [line.strip() for line in tags_proc.stdout.splitlines() if line.strip()]

    remote_proc = _run_git_command(root, ["config", "--get", "remote.origin.url"], check=False)
    remote_url = remote_proc.stdout.strip() if remote_proc.returncode == 0 else ""

    return RepoMetadata(
        repo_path=str(root),
        repo_name=root.name,
        current_branch=current_branch,
        branches=branches,
        tags=tags,
        remote_url=remote_url,
    )


def _parse_refs(raw_refs: str) -> tuple[str, ...]:
    if not raw_refs.strip():
        return ()
    parts: list[str] = []
    for item in raw_refs.split(","):
        cleaned = item.strip()
        if cleaned:
            parts.append(cleaned)
    return tuple(parts)


def _parse_numstat_line(line: str) -> FileChange | None:
    """Parse a single `git log --numstat` line into a FileChange."""
    parts = line.split("\t")
    if len(parts) < 3:
        return None
    ins_raw, del_raw = parts[0].strip(), parts[1].strip()
    file_path = "\t".join(parts[2:]).strip()
    if not file_path:
        return None

    if ins_raw == "-" or del_raw == "-":
        return FileChange(path=file_path, insertions=0, deletions=0, is_binary=True)

    try:
        ins = int(ins_raw)
        dels = int(del_raw)
    except ValueError:
        return None
    return FileChange(path=file_path, insertions=ins, deletions=dels, is_binary=False)


def parse_git_log_output(raw_output: str) -> list[CommitRecord]:
    """Parse raw `git log --numstat` output delimited by RECORD_SEP and FIELD_SEP."""
    if not raw_output or not raw_output.strip():
        return []

    commits: list[CommitRecord] = []
    blocks = raw_output.split(RECORD_SEP)

    for block in blocks:
        if not block.strip():
            continue
        lines = block.splitlines()
        header = ""
        numstat_start = 0
        for idx, line in enumerate(lines):
            if FIELD_SEP in line:
                header = line
                numstat_start = idx + 1
                break
        if not header:
            continue

        fields = header.split(FIELD_SEP)
        if len(fields) < 8:
            continue

        commit_hash = fields[0].strip()
        short_hash = fields[1].strip()
        author_name = fields[2].strip() or "Unknown"
        author_email = fields[3].strip().lower()
        iso_date = fields[4].strip()
        parent_raw = fields[5].strip()
        refs_raw = fields[6].strip()
        subject = FIELD_SEP.join(fields[7:]).strip()

        try:
            timestamp = datetime.fromisoformat(iso_date)
        except ValueError:
            continue

        parent_hashes = tuple(p for p in parent_raw.split() if p)
        refs = _parse_refs(refs_raw)

        file_changes: list[FileChange] = []
        for stat_line in lines[numstat_start:]:
            if not stat_line.strip():
                continue
            fc = _parse_numstat_line(stat_line)
            if fc is not None:
                file_changes.append(fc)

        commits.append(
            CommitRecord(
                commit_hash=commit_hash,
                short_hash=short_hash,
                author_name=author_name,
                author_email=author_email,
                timestamp=timestamp,
                subject=subject,
                refs=refs,
                parent_hashes=parent_hashes,
                files=tuple(file_changes),
            )
        )

    return commits


def parse_git_commits(
    repo_path: str | Path,
    *,
    since: str | None = None,
    until: str | None = None,
    author: str | None = None,
    branch: str | None = None,
    max_commits: int = 0,
    include_merges: bool = True,
) -> tuple[RepoMetadata, list[CommitRecord]]:
    """Extract repository metadata and parsed commit records using `git log --numstat`."""
    root = validate_git_repo(repo_path)
    metadata = extract_repo_metadata(root)

    pretty_fmt = (
        f"%x1e%H%x1f%h%x1f%aN%x1f%aE%x1f%aI%x1f%P%x1f%D%x1f%s"
    )
    cmd = ["log", "--numstat", "--date=iso-strict", f"--pretty=format:{pretty_fmt}"]

    if not include_merges:
        cmd.append("--no-merges")

    normalized_since = normalize_since_spec(since)
    if normalized_since:
        cmd.append(f"--since={normalized_since}")

    if until and until.strip():
        cmd.append(f"--until={until.strip()}")

    if author and author.strip() and author.strip().lower() != "all":
        cmd.append(f"--author={author.strip()}")

    if max_commits and max_commits > 0:
        cmd.append(f"--max-count={max_commits}")

    if branch and branch.strip() and branch.strip().lower() not in {"all", "all branches"}:
        cmd.append(branch.strip())
    elif branch and branch.strip().lower() in {"all", "all branches"}:
        cmd.append("--all")

    proc = _run_git_command(root, cmd, check=False)
    if proc.returncode != 0:
        stderr = (proc.stderr or "").lower()
        # Handle brand-new repo with zero commits gracefully
        if "does not have any commits yet" in stderr or "bad default revision" in stderr:
            return metadata, []
        raise GitParserError(f"Failed to read git log: {proc.stderr.strip()}")

    commits = parse_git_log_output(proc.stdout)
    return metadata, commits
