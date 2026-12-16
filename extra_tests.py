"""
Extra tests for the progress-report "next steps".
Author: Alban Zulfija (Scientific Writing, University of Basel)

  python3 extra_tests.py speed  [photos...]  -> AVIF at encoder speed 4 and 8, quality 10-90 in steps of 10
                                                 (speed 6 = default, already in results.csv)
                                                 -> results/avif_speed.csv
  python3 extra_tests.py timing [photos...]  -> second, independent timing run of all
                                                 three formats (encoding time only)
                                                 -> results/timing_repeat.csv
Both are resumable: rows that already exist are skipped.
"""
import csv, io, statistics, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from run_experiment import KODAK, OUT, QUALITIES, REPEATS, FORMATS, ssim_rgb, psnr_rgb

SPEEDS = [4, 8]
SPEED_QUALITIES = list(range(10, 100, 10))   # 10, 20, ..., 90 (9 levels, to keep the run short)


def done_keys(path, keys):
    if not path.exists():
        return set()
    with open(path) as fh:
        return {tuple(r[k] for k in keys) for r in csv.DictReader(fh)}


def timed_save(img, fmt, **kw):
    buf = io.BytesIO(); t0 = time.perf_counter()
    img.save(buf, fmt, **kw)
    return buf.getvalue(), (time.perf_counter() - t0) * 1000.0


def run_speed(files):
    path = OUT / "avif_speed.csv"
    done = done_keys(path, ["image", "speed", "quality"])
    new = not path.exists()
    with open(path, "a", newline="") as fh:
        wr = csv.writer(fh)
        if new:
            wr.writerow(["image", "speed", "quality", "bytes", "bpp", "psnr_db", "ssim", "enc_ms_median"])
        for f in files:
            img = Image.open(f).convert("RGB"); img.load(); ref = np.asarray(img); W, H = img.size
            for sp in SPEEDS:
                for q in SPEED_QUALITIES:
                    if (f.stem, str(sp), str(q)) in done:
                        continue
                    times = []
                    for _ in range(REPEATS):
                        data, ms = timed_save(img, "AVIF", quality=q, speed=sp); times.append(ms)
                    dec = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
                    wr.writerow([f.stem, sp, q, len(data), round(len(data) * 8 / (W * H), 5),
                                 round(psnr_rgb(ref, dec), 4), round(ssim_rgb(ref, dec), 6),
                                 round(statistics.median(times), 3)])
                    fh.flush()
            print("speed done", f.stem, flush=True)


def run_timing(files):
    path = OUT / "timing_repeat.csv"
    done = done_keys(path, ["image", "format", "quality"])
    new = not path.exists()
    with open(path, "a", newline="") as fh:
        wr = csv.writer(fh)
        if new:
            wr.writerow(["image", "format", "quality", "enc_ms_median"])
        for f in files:
            img = Image.open(f).convert("RGB"); img.load()
            for fmt in FORMATS:
                for q in QUALITIES:
                    if (f.stem, fmt, str(q)) in done:
                        continue
                    times = [timed_save(img, fmt, quality=q)[1] for _ in range(REPEATS)]
                    wr.writerow([f.stem, fmt, q, round(statistics.median(times), 3)])
                    fh.flush()
            print("timing done", f.stem, flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    files = sorted(KODAK.glob("*.png"))
    if len(sys.argv) > 2:
        files = [f for f in files if f.stem in sys.argv[2:]]
    OUT.mkdir(exist_ok=True)
    run_speed(files) if mode == "speed" else run_timing(files)
