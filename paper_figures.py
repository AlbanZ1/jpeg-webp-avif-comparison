"""
Column-width figures (3.5 in) for the IEEE two-column paper.
Run analyze.py and extra_analysis.py first. Output: paper/figures/*.pdf
Author: Alban Zulfija (Scientific Writing, University of Basel)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
OUT = HERE / "paper" / "figures"; OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(RES / "results.csv")
tim = pd.read_csv(RES / "encoding_time_summary.csv", index_col=0)
spd = pd.read_csv(RES / "avif_speed_summary.csv")
pp = pd.read_csv(RES / "per_photo.csv")

NAMES = {"JPEG": "JPEG", "WEBP": "WebP", "AVIF": "AVIF"}
COL = {"JPEG": "#2a78d6", "WEBP": "#eb6834", "AVIF": "#1baf7a"}
MARK = {"JPEG": "o", "WEBP": "s", "AVIF": "^"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "legend.fontsize": 7.5,
                     "pdf.fonttype": 42})
W = 3.45


def style(ax):
    ax.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)


def save(fig, name):
    fig.tight_layout(pad=0.3); fig.savefig(OUT / name); plt.close(fig)


avg = d.groupby(["format", "quality"])[["bpp", "ssim", "psnr_db"]].mean().reset_index()
for metric, ylab, name in [("ssim", "Mean SSIM", "rd_ssim.pdf"), ("psnr_db", "Mean PSNR (dB)", "rd_psnr.pdf")]:
    fig, ax = plt.subplots(figsize=(W, 2.3))
    for f in ("JPEG", "WEBP", "AVIF"):
        a = avg[avg.format == f].sort_values("quality")
        ax.plot(a.bpp, a[metric], color=COL[f], lw=1.4, marker=MARK[f], ms=3, label=NAMES[f])
    ax.set_xlabel("Mean file size (bits per pixel)"); ax.set_ylabel(ylab)
    ax.legend(frameon=False, loc="lower right"); style(ax); save(fig, name)

fig, ax = plt.subplots(figsize=(W, 1.6))
order = ["JPEG", "WEBP", "AVIF"]; vals = [tim.loc[f, "median"] for f in order]
ax.barh([NAMES[f] for f in order], vals, color=[COL[f] for f in order], height=0.55)
for i, f in enumerate(order):
    v = vals[i]
    ax.text(v + max(vals) * 0.015, i, (f"{v:.2f} ms" if v < 10 else f"{v:.1f} ms"), va="center", fontsize=7.5, color=INK)
ax.invert_yaxis(); ax.set_xlim(0, max(vals) * 1.25)
ax.set_xlabel("Median encoding time per photo (ms)"); style(ax); ax.grid(axis="y", visible=False)
save(fig, "enc_time.pdf")

pp = pp.sort_values("AVIF_saving_pct"); y = np.arange(len(pp))
fig, ax = plt.subplots(figsize=(W, 3.4))
ax.hlines(y, pp.WebP_saving_pct, pp.AVIF_saving_pct, color=GRID, lw=1.5)
ax.plot(pp.WebP_saving_pct, y, "s", color=COL["WEBP"], ms=3.5, label="WebP")
ax.plot(pp.AVIF_saving_pct, y, "^", color=COL["AVIF"], ms=4, label="AVIF")
ax.set_yticks(y); ax.set_yticklabels(pp.image, fontsize=6.5)
ax.set_xlabel("Size saving vs. JPEG at SSIM 0.95 (%)")
ax.legend(frameon=False, loc="lower right"); style(ax); ax.grid(axis="y", visible=False)
save(fig, "per_photo.pdf")

fig, ax = plt.subplots(figsize=(W, 2.0))
ax.plot(spd.median_enc_ms, spd.saving_vs_jpeg_ssim095_median, "-^", color=COL["AVIF"], lw=1.4, ms=5)
for _, r in spd.iterrows():
    ax.annotate(f"speed {int(r.speed)}" + (" (default)" if r.speed == 6 else ""),
                (r.median_enc_ms, r.saving_vs_jpeg_ssim095_median), xytext=(5, 4),
                textcoords="offset points", fontsize=7.5, color=INK)
ax.set_xlabel("Median AVIF encoding time per photo (ms)")
ax.set_ylabel("Saving vs. JPEG (%)")
ax.set_xlim(0, spd.median_enc_ms.max() * 1.3)
ax.set_ylim(spd.saving_vs_jpeg_ssim095_median.min() - 3, spd.saving_vs_jpeg_ssim095_median.max() + 3)
style(ax); save(fig, "avif_speed.pdf")
print("written:", sorted(p.name for p in OUT.glob("*.pdf")))
