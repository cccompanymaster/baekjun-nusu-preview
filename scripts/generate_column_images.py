"""Create deterministic, article-specific photo files for every column.

The site keeps a small, vetted photo library per leak type. Each scheduled
column receives four separate 4:3 files derived from that type's four scenes,
with a deterministic crop and treatment based on the article slug. This keeps
the article assets stable across GitHub Actions runs while preventing one
article's photo paths from being reused by another article.
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "content" / "columns.json"
BASE_DIR = ROOT / "assets" / "img" / "columns"
OUT_DIR = BASE_DIR / "articles"
MANIFEST_PATH = ROOT / "content" / "column-image-manifest.json"
TARGET_SIZE = (1200, 900)


def crop_box(width: int, height: int, rng: random.Random) -> tuple[int, int, int, int]:
    target_ratio = TARGET_SIZE[0] / TARGET_SIZE[1]
    if width / height > target_ratio:
        base_height = height
        base_width = int(height * target_ratio)
    else:
        base_width = width
        base_height = int(width / target_ratio)

    zoom = 0.82 + rng.random() * 0.16
    crop_width = max(32, int(base_width * zoom))
    crop_height = max(32, int(base_height * zoom))
    focus_x = int(width * (0.2 + rng.random() * 0.6))
    focus_y = int(height * (0.2 + rng.random() * 0.6))
    left = min(max(0, focus_x - crop_width // 2), width - crop_width)
    top = min(max(0, focus_y - crop_height // 2), height - crop_height)
    return left, top, left + crop_width, top + crop_height


def make_variant(source: Path, destination: Path, seed: int) -> str:
    rng = random.Random(seed)
    with Image.open(source) as source_image:
        image = source_image.convert("RGB")
    image = image.crop(crop_box(*image.size, rng)).resize(TARGET_SIZE, Image.Resampling.LANCZOS)
    if rng.random() < 0.5:
        image = ImageOps.mirror(image)
    image = ImageEnhance.Brightness(image).enhance(0.94 + rng.random() * 0.12)
    image = ImageEnhance.Contrast(image).enhance(0.94 + rng.random() * 0.12)
    image = ImageEnhance.Color(image).enhance(0.96 + rng.random() * 0.08)
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, "WEBP", quality=86, method=6)
    return hashlib.sha256(destination.read_bytes()).hexdigest()


def main() -> None:
    entries = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    manifest: list[dict] = []
    hashes: set[str] = set()

    for item in entries:
        images = []
        for slot in range(1, 5):
            source = BASE_DIR / f'{item["topic"]}-{slot:02d}.webp'
            destination = OUT_DIR / f'{item["slug"]}-{slot:02d}.webp'
            seed = int(hashlib.sha256(f'{item["slug"]}:{slot}'.encode()).hexdigest()[:16], 16)
            digest = make_variant(source, destination, seed)
            if digest in hashes:
                raise RuntimeError(f"duplicate generated photo bytes: {destination}")
            hashes.add(digest)
            images.append({
                "path": f"/assets/img/columns/articles/{destination.name}",
                "source": f"/assets/img/columns/{source.name}",
                "slot": slot,
                "sha256": digest,
            })
        manifest.append({"slug": item["slug"], "topic": item["topic"], "images": images})

    MANIFEST_PATH.write_text(json.dumps({
        "generated_from": "topic photo library",
        "target_size": {"width": TARGET_SIZE[0], "height": TARGET_SIZE[1]},
        "article_count": len(entries),
        "image_count": len(hashes),
        "articles": manifest,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"generated {len(hashes)} article-specific photos for {len(entries)} columns")


if __name__ == "__main__":
    main()
