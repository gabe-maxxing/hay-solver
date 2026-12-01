from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).parent
SIZE = 512
X_OFFSET = 0


def read_image():
    image = np.empty((8192, 4096, 3), np.uint8)
    for y in range(16):
        for x in range(8):
            tile = cv.imread(str(ROOT / "tiles" / f"{x + X_OFFSET}_{y}.jpg"))
            if tile is None or tile.shape != (SIZE, SIZE, 3):
                raise ValueError(f"Ongeldige tegel {x + X_OFFSET},{y}")
            image[y * SIZE:(y + 1) * SIZE, x * SIZE:(x + 1) * SIZE] = tile
    return image


def peaks(values, reason, count=35):
    values = values.copy()
    result = []
    for _ in range(count):
        _, score, _, (x, y) = cv.minMaxLoc(values)
        if score <= 0:
            break
        result.append((x, y, score, reason))
        values[max(0, y - 64):y + 65, max(0, x - 64):x + 65] = 0
    return result


def recursive(hsv, gray, edges, orange, exotic):
    hue, sat, _ = cv.split(hsv)
    features = [(hue // 10 == i) for i in np.unique(hue // 10)]
    features.extend([sat / 255, orange, edges / 255, exotic, gray / 255, (gray / 255)**2])
    grid = np.stack([cv.resize(f.astype(np.float32), (128, 256), interpolation=cv.INTER_AREA) for f in features])
    del features
    grid[-2] = np.maximum(0, grid[-1] - grid[-2]**2)
    grid = grid[:-1]
    center = np.median(grid, axis=(1, 2), keepdims=True)
    spread = np.maximum(0.005, np.median(np.abs(grid - center), axis=(1, 2), keepdims=True) * 1.4826)
    deviation = np.abs((grid - center) / spread).mean(axis=0)
    deviation += 0.1 * exotic.reshape(256, 32, 128, 32).sum(axis=(1, 3))
    result = []

    def split(x, y, w, h):
        if w == h == 1:
            block = exotic[y*32:(y+1)*32, x*32:(x+1)*32]
            _, _, _, (dx, dy) = cv.minMaxLoc(block)
            result.append((32*x + dx, 32*y + dy, float(deviation[y, x]), "afwijkend 32px-blok"))
            return
        widths = [w // 2, w - w // 2] if w > 1 else [w]
        heights = [h // 2, h - h // 2] if h > 1 else [h]
        quadrants = []
        for j, bh in enumerate(heights):
            for i, bw in enumerate(widths):
                bx, by = x + sum(widths[:i]), y + sum(heights[:j])
                area = deviation[by:by+bh, bx:bx+bw]
                quadrants.append((float(area.max() + area.mean()), bx, by, bw, bh))
        for _, bx, by, bw, bh in sorted(quadrants, reverse=True)[:2]:
            split(bx, by, bw, bh)

    split(0, 0, 128, 256)
    return result


def line_scan(gray, edges, exotic):
    result = []
    for y in range(0, gray.shape[0], SIZE):
        for x in range(0, gray.shape[1], SIZE):
            left, top = max(0, x - 64), max(0, y - 64)
            tile = edges[top:y+SIZE+64, left:x+SIZE+64]
            lines = cv.HoughLinesP(tile, 1, np.pi / 360, 20, minLineLength=17, maxLineGap=3)
            if lines is None:
                continue
            for ax, ay, bx, by in lines.reshape(-1, 4):
                length = float(np.hypot(bx - ax, by - ay))
                px, py = (ax+bx)//2+left, (ay+by)//2+top
                if not (x <= px < x+SIZE and y <= py < y+SIZE):
                    continue
                count = int(length) + 1
                xs = np.linspace(ax+left, bx+left, count)
                ys = np.linspace(ay+top, by+top, count)
                nx, ny = (by-ay)/length, (ax-bx)/length

                def sample(image, offset):
                    xi = np.clip(np.rint(xs+offset*nx).astype(int), 0, gray.shape[1]-1)
                    yi = np.clip(np.rint(ys+offset*ny).astype(int), 0, gray.shape[0]-1)
                    return image[yi, xi]

                pairs = [np.mean(sample(edges, offset) > 0) for offset in (-4, -3, -2, 2, 3, 4)]
                unusual = max(np.mean(sample(exotic, offset)) for offset in (-2, 0, 2))
                score = min(length, 110) * (0.25 + max(pairs)) * (1 + unusual / 18)
                result.append((px, py, score, f"Hough-lijn {length:.0f}px, parallelle rand {max(pairs):.0%}"))
    return result


def qr_scan(gray):
    detector = cv.QRCodeDetector()
    result = []
    for y in range(0, gray.shape[0], 448):
        for x in range(0, gray.shape[1], 448):
            tile = gray[y:y+512, x:x+512]
            found, corners = detector.detect(tile)
            if found:
                value, _ = detector.decode(tile, corners)
                px, py = np.rint(corners.reshape(-1, 2).mean(axis=0)).astype(int)
                if value:
                    result.append((int(x+px), int(y+py), 200, "QR gedecodeerd"))
    return result


def orange_scan(orange):
    mask = cv.morphologyEx(orange, cv.MORPH_OPEN, np.ones((3, 3), np.uint8))
    _, _, stats, centers = cv.connectedComponentsWithStats(mask, connectivity=8)
    result = []
    for (x, y, w, h, area), (px, py) in zip(stats[1:], centers[1:]):
        if 20 <= area and max(w, h) <= 180:
            score = np.sqrt(area) * min(w, h) / max(w, h)
            result.append((int(px), int(py), float(score), f"oranje blob {w}×{h}px"))
    return result


def median_scan(image):
    diff = np.max(cv.absdiff(image, cv.medianBlur(image, 3)), axis=2)
    support = cv.boxFilter((diff > 65).astype(np.float32), -1, (5, 5), normalize=False)
    return peaks(diff / np.sqrt(np.maximum(support, 1)), "geïsoleerde afwijking van 3×3-mediaan")


def run():
    cv.setNumThreads(2)
    image = read_image()
    gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
    hsv = cv.cvtColor(image, cv.COLOR_BGR2HSV)
    edges = cv.Canny(gray, 85, 165)
    hue, sat, value = cv.split(hsv)
    orange = ((hue <= 13) & (sat >= 156) & (value >= 120)).astype(np.uint8)
    lab = cv.cvtColor(image, cv.COLOR_BGR2LAB)
    a, b = [lab[:, :, i].astype(np.float32) for i in (1, 2)]
    exotic = np.maximum(np.maximum(0, 130-a), np.maximum(0, 131-b)) + np.maximum(0, a-153)
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {
            "recursief": pool.submit(recursive, hsv, gray, edges, orange, exotic),
            "kleur": pool.submit(peaks, exotic, "kleur buiten hooigamma"),
            "lijn": pool.submit(line_scan, gray, edges, exotic),
            "oranje": pool.submit(orange_scan, orange),
            "QR": pool.submit(qr_scan, gray),
            "mediaan": pool.submit(median_scan, image),
        }
        groups = {name: sorted(job.result(), key=lambda row: row[2], reverse=True)
                  for name, job in jobs.items()}
    text_path = ROOT / "text.tsv"
    if text_path.exists():
        groups["tekst"] = [
            (int(x), int(y), 100 * float(confidence), "OCR: " + value)
            for x, y, confidence, value in (row.split("\t", 3) for row in text_path.read_text().splitlines())
            if float(confidence) >= 0.75
        ]
    candidates = ROOT / "candidates"
    candidates.mkdir(exist_ok=True)
    review = ROOT / "review"
    review.mkdir(exist_ok=True)
    for name, group in groups.items():
        picked = []
        for x, y, score, reason in group:
            if x + X_OFFSET >= 3950 and 350 <= y <= 1200:
                continue
            if any((x-px)**2+(y-py)**2 < 48**2 for px, py, *_ in picked):
                continue
            picked.append((x, y, score, reason))
            if len(picked) == 40:
                break
        groups[name] = picked
        for rank, (x, y, score, reason) in enumerate(picked, 1):
            crop = make_crop(image, x, y)
            cv.imwrite(str(review / f"{name}-{rank:02d}-{x+X_OFFSET}_{y}.png"), crop)
        print(name, len(group), picked[:8], flush=True)

    # Convert detector ranks into a shared score and merge overlapping detections.
    weighted = []
    for name, group in groups.items():
        weight = {"lijn": 1.0, "QR": 0.90, "recursief": 0.79,
                  "kleur": 0.68, "oranje": 0.57, "mediaan": 0.55, "tekst": 0.60}[name]
        for rank, (x, y, score, reason) in enumerate(group, 1):
            weighted.append((weight * 100 / np.sqrt(rank), x, y, f"{reason} ({score:.1f})", name))
    selected = []
    for score, x, y, reason, name in sorted(weighted, reverse=True):
        if any((x-px)**2+(y-py)**2 < 64**2 for _, px, py, _ in selected):
            continue
        nearby = {g for _, px, py, _, g in weighted if (x-px)**2+(y-py)**2 < 48**2}
        if len(nearby) > 1:
            reason += "; ook " + ", ".join(sorted(nearby - {name}))
        selected.append((score + 5 * (len(nearby)-1), x, y, reason))
    for old_crop in candidates.glob("[0-9][0-9]_*.png"):
        old_crop.unlink()
    rows = []
    for rank, (score, x, y, reason) in enumerate(sorted(selected, reverse=True)[:10], 1):
        cv.imwrite(str(candidates / f"{rank:02d}_{x+X_OFFSET}_{y}.png"), make_crop(image, x, y))
        rows.append(f"{x+X_OFFSET},{y} {score:.1f} {reason}")
    (ROOT / "candidates.txt").write_text("\n".join(rows) + "\n")


def make_crop(image, x, y):
    x0 = max(0, min(image.shape[1]-128, x-64))
    y0 = max(0, min(image.shape[0]-128, y-64))
    return image[y0:y0+128, x0:x0+128]


if __name__ == "__main__":
    run()
