"""Synthetic multi-author local Git repository seeder for demos and automated tests."""

from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _run_git(
    repo_dir: Path,
    args: list[str],
    *,
    author_name: str | None = None,
    author_email: str | None = None,
    commit_dt: datetime | None = None,
) -> str:
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    if author_name:
        env["GIT_AUTHOR_NAME"] = author_name
        env["GIT_COMMITTER_NAME"] = author_name
    if author_email:
        env["GIT_AUTHOR_EMAIL"] = author_email
        env["GIT_COMMITTER_EMAIL"] = author_email
    if commit_dt:
        iso = commit_dt.isoformat()
        env["GIT_AUTHOR_DATE"] = iso
        env["GIT_COMMITTER_DATE"] = iso

    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo_dir),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
        creationflags=creationflags,
    )
    return proc.stdout.strip()


def seed_demo_repository(target_dir: Path, *, overwrite: bool = True, anchor_dt: datetime | None = None) -> Path:
    """Create a realistic local multi-author Git repository with branches, tags, merges, and hotspots.

    Returns the resolved Path to the initialized repository.
    """
    repo_dir = Path(target_dir).resolve()
    if repo_dir.exists() and overwrite:
        def _handle_readonly(func, path, _exc_info):
            os.chmod(path, 0o777)
            func(path)

        shutil.rmtree(repo_dir, onerror=_handle_readonly)

    repo_dir.mkdir(parents=True, exist_ok=True)
    _run_git(repo_dir, ["init", "-b", "main"])
    _run_git(repo_dir, ["config", "user.name", "Alice Mercer"])
    _run_git(repo_dir, ["config", "user.email", "alice@example.com"])

    now = anchor_dt or datetime.now(timezone.utc).replace(minute=15, second=0, microsecond=0)

    authors = {
        "alice": ("Alice Mercer", "alice@example.com"),
        "bob": ("Bob Chen", "bob@example.com"),
        "carol": ("Carol Patel", "carol@example.com"),
        "dave": ("Dave Alvarez", "dave@example.com"),
    }

    def write_lines(rel_path: str, lines: list[str]) -> None:
        p = repo_dir / rel_path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def commit(who: str, days_ago: int, hour: int, message: str) -> None:
        name, email = authors[who]
        dt = (now - timedelta(days=days_ago)).replace(hour=hour, minute=20, second=0)
        _run_git(repo_dir, ["add", "-A"])
        _run_git(
            repo_dir,
            ["commit", "-m", message],
            author_name=name,
            author_email=email,
            commit_dt=dt,
        )

    # 1. Initial project scaffold (35 days ago)
    write_lines("README.md", ["# Nova Checkout Service", "", "Core billing & payment engine."])
    write_lines(
        "src/checkout.py",
        [
            "def calculate_total(items: list[float], tax: float = 0.08) -> float:",
            "    subtotal = sum(items)",
            "    return round(subtotal * (1 + tax), 2)",
        ],
    )
    write_lines(
        "src/auth.py",
        [
            "def verify_token(token: str) -> bool:",
            "    return bool(token and token.startswith('tok_'))",
        ],
    )
    commit("alice", 35, 10, "feat(core): bootstrap checkout and auth modules")
    _run_git(repo_dir, ["tag", "v0.1.0"])

    # 2. Add discount logic to checkout.py (hotspot candidate)
    write_lines(
        "src/checkout.py",
        [
            "def apply_discount(subtotal: float, pct: float) -> float:",
            "    if pct <= 0 or pct >= 1:",
            "        return subtotal",
            "    return round(subtotal * (1 - pct), 2)",
            "",
            "def calculate_total(items: list[float], tax: float = 0.08, discount: float = 0.0) -> float:",
            "    subtotal = apply_discount(sum(items), discount)",
            "    return round(subtotal * (1 + tax), 2)",
        ],
    )
    commit("alice", 30, 14, "feat(checkout): add percentage discount support")

    # 3. Bob adds ledger service + binary logo fixture
    write_lines(
        "src/ledger.py",
        [f"LEDGER_RULE_{i} = {i * 10}" for i in range(1, 25)]
        + [
            "def record_entry(amount: float, currency: str = 'USD') -> dict:",
            "    return {'amount': amount, 'currency': currency}",
        ],
    )
    bin_path = repo_dir / "assets" / "logo.bin"
    bin_path.parent.mkdir(parents=True, exist_ok=True)
    bin_path.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x01\x02\x03")
    commit("bob", 26, 11, "feat(ledger): add ledger recorder and binary logo asset")

    # 4. Bugfix in checkout.py
    write_lines(
        "src/checkout.py",
        [
            "def apply_discount(subtotal: float, pct: float) -> float:",
            "    if pct <= 0 or pct > 0.95:",
            "        return subtotal",
            "    return round(subtotal * (1 - pct), 2)",
            "",
            "def calculate_total(items: list[float], tax: float = 0.08, discount: float = 0.0) -> float:",
            "    clean_items = [max(0.0, x) for x in items]",
            "    subtotal = apply_discount(sum(clean_items), discount)",
            "    return round(subtotal * (1 + tax), 2)",
        ],
    )
    commit("alice", 22, 16, "fix(checkout): guard against negative item prices and 100% discounts")

    # 5. Carol creates feature branch for fraud checks
    _run_git(repo_dir, ["checkout", "-b", "feature/fraud-shield"])
    write_lines(
        "src/fraud.py",
        [
            "MAX_SAFE_AMOUNT = 10000.0",
            "",
            "def is_suspicious(amount: float, country: str) -> bool:",
            "    if amount > MAX_SAFE_AMOUNT:",
            "        return True",
            "    return country not in {'US', 'CA', 'GB', 'DE', 'IN'}",
        ],
    )
    commit("carol", 18, 15, "feat(fraud): implement initial fraud screening rules")

    # 6. Alice continues on main
    _run_git(repo_dir, ["checkout", "main"])
    write_lines(
        "src/checkout.py",
        [
            "from decimal import Decimal, ROUND_HALF_UP",
            "",
            "def apply_discount(subtotal: float, pct: float) -> float:",
            "    if pct <= 0 or pct > 0.95:",
            "        return subtotal",
            "    return float((Decimal(str(subtotal)) * (Decimal('1') - Decimal(str(pct)))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))",
            "",
            "def calculate_total(items: list[float], tax: float = 0.08, discount: float = 0.0) -> float:",
            "    clean_items = [max(0.0, x) for x in items]",
            "    subtotal = apply_discount(sum(clean_items), discount)",
            "    total = Decimal(str(subtotal)) * (Decimal('1') + Decimal(str(tax)))",
            "    return float(total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))",
        ],
    )
    commit("alice", 15, 10, "fix(checkout): switch totals to Decimal rounding to fix cent drift")

    # 7. Merge feature/fraud-shield into main (creates a real merge commit)
    merge_dt = (now - timedelta(days=14)).replace(hour=14, minute=45, second=0)
    _run_git(
        repo_dir,
        ["merge", "--no-ff", "feature/fraud-shield", "-m", "merge: integrate feature/fraud-shield into main"],
        author_name=authors["alice"][0],
        author_email=authors["alice"][1],
        commit_dt=merge_dt,
    )

    # 8. Bob refactors auth + adds tests
    write_lines(
        "src/auth.py",
        [
            "import hashlib",
            "",
            "def hash_token(token: str) -> str:",
            "    return hashlib.sha256(token.encode('utf-8')).hexdigest()",
            "",
            "def verify_token(token: str) -> bool:",
            "    return bool(token and token.startswith('tok_') and len(token) >= 12)",
        ],
    )
    write_lines(
        "tests/test_checkout.py",
        [
            "def test_placeholder():",
            "    assert 1 + 1 == 2",
        ],
    )
    commit("bob", 11, 9, "refactor(auth): strengthen token length validation and hashing")

    # 9. Dave fixes bug in checkout.py (high churn touch)
    write_lines(
        "src/checkout.py",
        [
            "from decimal import Decimal, ROUND_HALF_UP",
            "",
            "DEFAULT_TAX_RATE = Decimal('0.08')",
            "",
            "def apply_discount(subtotal: float, pct: float) -> float:",
            "    if pct <= 0 or pct > 0.95:",
            "        return subtotal",
            "    val = Decimal(str(subtotal)) * (Decimal('1') - Decimal(str(pct)))",
            "    return float(val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))",
            "",
            "def calculate_total(items: list[float], tax: float = 0.08, discount: float = 0.0) -> float:",
            "    if not items:",
            "        return 0.0",
            "    clean_items = [max(0.0, x) for x in items]",
            "    subtotal = apply_discount(sum(clean_items), discount)",
            "    rate = Decimal(str(tax)) if tax >= 0 else DEFAULT_TAX_RATE",
            "    total = Decimal(str(subtotal)) * (Decimal('1') + rate)",
            "    return float(total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))",
        ],
    )
    commit("dave", 7, 17, "fix(checkout): handle empty cart and negative tax rate safely")

    # 10. Carol updates fraud & docs
    write_lines(
        "src/fraud.py",
        [
            "MAX_SAFE_AMOUNT = 15000.0",
            "ALLOWED_COUNTRIES = {'US', 'CA', 'GB', 'DE', 'IN', 'AU', 'SG'}",
            "",
            "def is_suspicious(amount: float, country: str) -> bool:",
            "    if amount <= 0 or amount > MAX_SAFE_AMOUNT:",
            "        return True",
            "    return country.upper() not in ALLOWED_COUNTRIES",
        ],
    )
    commit("carol", 5, 13, "fix(fraud): normalize country codes and reject non-positive amounts")

    # 11. Consecutive streak commits by Alice (days 3, 2, 1)
    write_lines(
        "src/metrics_exporter.py",
        [f"METRIC_KEY_{i} = 'metric_{i}'" for i in range(1, 18)],
    )
    commit("alice", 3, 11, "feat(telemetry): add checkout telemetry key definitions")

    write_lines(
        "src/checkout.py",
        [
            "from decimal import Decimal, ROUND_HALF_UP",
            "",
            "DEFAULT_TAX_RATE = Decimal('0.08')",
            "",
            "def apply_discount(subtotal: float, pct: float) -> float:",
            "    if pct <= 0 or pct > 0.95:",
            "        return subtotal",
            "    val = Decimal(str(subtotal)) * (Decimal('1') - Decimal(str(pct)))",
            "    return float(val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))",
            "",
            "def calculate_total(items: list[float], tax: float = 0.08, discount: float = 0.0, currency: str = 'USD') -> float:",
            "    if not items:",
            "        return 0.0",
            "    clean_items = [max(0.0, x) for x in items]",
            "    subtotal = apply_discount(sum(clean_items), discount)",
            "    rate = Decimal(str(tax)) if tax >= 0 else DEFAULT_TAX_RATE",
            "    total = Decimal(str(subtotal)) * (Decimal('1') + rate)",
            "    return float(total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))",
        ],
    )
    commit("alice", 2, 14, "feat(checkout): accept optional currency parameter")

    write_lines(
        "README.md",
        [
            "# Nova Checkout Service",
            "",
            "Core billing, fraud screening, and payment engine.",
            "",
            "## Modules",
            "- `src/checkout.py`",
            "- `src/fraud.py`",
            "- `src/auth.py`",
            "- `src/ledger.py`",
        ],
    )
    commit("bob", 1, 10, "docs(readme): document checkout and fraud modules")
    _run_git(repo_dir, ["tag", "v1.0.0"])

    return repo_dir
