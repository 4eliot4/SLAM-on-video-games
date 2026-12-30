"""Prepare image-based cut experiments; keep GT player identity separate from detection."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LEGACY_CUTS = ROOT / "experiments/cs2_slam/scripts/cuts.py"


def read_gt(path):
    gt = np.loadtxt(path, ndmin=2)
    if gt.shape[1] != 8 or len(gt) < 2 or not np.isfinite(gt).all():
        raise ValueError("GT must contain finite TUM rows: time x y z qx qy qz qw")
    if np.any(np.diff(gt[:, 0]) < 0):
        raise ValueError("GT timestamps must be nondecreasing")
    return gt


def select_gt(gt, first_after_row, lo, hi, fps, side):
    """Player split uses 1-based source row; frame bounds are 0-based inclusive."""
    if not math.isfinite(fps) or fps <= 0 or lo < 0 or hi < lo:
        raise ValueError("Invalid fps or frame interval")
    if side not in ("before", "after") or not 2 <= first_after_row <= len(gt):
        raise ValueError("Invalid side or 1-based GT boundary row")
    k = first_after_row - 1
    ids = np.arange(0, k) if side == "before" else np.arange(k, len(gt))
    segment = gt[ids]
    if np.any(np.diff(segment[:, 0]) <= 0):
        raise ValueError("Each player's GT must have strictly increasing timestamps")
    t0, t1 = lo / fps, hi / fps
    keep = (segment[:, 0] >= t0 - 0.5 / fps) & (segment[:, 0] <= t1 + 0.5 / fps)
    ids = ids[keep]
    if len(ids) < 2:
        raise ValueError(f"Too few GT poses for {side}; check clocks and boundary")
    out = gt[ids].copy()
    out[:, 0] -= t0
    return out, ids + 1


def image_cut(files):
    """Same grayscale-change ratio as cs2_slam/scripts/cuts.py, with explicit file paths."""
    import cv2
    d = np.zeros(len(files))
    previous = None
    for i, path in enumerate(files):
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise ValueError(f"Cannot read frame: {path}")
        gray = cv2.resize(gray, (240, 135), interpolation=cv2.INTER_AREA).astype(np.float32)
        if previous is not None:
            d[i] = np.abs(gray - previous).mean()
        previous = gray
    ratio = np.zeros(len(files))
    for i in range(1, len(files)):
        around = np.concatenate([d[max(1, i - 7):i], d[i + 1:i + 8]])
        ratio[i] = d[i] / (np.median(around) + 1.0)
    best = int(np.argmax(ratio))
    if ratio[best] <= 4.0:
        raise ValueError(f"No clear visual cut: strongest ratio {ratio[best]:.3f}")
    strong = [i for i in range(max(1, best - 4), min(len(files), best + 5)) if ratio[i] > 4.0]
    return min(strong) - 1, max(strong), d, ratio


def prepare(frames, output, fps=15.0, first_after_frame=None, gt_path=None, gt_first_after_row=None):
    frames, output = Path(frames).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a new run directory: {output}")
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be finite and positive")
    files = sorted(frames.glob("*.png"))
    if len(files) < 20 or not all(p.is_file() for p in files):
        raise ValueError("Need at least 20 PNG frames; filenames must sort in time order")
    if (gt_path is None) != (gt_first_after_row is None):
        raise ValueError("Provide both --gt and --gt-first-after-row, or neither")
    # No GT is read until the image cut has already been selected.
    d = ratio = None
    if first_after_frame is None:
        a_end, b_start, d, ratio = image_cut(files)
        mode = "automatic_existing_detector"
    else:
        b_start = int(first_after_frame) - 1
        a_end = b_start - 1
        mode = "manual_image_annotation"
    if a_end < 9 or b_start > len(files) - 10:
        raise ValueError("Each segment must have at least 10 frames")
    gt = read_gt(gt_path) if gt_path else None
    prepared = []
    for side, lo, hi in (("before", 0, a_end), ("after", b_start, len(files) - 1)):
        g, ids = select_gt(gt, gt_first_after_row, lo, hi, fps, side) if gt is not None else (None, None)
        prepared.append((side, lo, hi, g, ids))
    # All input and GT checks above complete before creating output.
    output.mkdir(parents=True)
    metadata = dict(mode=mode, fps=fps, source_frames=str(frames), num_source_frames=len(files),
        first_after_frame_1based=b_start + 1, last_before_frame_1based=a_end + 1,
        excluded_frames_1based=list(range(a_end + 2, b_start + 1)),
        gt_first_after_row_1based=gt_first_after_row, segments={},
        team_splitter_sha256=hashlib.sha256(LEGACY_CUTS.read_bytes()).hexdigest(),
        gt_sha256=hashlib.sha256(Path(gt_path).read_bytes()).hexdigest() if gt_path else None)
    for side, lo, hi, g, ids in prepared:
        folder = output / side
        (folder / "rgb").mkdir(parents=True)
        with (folder / "rgb.txt").open("w") as rgb, (folder / "frame_manifest.csv").open("w") as mf:
            rgb.write("# timestamp filename\n")
            writer = csv.writer(mf)
            writer.writerow(["segment_frame_1based", "source_frame_1based", "source_time_s", "segment_time_s", "source_path"])
            for j, i in enumerate(range(lo, hi + 1)):
                target = folder / "rgb" / f"{j+1:06d}.png"
                target.symlink_to(files[i])
                rgb.write(f"{j/fps:.6f} rgb/{target.name}\n")
                writer.writerow([j+1, i+1, i/fps, j/fps, str(files[i])])
        metadata["segments"][side] = dict(first_source_frame_1based=lo+1, last_source_frame_1based=hi+1,
            num_frames=hi-lo+1, original_clock_offset_s=lo/fps,
            gt_rows=len(g) if g is not None else None)
        if g is not None:
            np.savetxt(folder / "groundtruth.tum", g, fmt="%.9f")
            with (folder / "gt_manifest.csv").open("w") as f:
                writer = csv.writer(f)
                writer.writerow(["source_row_1based", "source_time_s", "segment_time_s"])
                writer.writerows(zip(ids.tolist(), gt[ids-1, 0].tolist(), g[:, 0].tolist()))
    if ratio is not None:
        np.savetxt(output / "visual_cut_scores.csv", np.column_stack([np.arange(1,len(files)+1), d, ratio]),
                   delimiter=",", header="frame_1based,gray_change,local_ratio", comments="")
    (output / "split_metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fps", type=float, default=15.0)
    parser.add_argument("--first-after-frame", type=int, help="1-based frame from manual image annotation; omit for automatic detection")
    parser.add_argument("--gt", type=Path)
    parser.add_argument("--gt-first-after-row", type=int, help="1-based first GT row of the second player; evaluation only")
    args = parser.parse_args()
    try:
        result = prepare(args.frames, args.output, args.fps, args.first_after_frame, args.gt, args.gt_first_after_row)
    except (ValueError, FileExistsError, OSError) as e:
        parser.exit(2, f"{e}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
