"""Final encode: frames + mix -> H.264/AAC MP4, two-pass EBU R128 loudness to -14 LUFS / -1.5 dBTP."""
import json
import re
import subprocess


def _ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-y"] + args, capture_output=True, text=True)


def measure(audio, I=-14.0, TP=-1.5, LRA=11.0):
    r = _ff(["-i", audio, "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm measurement failed:\n" + r.stderr[-1500:])
    return json.loads(m.group(0))


def encode(frames_pattern, audio, out_mp4, fps=30, crf=14, I=-14.0, TP=-1.5, LRA=11.0, start_number=1):
    m = measure(audio, I, TP, LRA)
    af = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
          f"linear=true:print_format=summary")
    r = _ff(["-framerate", str(fps), "-start_number", str(start_number), "-i", frames_pattern, "-i", audio,
             "-map", "0:v", "-map", "1:a", "-af", af, "-ar", "48000",
             "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-tune", "animation", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-shortest", out_mp4])
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    return out_mp4, m


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of a finished file via ffmpeg ebur128."""
    r = _ff(["-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(I[-1]) if I else None), (float(P[-1]) if P else None)
