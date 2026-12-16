"""
Extra analysis for the final paper.
Author: Alban Zulfija (Scientific Writing, University of Basel)

Reads results/results.csv, results/timing_repeat.csv and results/avif_speed.csv and writes
  results/bdrate_summary.csv      BD-rate of WebP and AVIF vs. JPEG (PSNR and SSIM)
  results/timing_check.csv        first vs. second timing run
  results/avif_speed_summary.csv  AVIF speed 4 / 6 / 8: time and saving
  results/per_photo.csv           saving per photo at SSIM 0.95
  results/figures/fig4_per_photo.png, fig5_avif_speed.png
  results/extra_summary.txt
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RES = HERE / "results"; FIG = RES / "figures"; FIG.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(RES / "results.csv")
rep = pd.read_csv(RES / "timing_repeat.csv")
spd = pd.read_csv(RES / "avif_speed.csv")
NAMES = {"JPEG": "JPEG", "WEBP": "WebP", "AVIF": "AVIF"}
COL = {"JPEG": "#2a78d6", "WEBP": "#eb6834", "AVIF": "#1baf7a"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2})


def style(ax):
    ax.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)


def bpp_at(g, metric, target):
    g = g.sort_values(metric); x = g[metric].values
    if target < x.min() or target > x.max():
        return np.nan
    return float(np.exp(np.interp(target, x, np.log(g["bpp"].values))))


def bd_rate(ref, test, metric):
    """Bjontegaard delta rate (%) of test vs ref: cubic fit of log10(bpp) over the
    quality metric, averaged over the overlapping quality range. Negative = saving."""
    q1, r1 = ref[metric].values, np.log10(ref["bpp"].values)
    q2, r2 = test[metric].values, np.log10(test["bpp"].values)
    p1, p2 = np.polyfit(q1, r1, 3), np.polyfit(q2, r2, 3)
    lo, hi = max(q1.min(), q2.min()), min(q1.max(), q2.max())
    i1, i2 = np.polyint(p1), np.polyint(p2)
    avg = ((np.polyval(i2, hi) - np.polyval(i2, lo)) - (np.polyval(i1, hi) - np.polyval(i1, lo))) / (hi - lo)
    return (10 ** avg - 1) * 100


# 1) BD-rate per photo
rows = []
for img, g in d.groupby("image"):
    ref = g[g.format == "JPEG"]
    for f in ("WEBP", "AVIF"):
        for m in ("psnr_db", "ssim"):
            rows.append(dict(image=img, format=f, metric=m, bd_rate=bd_rate(ref, g[g.format == f], m)))
bd = pd.DataFrame(rows)
bds = (bd.groupby(["metric", "format"])["bd_rate"]
       .agg(median="median", mean="mean", min="min", max="max").round(1).reset_index())
bds.to_csv(RES / "bdrate_summary.csv", index=False)

# 2) timing check: run 1 vs run 2
t1 = d.groupby("format")["enc_ms_median"].median()
t2 = rep.groupby("format")["enc_ms_median"].median()
m = d.merge(rep, on=["image", "format", "quality"], suffixes=("_run1", "_run2"))
tc = pd.DataFrame({"run1_median_ms": t1, "run2_median_ms": t2}).loc[["JPEG", "WEBP", "AVIF"]]
tc["diff_pct"] = (100 * (tc.run2_median_ms / tc.run1_median_ms - 1)).round(1)
tc["x_jpeg_run1"] = (tc.run1_median_ms / tc.loc["JPEG", "run1_median_ms"]).round(1)
tc["x_jpeg_run2"] = (tc.run2_median_ms / tc.loc["JPEG", "run2_median_ms"]).round(1)
corr = {f: round(np.corrcoef(g.enc_ms_median_run1, g.enc_ms_median_run2)[0, 1], 3) for f, g in m.groupby("format")}
tc["corr_run1_run2"] = pd.Series(corr)
tc.round(2).to_csv(RES / "timing_check.csv")

# 3) AVIF speed settings (speed 6 = default from the main run; same 9 quality levels for fairness)
q9 = sorted(spd.quality.unique())
a6 = d[(d.format == "AVIF") & (d.quality.isin(q9))].assign(speed=6)
allspd = pd.concat([spd, a6[spd.columns.intersection(a6.columns).tolist() + []]], ignore_index=True)
allspd = pd.concat([spd, a6[["image", "speed", "quality", "bytes", "bpp", "psnr_db", "ssim", "enc_ms_median"]]],
                   ignore_index=True)
jp = d[d.format == "JPEG"]
srows = []
for sp, gs in allspd.groupby("speed"):
    sav = []
    for img, gi in gs.groupby("image"):
        bj = bpp_at(jp[jp.image == img], "ssim", 0.95); ba = bpp_at(gi, "ssim", 0.95)
        if not np.isnan(bj) and not np.isnan(ba):
            sav.append(100 * (1 - ba / bj))
    srows.append(dict(speed=int(sp), median_enc_ms=round(gs.enc_ms_median.median(), 1),
                      saving_vs_jpeg_ssim095_median=round(float(np.median(sav)), 1), n_photos=len(sav)))
ss = pd.DataFrame(srows).sort_values("speed")
ss.to_csv(RES / "avif_speed_summary.csv", index=False)

# 4) per photo at SSIM 0.95
pp = []
for img, gi in d.groupby("image"):
    bj = bpp_at(gi[gi.format == "JPEG"], "ssim", 0.95)
    r = {"image": img}
    for f in ("WEBP", "AVIF"):
        r[f"{NAMES[f]}_saving_pct"] = round(100 * (1 - bpp_at(gi[gi.format == f], "ssim", 0.95) / bj), 1)
    pp.append(r)
pp = pd.DataFrame(pp).sort_values("AVIF_saving_pct")
pp.to_csv(RES / "per_photo.csv", index=False)

# Figure 4: saving per photo (dot plot, sorted by AVIF)
fig, ax = plt.subplots(figsize=(7, 5.2))
y = np.arange(len(pp))
ax.hlines(y, pp.WebP_saving_pct, pp.AVIF_saving_pct, color=GRID, lw=2)
ax.plot(pp.WebP_saving_pct, y, "s", color=COL["WEBP"], ms=6, label="WebP")
ax.plot(pp.AVIF_saving_pct, y, "^", color=COL["AVIF"], ms=7, label="AVIF")
ax.set_yticks(y); ax.set_yticklabels(pp.image, fontsize=8)
ax.set_xlabel("File-size saving vs. JPEG at SSIM 0.95 (%)")
ax.legend(frameon=False, loc="lower right"); style(ax); ax.grid(axis="y", visible=False)
fig.tight_layout(); fig.savefig(FIG / "fig4_per_photo.png", dpi=200); fig.savefig((FIG / "fig4_per_photo.png").with_suffix(".pdf")); plt.close(fig)

# Figure 5: AVIF speed trade-off
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(ss.median_enc_ms, ss.saving_vs_jpeg_ssim095_median, "-^", color=COL["AVIF"], lw=2, ms=8)
for _, r in ss.iterrows():
    lab = f"speed {int(r.speed)}" + (" (default)" if r.speed == 6 else "")
    ax.annotate(lab, (r.median_enc_ms, r.saving_vs_jpeg_ssim095_median), xytext=(8, 6),
                textcoords="offset points", fontsize=10, color=INK)
ax.set_xlabel("Median AVIF encoding time per photo (ms, lower = faster)")
ax.set_ylabel("Saving vs. JPEG at SSIM 0.95 (%)")
ax.set_xlim(0, ss.median_enc_ms.max() * 1.25)
lo, hi = ss.saving_vs_jpeg_ssim095_median.min(), ss.saving_vs_jpeg_ssim095_median.max()
ax.set_ylim(lo - 4, hi + 4); style(ax)
fig.tight_layout(); fig.savefig(FIG / "fig5_avif_speed.png", dpi=200); fig.savefig((FIG / "fig5_avif_speed.png").with_suffix(".pdf")); plt.close(fig)

with open(RES / "extra_summary.txt", "w") as fh:
    fh.write("BD-rate vs JPEG (%, negative = smaller files), over 24 photos:\n" + bds.to_string(index=False) + "\n\n")
    fh.write("Timing check (median encoding time per photo, ms):\n" + tc.round(2).to_string() + "\n\n")
    fh.write("AVIF speed settings (9 quality levels 10-90):\n" + ss.to_string(index=False) + "\n\n")
    fh.write("Per photo saving at SSIM 0.95 (sorted by AVIF):\n" + pp.to_string(index=False) + "\n")
print(open(RES / "extra_summary.txt").read())
