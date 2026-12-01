from pathlib import Path

import cv2 as cv

ROOT = Path(__file__).resolve().parent


def split():
    for ty in range(16):
        crops = ROOT / ("top" if ty < 8 else "bottom") / "crops"
        crops.mkdir(parents=True, exist_ok=True)
        for tx in range(16):
            directory = ROOT / ("left" if tx < 8 else "right") / "tiles"
            tile = cv.imread(str(directory / f"{tx}_{ty}.jpg"))
            if tile is None or tile.shape != (512, 512, 3):
                raise ValueError(f"Ongeldige tegel {tx},{ty}")
            for dy in range(2):
                for dx in range(2):
                    row, col = 2 * ty + dy, 2 * tx + dx
                    crop = tile[dy * 256:(dy + 1) * 256, dx * 256:(dx + 1) * 256]
                    path = crops / f"r{row:02d}_c{col:02d}.png"
                    if not cv.imwrite(str(path), crop):
                        raise OSError(path)


if __name__ == "__main__":
    split()
