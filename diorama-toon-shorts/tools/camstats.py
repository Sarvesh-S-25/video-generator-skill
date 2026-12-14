"""Summarise a camera curve from camera_curve.py (zoom %/s, pan px/s at 1080w, roll deg/s, smear events).

Usage: python -I camstats.py <camera_curve.csv> [cut_times_s comma-separated]
       e.g. python -I camstats.py analysis/camera_curve.csv 3.73,44.03,57.73,64.23   (the 7xS87iActkU cuts)
Frames within 0.1 s of a cut, or with < 35% tracking inliers, are excluded from the motion statistics.
"""
import csv
import statistics as st
import sys

rows = list(csv.DictReader(open(sys.argv[1])))
cuts = [float(c) for c in sys.argv[2].split(",")] if len(sys.argv) > 2 and sys.argv[2] else []
good = [r for r in rows if float(r["inliers"]) > 0.35 and all(abs(float(r["t"]) - c) > 0.1 for c in cuts)]
z = [abs(float(r["zoom_ps"])) for r in good]
px = [abs(float(r["pan_x_ps"])) for r in good]
py = [abs(float(r["pan_y_ps"])) for r in good]
rl = [abs(float(r["roll_ps"])) for r in good]
sh = [float(r["sharpness"]) for r in rows]
mv = [max(a / 4.0, b / 60.0, c / 60.0, d / 1.5) >= 1.0 for a, b, c, d in zip(z, px, py, rl)]
print(f"usable frames {len(good)}/{len(rows)}")
print(f"moving (zoom>=4%/s or pan>=60px/s or roll>=1.5deg/s): {100 * sum(mv) / len(mv):.1f}%")
for name, v in (("zoom %/s", z), ("pan_x px/s", px), ("pan_y px/s", py), ("roll deg/s", rl)):
    q = st.quantiles(v, n=20)
    print(f"{name:11s} median {st.median(v):7.1f}  p75 {q[14]:7.1f}  p90 {q[17]:7.1f}  p95 {q[18]:7.1f}")
med = st.median(sh)
blur = [float(r["t"]) for r in rows if float(r["sharpness"]) < 0.45 * med]
print(f"sharpness median {med:.0f}; frames < 45% of median (whip/motion-blur smears): {len(blur)} ({100 * len(blur) / len(rows):.1f}%)")
# smear events: consecutive blurred frames
ev, last = [], -9
for t in blur:
    if t - last > 0.1:
        ev.append([t, t])
    else:
        ev[-1][1] = t
    last = t
lens = [round((b - a) + 1 / 30, 3) for a, b in ev]
print(f"smear events {len(ev)}; durations s: median {st.median(lens) if lens else 0:.2f}, max {max(lens) if lens else 0:.2f}")
print("first events:", [(round(a, 2), round(b - a + 1 / 30, 2)) for a, b in ev[:12]])
