# Comparing JPEG, WebP and AVIF: File Size, Image Quality and Encoding Time

Code and results for the final paper of the course *Scientific Writing for Computer Scientists* (HS 2026, University of Basel), by Alban Zulfija.

The experiment compresses the 24 photos of the Kodak Lossless True Color Image Suite with JPEG, WebP and AVIF (Pillow default settings, quality 10 to 95 in steps of 5) and measures file size, image quality (SSIM and PSNR) and encoding time.

## Main results (24 Kodak photos)

| | WebP | AVIF |
|---|---|---|
| File-size saving vs. JPEG at SSIM 0.95 (median) | 30.6 % | 41.2 % |
| BD-rate vs. JPEG, SSIM (median) | -30.5 % | -51.8 % |
| Median encoding time per photo (JPEG: 1.95 ms) | 58.6 ms | 190.6 ms |

## How to run

```
pip install -r requirements.txt
# put kodim01.png ... kodim24.png into kodak/  (https://r0k.us/graphics/kodak/)
python run_experiment.py      # main experiment -> results/results.csv (about 15 min)
python extra_tests.py timing  # second timing run -> results/timing_repeat.csv
python extra_tests.py speed   # AVIF speed 4 and 8 -> results/avif_speed.csv
python analyze.py             # savings and encoding-time summaries
python extra_analysis.py      # BD-rates, per-photo savings, AVIF speed summary
python paper_figures.py       # figures for the paper
```

All scripts skip results that already exist, so an interrupted run can be continued.

## Files

- `run_experiment.py`: encodes, decodes and measures every photo, format and quality setting
- `extra_tests.py`: second timing run and AVIF speed settings
- `analyze.py`, `extra_analysis.py`: savings at equal quality, BD-rates, summaries
- `paper_figures.py`: figures used in the paper
- `results/`: all measured data (CSV) and summaries; `environment.txt` lists the software versions and the computer

## Note

The Kodak photos are not included; they can be downloaded from the link above. AI assistance (Claude, Anthropic) was used in this project, as listed in the Record of AI Tools Used in the paper.
