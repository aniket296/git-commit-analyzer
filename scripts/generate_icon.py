"""Programmatic generator for assets/app_icon.ico in Deep Steel-Navy & Electric Cobalt-Amber."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw


# Project Visual Identity Palette
BG_NAVY = (15, 23, 42, 255)        # #0F172A
CARD_SLATE = (30, 41, 59, 255)     # #1E293B
BORDER_SLATE = (51, 65, 85, 255)   # #334155
COBALT = (59, 130, 246, 255)       # #3B82F6
COBALT_GLOW = (96, 165, 250, 255)  # #60A5FA
AMBER = (245, 158, 11, 255)        # #F59E0B
AMBER_LIGHT = (252, 211, 77, 255)  # #FCD34D
EMERALD = (16, 185, 129, 255)      # #10B981
TEXT_WHITE = (248, 250, 252, 255)  # #F8FAFC


def render_icon(size: int = 512) -> Image.Image:
    """Render a crisp commit-branch analytics emblem at high resolution."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(size * 0.05)
    radius = int(size * 0.22)

    # Outer rounded square (Deep Steel-Navy)
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=BG_NAVY,
        outline=BORDER_SLATE,
        width=max(2, int(size * 0.02)),
    )

    # Inner subtle card highlight
    inner_pad = int(size * 0.11)
    draw.rounded_rectangle(
        [inner_pad, inner_pad, size - inner_pad, size - inner_pad],
        radius=int(size * 0.16),
        fill=CARD_SLATE,
    )

    # Subtle background analytics bars at bottom-right
    bar_bottom = int(size * 0.80)
    bar_w = int(size * 0.055)
    bar_gap = int(size * 0.025)
    bar_heights = [0.14, 0.24, 0.19, 0.31]
    bar_x0 = int(size * 0.56)
    for idx, frac in enumerate(bar_heights):
        bx0 = bar_x0 + idx * (bar_w + bar_gap)
        by0 = bar_bottom - int(size * frac)
        color = AMBER if idx == 3 else (45, 70, 110, 220)
        draw.rounded_rectangle(
            [bx0, by0, bx0 + bar_w, bar_bottom],
            radius=max(2, int(size * 0.014)),
            fill=color,
        )

    # Main vertical Git trunk (Electric Cobalt)
    line_w = max(4, int(size * 0.052))
    trunk_x = int(size * 0.30)
    top_y = int(size * 0.24)
    mid_y = int(size * 0.50)
    bot_y = int(size * 0.76)

    draw.line([(trunk_x, top_y), (trunk_x, bot_y)], fill=COBALT, width=line_w)

    # Feature branch curving out to the right (Amber)
    branch_x = int(size * 0.62)
    branch_y = int(size * 0.34)
    # Smooth 2-segment diagonal + vertical connector
    elbow_x = int(size * 0.50)
    elbow_y = int(size * 0.48)
    draw.line(
        [(trunk_x, bot_y - int(size * 0.10)), (elbow_x, elbow_y), (branch_x, branch_y)],
        fill=AMBER,
        width=line_w,
        joint="curve",
    )

    # Commit nodes with crisp inner ring
    def draw_node(cx: int, cy: int, outer_color: tuple[int, int, int, int], inner_color: tuple[int, int, int, int]) -> None:
        r_outer = int(size * 0.085)
        r_inner = int(size * 0.042)
        draw.ellipse(
            [cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
            fill=outer_color,
            outline=BG_NAVY,
            width=max(2, int(size * 0.018)),
        )
        draw.ellipse(
            [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
            fill=inner_color,
        )

    draw_node(trunk_x, top_y, COBALT_GLOW, TEXT_WHITE)
    draw_node(trunk_x, mid_y, COBALT, TEXT_WHITE)
    draw_node(trunk_x, bot_y, EMERALD, TEXT_WHITE)
    draw_node(branch_x, branch_y, AMBER, AMBER_LIGHT)

    return img


def generate_icon(output_path: Path | None = None) -> Path:
    """Generate multi-resolution Windows .ico file and return its path."""
    project_root = Path(__file__).resolve().parent.parent
    target = output_path or (project_root / "assets" / "app_icon.ico")
    target.parent.mkdir(parents=True, exist_ok=True)

    master = render_icon(512)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.save(target, format="ICO", sizes=sizes)
    return target


if __name__ == "__main__":
    out = generate_icon()
    print(f"Generated icon: {out}")
