#!/usr/bin/env python3
"""Frame iOS marketing snapshots for tidytick-web (device mock + site gradient)."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Install Pillow: python3 -m pip install Pillow") from exc

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"

BG_TOP = (18, 48, 79)
BG_BOTTOM = (7, 17, 31)
ACCENT = (80, 184, 198)
GLOW = (74, 147, 255, 90)


def snapshot_path(snapshots_dir: Path, scenario: str) -> Path:
    for name in (f"{scenario}.png", f"{scenario}.phone_dark.png"):
        direct = snapshots_dir / name
        if direct.exists():
            return direct
    matches = sorted(snapshots_dir.glob(f"*{scenario}*.png"))
    if not matches:
        raise FileNotFoundError(f"No snapshot for {scenario!r} in {snapshots_dir}")
    return matches[0]


def lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def gradient(size: tuple[int, int]) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size, BG_BOTTOM)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        color = (
            lerp(BG_TOP[0], BG_BOTTOM[0], t),
            lerp(BG_TOP[1], BG_BOTTOM[1], t),
            lerp(BG_TOP[2], BG_BOTTOM[2], t),
        )
        draw.line([(0, y), (w, y)], fill=color)
    return img


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([(0, 0), size], radius=radius, fill=255)
    return mask


def place_phone(canvas: Image.Image, shot: Image.Image, center: tuple[int, int], scale: float) -> None:
    target_w = int(shot.width * scale)
    target_h = int(shot.height * scale)
    phone = shot.resize((target_w, target_h), Image.Resampling.LANCZOS)
    radius = max(28, target_w // 16)
    mask = rounded_mask((target_w, target_h), radius)
    shadow = Image.new("RGBA", (target_w + 40, target_h + 40), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 160), (20, 24, target_w + 20, target_h + 28))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    cx, cy = center
    sx = cx - (target_w + 40) // 2
    sy = cy - (target_h + 40) // 2 + 12
    canvas.alpha_composite(shadow, (sx, sy))
    px = cx - target_w // 2
    py = cy - target_h // 2
    canvas.paste(phone, (px, py), mask)
    bezel = ImageDraw.Draw(canvas)
    bezel.rounded_rectangle(
        [(px - 2, py - 2), (px + target_w + 1, py + target_h + 1)],
        radius=radius + 2,
        outline=(255, 255, 255, 40),
        width=2,
    )


def compose_feature(
    shot: Image.Image,
    out_size: tuple[int, int],
    phone_scale: float,
    phone_center: tuple[float, float],
) -> Image.Image:
    w, h = out_size
    base = gradient(out_size).convert("RGBA")
    glow = Image.new("RGBA", out_size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    cx, cy = int(w * phone_center[0]), int(h * phone_center[1])
    gdraw.ellipse([(cx - 220, cy - 260), (cx + 220, cy + 260)], fill=GLOW)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    base.alpha_composite(glow)
    place_phone(base, shot, (cx, cy), phone_scale)
    return base.convert("RGB")


def compose_usecase(
    shot: Image.Image,
    title: str,
    accent: tuple[int, int, int],
    out_size: tuple[int, int] = (720, 440),
) -> Image.Image:
    w, h = out_size
    img = gradient(out_size).convert("RGBA")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([(24, 24), (w - 24, h - 24)], radius=24, outline=(*accent, 120), width=2)
    thumb_w = int(w * 0.42)
    thumb_h = int(h * 0.72)
    thumb = shot.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
    mask = rounded_mask((thumb_w, thumb_h), 20)
    img.paste(thumb, (w - thumb_w - 48, (h - thumb_h) // 2), mask)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/SF-Pro-Rounded-Bold.otf", 34)
        sub = ImageFont.truetype("/System/Library/Fonts/Supplemental/SF-Pro-Rounded-Regular.otf", 22)
    except OSError:
        font = ImageFont.load_default()
        sub = font
    draw.text((48, 56), title, fill=(235, 243, 242), font=font)
    draw.text((48, h - 72), "TidyTick", fill=accent, font=sub)
    return img.convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--snapshots",
        type=Path,
        required=True,
        help="WebsiteMarketingSnapshotTests __Snapshots__ directory",
    )
    args = parser.parse_args()
    snap_dir = args.snapshots.expanduser().resolve()
    IMAGES.mkdir(parents=True, exist_ok=True)

    mapping = {
        "hero-checklist.png": ("marketing_hero_list", (1120, 800), 0.52, (0.58, 0.52)),
        "highlight-ai.png": ("marketing_ai_prompt", (1120, 840), 0.5, (0.55, 0.5)),
        "highlight-templates.png": ("marketing_templates", (1120, 840), 0.5, (0.55, 0.5)),
        "highlight-manual.png": ("marketing_manual_create", (1120, 840), 0.5, (0.55, 0.5)),
        "highlight-reminders.png": ("marketing_reminders", (1120, 840), 0.5, (0.55, 0.5)),
        "highlight-widgets.png": ("marketing_home", (1120, 840), 0.5, (0.55, 0.5)),
        "highlight-local.png": ("marketing_profile", (1120, 840), 0.5, (0.55, 0.5)),
        "step-describe.png": ("marketing_step_describe", (640, 480), 0.38, (0.5, 0.55)),
        "step-refine.png": ("marketing_step_refine", (640, 480), 0.38, (0.5, 0.55)),
        "step-execute.png": ("marketing_step_execute", (640, 480), 0.38, (0.5, 0.55)),
        "cta-download.png": ("marketing_hero_list", (1120, 840), 0.48, (0.45, 0.52)),
    }

    shots: dict[str, Image.Image] = {}
    for scenario in {
        "marketing_hero_list",
        "marketing_ai_prompt",
        "marketing_templates",
        "marketing_manual_create",
        "marketing_reminders",
        "marketing_home",
        "marketing_profile",
        "marketing_step_describe",
        "marketing_step_refine",
        "marketing_step_execute",
    }:
        shots[scenario] = Image.open(snapshot_path(snap_dir, scenario)).convert("RGBA")

    for filename, (scenario, size, scale, center) in mapping.items():
        out = compose_feature(shots[scenario], size, scale, center)
        out.save(IMAGES / filename, optimize=True)
        print(f"wrote {filename}")

    usecases = [
        ("usecase-moving.png", "Moving day", (255, 180, 100), "marketing_hero_list"),
        ("usecase-travel.png", "Travel packing", ACCENT, "marketing_ai_prompt"),
        ("usecase-events.png", "Events & parties", (180, 140, 255), "marketing_templates"),
        ("usecase-home.png", "Home routines", (120, 200, 160), "marketing_home"),
        ("usecase-school.png", "School & family", (255, 140, 180), "marketing_manual_create"),
        ("usecase-projects.png", "Project kickoff", (140, 180, 255), "marketing_step_refine"),
    ]
    for filename, title, accent, scenario in usecases:
        out = compose_usecase(shots[scenario], title, accent)
        out.save(IMAGES / filename, optimize=True)
        print(f"wrote {filename}")

    for legacy in IMAGES.glob("*.svg"):
        if legacy.name.startswith(("hero-", "highlight-", "step-", "usecase-", "cta-download")):
            legacy.unlink()
            print(f"removed legacy {legacy.name}")


if __name__ == "__main__":
    main()
