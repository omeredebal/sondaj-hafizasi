"""Üst klasördeki app-logo.jpg dosyasından web marka ikonu ve favicon varlıklarını üretir."""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw


def generate_logo_assets(src_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(src_path).convert("RGBA")
    w, h = im.size
    px = im.load()
    assert px is not None

    corners = [px[4, 4], px[w - 5, 4], px[4, h - 5], px[w - 5, h - 5]]
    bg_r = sum(c[0] for c in corners) / 4.0
    bg_g = sum(c[1] for c in corners) / 4.0
    bg_b = sum(c[2] for c in corners) / 4.0

    def color_dist(r: int, g: int, b: int) -> float:
        return ((r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2) ** 0.5

    min_x, min_y, max_x, max_y = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            r, g, b, _ = px[x, y]
            if color_dist(r, g, b) > 32:
                if x < min_x: min_x = x
                if y < min_y: min_y = y
                if x > max_x: max_x = x
                if y > max_y: max_y = y

    pad = 6
    crop_box = (max(0, min_x - pad), max(0, min_y - pad), min(w, max_x + pad + 1), min(h, max_y + pad + 1))
    cropped = im.crop(crop_box)
    cw, ch = cropped.size
    cpx = cropped.load()
    assert cpx is not None

    # Dış sınırdan BFS flood-fill ile dış arka planı ayır (iç beyaz çizgiler korunur)
    visited = [[False] * cw for _ in range(ch)]
    q: deque[tuple[int, int]] = deque()
    for x in range(cw):
        q.append((x, 0))
        q.append((x, ch - 1))
    for y in range(ch):
        q.append((0, y))
        q.append((cw - 1, y))

    bg_mask = [[False] * cw for _ in range(ch)]
    while q:
        x, y = q.popleft()
        if visited[y][x]:
            continue
        visited[y][x] = True
        r, g, b, _ = cpx[x, y]
        if color_dist(r, g, b) < 38:
            bg_mask[y][x] = True
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < cw and 0 <= ny < ch and not visited[ny][nx]:
                    q.append((nx, ny))

    for y in range(ch):
        for x in range(cw):
            r, g, b, _ = cpx[x, y]
            if bg_mask[y][x]:
                cpx[x, y] = (255, 255, 255, 0)
            else:
                d = color_dist(r, g, b)
                adj_bg = any(
                    0 <= nx < cw and 0 <= ny < ch and bg_mask[ny][nx]
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                )
                if adj_bg and d < 95:
                    alpha = int(max(0, min(255, (d - 22) / (95 - 22) * 255)))
                    cpx[x, y] = (r, g, b, alpha)
                elif d < 26:
                    cpx[x, y] = (255, 255, 255, 255)

    bbox = cropped.getbbox()
    assert bbox is not None
    trimmed = cropped.crop(bbox)

    def fit_into_square(img: Image.Image, size: int, padding_ratio: float, bg_rgba=None, corner_radius_ratio: float = 0.0) -> Image.Image:
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        if bg_rgba is not None:
            mask = Image.new("L", (size, size), 0)
            draw = ImageDraw.Draw(mask)
            draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * corner_radius_ratio), fill=255)
            bg = Image.new("RGBA", (size, size), bg_rgba)
            canvas.paste(bg, (0, 0), mask)

        inner = int(size * (1.0 - 2.0 * padding_ratio))
        scale = min(inner / img.width, inner / img.height)
        nw = max(1, int(round(img.width * scale)))
        nh = max(1, int(round(img.height * scale)))
        resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.alpha_composite(resized, ((size - nw) // 2, (size - nh) // 2))
        return canvas

    fit_into_square(trimmed, 256, 0.04, bg_rgba=None).save(out_dir / "logo-mark.png", optimize=True)
    fit_into_square(trimmed, 64, 0.10, bg_rgba=(255, 255, 255, 255), corner_radius_ratio=0.22).save(out_dir / "favicon.png", optimize=True)
    fit_into_square(trimmed, 180, 0.10, bg_rgba=(255, 255, 255, 255), corner_radius_ratio=0.22).save(out_dir / "apple-touch-icon.png", optimize=True)
    fit_into_square(trimmed, 128, 0.10, bg_rgba=(255, 255, 255, 255), corner_radius_ratio=0.22).save(
        out_dir / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)]
    )
    print(f"Güncellendi ({trimmed.width}x{trimmed.height}): {out_dir}")


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    default_src = project_root.parent / "app-logo.jpg"
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else default_src
    generate_logo_assets(src, project_root / "src" / "web" / "assets")
