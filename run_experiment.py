"""
Experiment: JPEG vs. WebP vs. AVIF on the Kodak dataset.
Author: Alban Zulfija (Scientific Writing, University of Basel)

For every Kodak photo, every format and every quality setting, this script
  1. encodes the photo (3 times, keeps the median encoding time),
  2. decodes it again,
  3. measures file size, bits per pixel, PSNR and SSIM against the original,
and writes one row per result to results/results.csv.

Encoder settings: Pillow defaults ("what a normal web developer gets").
SSIM and PSNR follow the scikit-image defaults (window 7x7, K1=0.01, K2=0.03,
data range 255, mean over the R, G, B channels).
"""
import csv, io, os, platform, statistics, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, features
import PIL

HERE = Path(__file__).resolve().parent
KODAK = HERE / "kodak"
OUT = HERE / "results"
FORMATS = ["JPEG", "WEBP", "AVIF"]
QUALITIES = list(range(10, 100, 5))          # 10, 15, ..., 95  (18 levels)
REPEATS = 3                                  # encode 3x, keep the median time


# ---------- quality metrics (same as scikit-image defaults) ----------
def _box_mean(x, w=7):
    """Mean over a w x w window, 'reflect' borders like scipy.ndimage.uniform_filter."""
    p = w // 2
    xp = np.pad(x, p, mode="symmetric")
    c = np.cumsum(np.cumsum(xp, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    s = c[w:, w:] - c[:-w, w:] - c[w:, :-w] + c[:-w, :-w]
    return s / (w * w)


def ssim_channel(x, y, w=7, R=255.0, K1=0.01, K2=0.03):
    x = x.astype(np.float64); y = y.astype(np.float64)
    ux, uy = _box_mean(x, w), _box_mean(y, w)
    uxx, uyy, uxy = _box_mean(x * x, w), _box_mean(y * y, w), _box_mean(x * y, w)
    n = w * w; cov = n / (n - 1)                     # sample covariance
    vx, vy, vxy = cov * (uxx - ux * ux), cov * (uyy - uy * uy), cov * (uxy - ux * uy)
    C1, C2 = (K1 * R) ** 2, (K2 * R) ** 2
    S = ((2 * ux * uy + C1) * (2 * vxy + C2)) / ((ux ** 2 + uy ** 2 + C1) * (vx + vy + C2))
    p = (w - 1) // 2
    return S[p:-p, p:-p].mean()


def ssim_rgb(a, b):
    return float(np.mean([ssim_channel(a[..., c], b[..., c]) for c in range(3)]))


def psnr_rgb(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else float(10 * np.log10(255.0 ** 2 / mse))


# ---------- encoding ----------
def encode(img, fmt, q):
    buf = io.BytesIO()
    t0 = time.perf_counter()
    img.save(buf, fmt, quality=q)                    # Pillow default settings
    return buf.getvalue(), (time.perf_counter() - t0) * 1000.0


def main():
    OUT.mkdir(exist_ok=True)
    files = sorted(KODAK.glob("*.png"))
    if len(sys.argv) > 1:                            # optional: only some photos
        files = [f for f in files if f.stem in sys.argv[1:]]
    csv_path = OUT / "results.csv"
    new = not csv_path.exists()
    done = set()
    if not new:
        with open(csv_path) as fh:
            for r in csv.DictReader(fh):
                done.add((r["image"], r["format"], int(r["quality"])))
    with open(csv_path, "a", newline="") as fh:
        wr = csv.writer(fh)
        if new:
            wr.writerow(["image", "width", "height", "format", "quality", "bytes", "bpp",
                         "psnr_db", "ssim", "enc_ms_median", "enc_ms_runs"])
        for f in files:
            img = Image.open(f).convert("RGB"); img.load()
            ref = np.asarray(img)
            W, H = img.size
            for fmt in FORMATS:
                for q in QUALITIES:
                    if (f.stem, fmt, q) in done:
                        continue
                    times, data = [], None
                    for _ in range(REPEATS):
                        data, ms = encode(img, fmt, q)
                        times.append(ms)
                    dec = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
                    wr.writerow([f.stem, W, H, fmt, q, len(data),
                                 round(len(data) * 8 / (W * H), 5),
                                 round(psnr_rgb(ref, dec), 4), round(ssim_rgb(ref, dec), 6),
                                 round(statistics.median(times), 3),
                                 ";".join(f"{t:.3f}" for t in times)])
                    fh.flush()
            print("done", f.stem, flush=True)

    with open(OUT / "environment.txt", "w") as fh:
        fh.write(f"Python {platform.python_version()} on {platform.platform()}\n")
        cpu = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor())
        fh.write(f"Processor: {cpu}  CPUs available: {os.cpu_count()}\n")
        fh.write(f"Pillow {PIL.__version__}, numpy {np.__version__}\n")
        fh.write(f"libjpeg-turbo {features.version('libjpeg_turbo')}, libwebp {features.version('webp')}, "
                 f"libavif {features.version('avif')}\n")
        fh.write(f"Qualities {QUALITIES}, repeats {REPEATS}, Pillow default encoder settings\n")


if __name__ == "__main__":
    main()
