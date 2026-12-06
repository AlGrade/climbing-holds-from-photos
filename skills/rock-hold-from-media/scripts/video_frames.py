# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.24", "opencv-python-headless>=4.8"]
# ///
"""Choose sharp, overlapping, original-resolution frames from a moving-camera video."""
import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np


def focusedness(image):
    h, w = image.shape
    crop = image[h // 7:max(h // 7 + 1, 6 * h // 7),
                 w // 7:max(w // 7 + 1, 6 * w // 7)]
    blurred = cv.GaussianBlur(crop, (0, 0), 0.7)
    return float(cv.Laplacian(blurred, cv.CV_32F).var() / (10 + crop.std()))


def motion(a, b):
    points = cv.goodFeaturesToTrack(a, 350, 0.011, 7)
    if points is None or len(points) < 20:
        return 1.0
    opts = dict(winSize=(23, 23), maxLevel=3)
    end, ok, _ = cv.calcOpticalFlowPyrLK(a, b, points, None, **opts)
    if end is None:
        return 1.0
    back, reverse_ok, _ = cv.calcOpticalFlowPyrLK(b, a, end, None, **opts)
    if back is None:
        return 1.0
    tracked = (ok.ravel() > 0) & (reverse_ok.ravel() > 0)
    tracked &= np.linalg.norm(back - points, axis=2).ravel() < 1.25
    if tracked.sum() < max(15, 0.20 * len(points)):
        return 1.0
    delta = np.linalg.norm(end[tracked] - points[tracked], axis=2)
    return float(np.percentile(delta, 65)) / max(a.shape)


def choose(paths, threshold, max_views):
    best = None
    anchor = None
    groups = []
    for index, path in enumerate(paths):
        image = cv.imread(str(path), cv.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Undecodable preview: {path}")
        if anchor is None or motion(anchor, image) > threshold:
            if best is not None:
                groups.append(best)
            anchor, best = image, None
        score = focusedness(image)
        if best is None or score > best[1]:
            best = (index, score)
    if best is None:
        raise ValueError("No views decoded")
    groups.append(best)
    if len(groups) > max_views:
        # Keep coverage across the clip when it contains more distinct views than requested.
        slices = np.array_split(np.arange(len(groups)), max_views)
        groups = [max((groups[i] for i in part), key=lambda x: x[1]) for part in slices]
    return [index for index, _ in groups]


def selector(indices):
    if len(indices) == 1:
        return f"eq(n,{indices[0]})"
    half = len(indices) // 2
    return f"({selector(indices[:half])}+{selector(indices[half:])})"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path, help="new directory: frames/ plus selection.json")
    parser.add_argument("--max-views", type=int, default=128)
    parser.add_argument("--motion", type=float, default=0.035,
                        help="motion per image width between groups (default 0.035)")
    args = parser.parse_args()
    if args.max_views < 1 or not 0 < args.motion < 1:
        parser.error("--max-views must be positive and --motion between 0 and 1")
    video, output = args.video.resolve(strict=True), args.output.resolve()
    if output.exists():
        parser.error("output already exists: use a new directory")
    for cmd in ("ffmpeg", "ffprobe"):
        if not shutil.which(cmd):
            parser.error(f"{cmd} is required")
    meta = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_format",
        "-show_streams", "-of", "json", str(video)
    ]))
    if not meta.get("streams"):
        parser.error("no video stream")
    stream = meta["streams"][0]
    duration = float(meta["format"].get("duration") or stream["duration"])
    if not math.isfinite(duration) or duration <= 0:
        parser.error("no usable duration")
    cv.setNumThreads(3)
    # Downsample for selection only. Decode the chosen views again at source resolution.
    rate = min(8.0, max(1000, 4 * args.max_views) / duration)
    clock = f"fps={rate:.9f}:round=up"
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(video),
           "-map", "0:v:0", "-an"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tmp = Path(temp)
        small = tmp / "small"
        small.mkdir()
        subprocess.run(cmd + ["-vf", clock + ",scale=540:540:force_original_aspect_ratio=decrease",
                              "-q:v", "4", str(small / "%06d.jpg")], check=True)
        chosen = choose(sorted(small.glob("*.jpg")), args.motion, args.max_views)
        filters = [clock, "select='" + selector(chosen) + "'"]
        if stream.get("color_transfer") in {"smpte2084", "arib-std-b67"}:
            filters += ["zscale=t=linear:npl=100", "format=gbrpf32le", "zscale=p=bt709",
                        "tonemap=tonemap=mobius:desat=0.5", "zscale=t=bt709:m=bt709:r=full"]
        stage = tmp / "result"
        frames = stage / "frames"
        frames.mkdir(parents=True)
        subprocess.run(cmd + ["-vf", ",".join(filters), "-fps_mode", "passthrough",
                              "-pix_fmt", "yuvj444p", "-q:v", "1",
                              str(frames / "view_%05d.jpg")], check=True)
        names = sorted(p.name for p in frames.glob("*.jpg"))
        if len(chosen) != len(names):
            raise RuntimeError("frame count mismatch")
        records = [{"file": name, "approx_seconds": round(index / rate, 3)}
                   for name, index in zip(names, chosen)]
        (stage / "selection.json").write_text(json.dumps({
            "source": video.name, "sample_fps": rate, "frames": records
        }, indent=2))
        if output.exists():
            raise FileExistsError(output)
        stage.rename(output)
    print(f"{len(chosen)} selected views in {output / 'frames'}")


if __name__ == "__main__":
    main()
