"""
Analysis of results/results.csv  ->  figures and summary tables.
Author: Alban Zulfija (Scientific Writing, University of Basel)

RQ1: file-size saving of WebP and AVIF vs. JPEG at the SAME image quality
     (SSIM 0.90 / 0.95 and PSNR 32 / 36 dB), per photo, then median over photos.
RQ2: encoding time per format (median over all photos and quality settings).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIG = RES / "figures"; FIG.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(RES / "results.csv")

NAMES = {"JPEG": "JPEG", "WEBP": "WebP", "AVIF": "AVIF"}
COL = {"JPEG": "#2a78d6", "WEBP": "#eb6834", "AVIF": "#1baf7a"}
MARK = {"JPEG": "o", "WEBP": "s", "AVIF": "^"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "figure.dpi": 100})


def style(ax):
    ax.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)


# ---------- RQ1: bpp needed to reach a target quality ----------
def bpp_at(g, metric, target):
    g = g.sort_values(metric)
    x, y = g[metric].values, np.log(g["bpp"].values)
    if target < x.min() or target > x.max():
        return np.nan                                # target not reached
    return float(np.exp(np.interp(target, x, y)))   # log-linear interpolation

targets = [("ssim", 0.90), ("ssim", 0.95), ("psnr_db", 32.0), ("psnr_db", 36.0)]
rows = []
for img, gi in d.groupby("image"):
    for metric, t in targets:
        b = {f: bpp_at(gi[gi.format == f], metric, t) for f in NAMES}
        for f in ("WEBP", "AVIF"):
            if not np.isnan(b[f]) and not np.isnan(b["JPEG"]):
                rows.append(dict(image=img, metric=metric, target=t, format=f,
                                 bpp=b[f], bpp_jpeg=b["JPEG"],
                                 saving_pct=100 * (1 - b[f] / b["JPEG"])))
sav = pd.DataFrame(rows)
sav.to_csv(RES / "savings_per_image.csv", index=False)
summ = (sav.groupby(["metric", "target", "format"])["saving_pct"]
        .agg(n="count", median="median", mean="mean",
             q25=lambda s: s.quantile(.25), q75=lambda s: s.quantile(.75))
        .round(1).reset_index())
summ.to_csv(RES / "savings_summary.csv", index=False)

# ---------- RQ2: encoding time ----------
tim = (d.groupby("format")["enc_ms_median"]
       .agg(median="median", q25=lambda s: s.quantile(.25), q75=lambda s: s.quantile(.75), mean="mean")
       .round(2))
tim["x_slower_than_jpeg"] = (tim["median"] / tim.loc["JPEG", "median"]).round(1)
tim = tim.loc[["JPEG", "WEBP", "AVIF"]]
tim.to_csv(RES / "encoding_time_summary.csv")

# ---------- Figure 1 and 2: average rate-quality curves ----------
avg = d.groupby(["format", "quality"])[["bpp", "ssim", "psnr_db"]].mean().reset_index()
for metric, ylab, fname in [("ssim", "SSIM (higher = closer to original)", "fig1_ssim_vs_bpp.png"),
                            ("psnr_db", "PSNR in dB (higher = closer to original)", "fig2_psnr_vs_bpp.png")]:
    fig, ax = plt.subplots(figsize=(7, 4.3))
    for f in ("JPEG", "WEBP", "AVIF"):
        a = avg[avg.format == f].sort_values("quality")
        ax.plot(a.bpp, a[metric], color=COL[f], lw=2, marker=MARK[f], ms=5, label=NAMES[f])
    ax.set_xlabel("File size in bits per pixel (1 bpp ≈ 48 KB per Kodak photo; lower = smaller file)")
    ax.set_ylabel(ylab)
    ax.set_title("Average over the 24 Kodak photos, quality settings 10–95", fontsize=11, color=INK2, loc="left")
    ax.legend(frameon=False, loc="lower right"); style(ax)
    fig.tight_layout(); fig.savefig(FIG / fname, dpi=200); fig.savefig((FIG / fname).with_suffix(".pdf")); plt.close(fig)

# ---------- Figure 3: encoding time ----------
fig, ax = plt.subplots(figsize=(7, 3.2))
order = ["JPEG", "WEBP", "AVIF"]
vals = [tim.loc[f, "median"] for f in order]
ax.barh([NAMES[f] for f in order], vals, color=[COL[f] for f in order], height=0.55)
for i, f in enumerate(order):
    v = tim.loc[f, 'median']; lab = (f"{v:.2f} ms" if v < 10 else f"{v:.1f} ms") + ("" if f == "JPEG" else f"  ({tim.loc[f,'x_slower_than_jpeg']:.0f}× JPEG)")
    ax.text(vals[i] + max(vals) * 0.01, i, lab, va="center", color=INK, fontsize=10)
ax.invert_yaxis(); ax.set_xlim(0, max(vals) * 1.35)
ax.set_xlabel("Median encoding time per photo in milliseconds (lower = faster)")
style(ax); ax.grid(axis="y", visible=False)
fig.tight_layout(); fig.savefig(FIG / "fig3_encoding_time.png", dpi=200); fig.savefig((FIG / "fig3_encoding_time.png").with_suffix(".pdf")); plt.close(fig)

# ---------- text summary ----------
with open(RES / "summary.txt", "w") as fh:
    fh.write(f"Rows: {len(d)}  photos: {d.image.nunique()}  formats: {sorted(d.format.unique())}\n\n")
    fh.write("RQ1 - file-size saving vs JPEG at the same quality (median over photos, % smaller):\n")
    fh.write(summ.to_string(index=False) + "\n\n")
    fh.write("RQ2 - encoding time per photo (ms, over all photos and quality settings):\n")
    fh.write(tim.to_string() + "\n")
print(open(RES / "summary.txt").read())
