"""Automated QA gates on a finished MP4 (thresholds calibrated on the reference short).

python -I qa.py final.mp4 [reference.mp4]  -> prints a JSON report, exit code 1 if a gate fails.
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from post.assemble import loudness  # noqa: E402

GATES = dict(
    width=1080, height=1920, fps=30,
    max_black_frames=0,
    max_still_run=11,          # never 12+ frames without visible change (reference: camera moves on 88% of frames)
    min_moving_pct=70.0,
    lufs=(-15.0, -13.0), max_true_peak=-1.0,
)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def gray_frames(path, w=135, h=240, start=None, dur=None):
    args = ["ffmpeg", "-v", "error"]
    if start is not None:
        args += ["-ss", str(start)]
    if dur is not None:
        args += ["-t", str(dur)]
    args += ["-i", path, "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(args, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)


def motion_stats(g):
    d = np.abs(np.diff(g.astype(np.int16), axis=0)).mean((1, 2))
    still = d < 0.6
    run = best = 0
    for s in still:
        run = run + 1 if s else 0
        best = max(best, run)
    return dict(moving_pct=round(float((d >= 1.0).mean() * 100), 1), longest_still_run=int(best),
                mean_change=round(float(d.mean()), 2))


def report(path, ref=None):
    p = probe(path)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    a = [s for s in p["streams"] if s["codec_type"] == "audio"]
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    g = gray_frames(path)
    I, TP = loudness(path) if a else (None, None)
    rep = dict(file=os.path.basename(path), size=f"{v['width']}x{v['height']}", fps=round(num / den, 3),
               frames=int(len(g)), duration=round(float(p["format"]["duration"]), 3), codec=v["codec_name"],
               pix_fmt=v.get("pix_fmt"), audio=bool(a), lufs=I, true_peak=TP,
               black_frames=int((g.mean((1, 2)) < 10).sum()), **motion_stats(g))
    fails = []
    if (v["width"], v["height"]) != (GATES["width"], GATES["height"]):
        fails.append("resolution")
    if abs(num / den - GATES["fps"]) > 0.01:
        fails.append("fps")
    if rep["black_frames"] > GATES["max_black_frames"]:
        fails.append("black frames")
    if rep["longest_still_run"] > GATES["max_still_run"]:
        fails.append("frozen span")
    if rep["moving_pct"] < GATES["min_moving_pct"]:
        fails.append("too static")
    if I is None or not (GATES["lufs"][0] <= I <= GATES["lufs"][1]):
        fails.append("loudness")
    if TP is not None and TP > GATES["max_true_peak"]:
        fails.append("true peak")
    rep["gates_failed"] = fails
    if ref:
        rep["reference_motion"] = motion_stats(gray_frames(ref))
    return rep


if __name__ == "__main__":
    r = report(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps(r, indent=1))
    sys.exit(1 if r["gates_failed"] else 0)
