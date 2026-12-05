"""Generate a small authorized synthetic test dataset for local pipeline verification."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "dataset" / "demo_faces"


def create_synthetic_portrait(seed: int, label: str, tint: tuple[int, int, int]) -> np.ndarray:
    """Render a stylized high-contrast frontal portrait image for smoke testing."""
    rng = np.random.default_rng(seed)
    img = np.full((360, 360, 3), 235, dtype=np.uint8)
    # Subtle textured background
    noise = rng.integers(-6, 7, size=(360, 360, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Head oval
    cv2.ellipse(img, (180, 175), (82, 108), 0, 0, 360, tint, -1)
    # Hair arc
    cv2.ellipse(img, (180, 108), (84, 52), 0, 180, 360, (45, 38, 34), -1)
    # Eyes (sclera + iris)
    cv2.circle(img, (148, 155), 11, (250, 250, 250), -1)
    cv2.circle(img, (212, 155), 11, (250, 250, 250), -1)
    cv2.circle(img, (148, 155), 5, (30, 30, 30), -1)
    cv2.circle(img, (212, 155), 5, (30, 30, 30), -1)
    # Eyebrows
    cv2.line(img, (132, 136), (164, 134), (40, 32, 28), 4)
    cv2.line(img, (196, 134), (228, 136), (40, 32, 28), 4)
    # Nose bridge & tip
    cv2.line(img, (180, 155), (180, 195), (140, 110, 95), 3)
    cv2.ellipse(img, (180, 198), (12, 6), 0, 0, 180, (130, 100, 88), 2)
    # Mouth
    cv2.ellipse(img, (180, 232), (24, 9), 0, 0, 180, (120, 65, 72), 3)

    cv2.putText(img, label, (14, 342), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (70, 70, 70), 1)
    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    samples = [
        ("demo_rahul_1.jpg", 11, "DEMO-CSE-001", (175, 196, 224)),
        ("demo_priya_1.jpg", 22, "DEMO-ECE-002", (166, 186, 218)),
    ]
    for filename, seed, label, tint in samples:
        frame = create_synthetic_portrait(seed, label, tint)
        target = OUT_DIR / filename
        cv2.imwrite(str(target), frame)
        print(f"Wrote {target}")


if __name__ == "__main__":
    main()
