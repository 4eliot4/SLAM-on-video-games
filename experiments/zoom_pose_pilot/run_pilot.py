#!/usr/bin/env python3
"""CPU-only calibration stress test on the COLMAP observations of ../colmap_first_map.

This is an oracle-correspondence PnP experiment, not an end-to-end SLAM run.
No input images, reference poses, or reconstruction files are modified.
"""
import argparse
import csv
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/zoom-pilot-mpl")
import cv2
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SOURCE_COMMIT = "86d706957425309d239a1e115bb59faba288ae8c"
SOURCE_SHA256 = {
    "cameras.txt": "1869bee28ebb1fd102680b23ae434a7191efa0d72c11e3ff16b92f5918087861",
    "images.txt": "46f4393088bab563be1db80a655c84209325889bbcda5384925d453e30ac2c7f",
    "points3D.txt": "7850d4d473b289b36bd34ab42584d75610b35bb3b51200dc61b1a5d30d4399f0",
}
ZOOMS = [1.0, 1.05, 1.1, 1.2, 1.5]


def q_to_R(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
    ])


def read_model(path):
    cameras, points, images = {}, {}, []
    for line in (path / "cameras.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        a = line.split()
        if a[1] == "SIMPLE_PINHOLE":
            f, cx, cy = map(float, a[4:])
            fx = fy = f
        elif a[1] == "PINHOLE":
            fx, fy, cx, cy = map(float, a[4:])
        else:
            raise ValueError(f"Unsupported camera model: {a[1]}")
        cameras[int(a[0])] = (int(a[2]), int(a[3]),
            np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.]], dtype=float))
    for line in (path / "points3D.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        a = line.split()
        points[int(a[0])] = np.array(a[1:4], dtype=float)
    # In COLMAP the observation line may be empty; retain it when consuming
    # the two-line record, rather than dropping all empty lines globally.
    lines = iter((path / "images.txt").read_text().splitlines())
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        a = line.split(maxsplit=9)
        obs = np.fromstring(next(lines), sep=" ").reshape(-1, 3)
        ids = obs[:, 2].astype(np.int64)
        keep = np.array([i in points for i in ids])
        xyz = np.array([points[i] for i in ids[keep]], dtype=float).reshape(-1, 3)
        images.append(dict(name=a[9], camera=int(a[8]),
            R=q_to_R(np.array(a[1:5], dtype=float)),
            t=np.array(a[5:8], dtype=float), xy=obs[keep, :2], xyz=xyz))
    return cameras, points, sorted(images, key=lambda x: x["name"])


def project(xyz, R, t, K):
    pc = xyz @ R.T + t.reshape(1, 3)
    uv = pc @ K.T
    return uv[:, :2] / uv[:, 2:], pc[:, 2]


def fit_pose(xyz, xy, K, R0, t0):
    r0 = cv2.Rodrigues(R0)[0]
    ok, r, t = cv2.solvePnP(np.ascontiguousarray(xyz),
        np.ascontiguousarray(xy), K, None, rvec=r0.copy(),
        tvec=t0.reshape(3, 1).copy(), useExtrinsicGuess=True,
        flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        raise RuntimeError("solvePnP returned false")
    # Tight convergence matters when checking the algebraic ray-invariance
    # control; the default PnP stopping criterion can leave a small pose delta.
    r, t = cv2.solvePnPRefineLM(np.ascontiguousarray(xyz), np.ascontiguousarray(xy),
        K, None, r, t, criteria=(cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_COUNT, 100, 1e-12))
    R = cv2.Rodrigues(r)[0]
    t = t.ravel()
    uv, depth = project(xyz, R, t, K)
    if not np.isfinite(uv).all() or not np.isfinite(t).all() or (depth <= 0).any():
        raise RuntimeError("Invalid or behind-camera solution")
    residual = np.linalg.norm(uv - xy, axis=1)
    return R, t, -R.T @ t, float(np.sqrt(np.mean(residual**2))), float(np.mean(residual <= 2.0))


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=ROOT / "experiments/colmap_first_map/selected_sparse")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--max-points", type=int, default=600)
    args = parser.parse_args()
    if args.max_points < 12:
        parser.error("--max-points must be at least 12")
    start = time.perf_counter()
    cv2.setNumThreads(1)
    cv2.setRNGSeed(20261205)
    hashes = {n: hashlib.sha256((args.model/n).read_bytes()).hexdigest() for n in SOURCE_SHA256}
    if hashes != SOURCE_SHA256:
        raise ValueError("This source-specific pilot expects the pinned COLMAP model; input hashes differ")
    args.output.mkdir(parents=True, exist_ok=True)
    cameras, points, images = read_model(args.model)
    rows, excluded, failures = [], [], []
    modes = [("fixed_K", 1.0), ("known_zoom_K", None), ("zoom_underestimated_1pct", 0.99)]
    for im in images:
        width, height, K = cameras[im["camera"]]
        xy, xyz, R, t = im["xy"], im["xyz"], im["R"], im["t"]
        projected, depth = project(xyz, R, t, K)
        center = K[:2, 2]
        largest = center + max(ZOOMS) * (xy - center)
        keep = ((depth > 0) & (np.linalg.norm(projected - xy, axis=1) <= 2)
            & (largest[:, 0] >= 0) & (largest[:, 0] < width)
            & (largest[:, 1] >= 0) & (largest[:, 1] < height))
        xy, xyz, depth = xy[keep], xyz[keep], depth[keep]
        if len(xy) < 12:
            excluded.append(dict(frame=im["name"], reason="fewer than 12 retained correspondences", count=len(xy)))
            continue
        # One fixed subset per frame for every zoom and both calibration choices.
        if len(xy) > args.max_points:
            take = np.random.default_rng(20261205 + int(im["name"].split(".")[0])).choice(len(xy), args.max_points, replace=False)
            xy, xyz, depth = xy[take], xyz[take], depth[take]
        depth_scale = float(np.median(depth))
        baseline_R, baseline_t, baseline_C, baseline_rmse, _ = fit_pose(xyz, xy, K, R, t)
        model_C = -R.T @ t
        for zoom in ZOOMS:
            zoomed = center + zoom * (xy - center)
            for mode, scale in modes:
                # The 1% error is applied only to nontrivial zooms: 1x is a
                # shared no-intervention control, not an existing calibration error.
                focal_scale = 1. if mode == "fixed_K" else zoom
                if mode == "zoom_underestimated_1pct" and zoom != 1:
                    focal_scale *= scale
                used_K = K.copy()
                used_K[0, 0] *= focal_scale
                used_K[1, 1] *= focal_scale
                row = dict(frame=im["name"], zoom=zoom, mode=mode, points=len(xy),
                    median_depth=depth_scale, depth_iqr_over_median=float((np.percentile(depth, 75)-np.percentile(depth, 25))/depth_scale),
                    baseline_rmse_px=baseline_rmse,
                    baseline_model_center_error_pct_depth=100*float(np.linalg.norm(baseline_C-model_C))/depth_scale)
                try:
                    fit_R, fit_t, C, rmse, fraction = fit_pose(xyz, zoomed, used_K, baseline_R, baseline_t)
                    delta = C - baseline_C
                    angle = np.arccos(np.clip((np.trace(fit_R @ baseline_R.T)-1)/2, -1, 1))
                    row.update(success=True, displacement_pct_depth=100*float(np.linalg.norm(delta))/depth_scale,
                        forward_pct_depth=100*float((baseline_R @ delta)[2])/depth_scale,
                        rotation_deg=float(np.degrees(angle)), reprojection_rmse_px=rmse,
                        fraction_residual_le_2px=fraction)
                except (RuntimeError, cv2.error) as e:
                    failures.append(dict(frame=im["name"], zoom=zoom, mode=mode, reason=str(e)))
                    row.update(success=False, displacement_pct_depth=None, forward_pct_depth=None,
                        rotation_deg=None, reprojection_rmse_px=None, fraction_residual_le_2px=None)
                rows.append(row)
    if not rows:
        raise RuntimeError("No eligible frames")
    summary = []
    for zoom in ZOOMS:
        for mode, _ in modes:
            group = [r for r in rows if r["zoom"] == zoom and r["mode"] == mode]
            good = [r for r in group if r["success"]]
            s = dict(zoom=zoom, mode=mode, attempted=len(group), succeeded=len(good))
            for metric in ["displacement_pct_depth", "forward_pct_depth", "rotation_deg", "reprojection_rmse_px", "fraction_residual_le_2px"]:
                v = [r[metric] for r in good]
                for label, quantile in [("p25", 25), ("median", 50), ("p75", 75)]:
                    s[f"{metric}_{label}"] = float(np.percentile(v, quantile)) if v else None
            summary.append(s)
    write_csv(args.output / "per_frame.csv", rows)
    write_csv(args.output / "summary.csv", summary)

    # Independent analytic controls: a fronto-parallel plane has an exact
    # zoom/translation ambiguity; a mixed-depth scene cannot fit it exactly.
    control = []
    rng = np.random.default_rng(24)
    K = np.array([[360., 0, 480], [0, 360, 270], [0, 0, 1.]])
    uv = rng.uniform([300, 160], [660, 380], (600, 2))
    for scene in ["plane_Z8", "mixed_depth_4_to_12"]:
        z = np.full(600, 8.) if scene == "plane_Z8" else rng.uniform(4, 12, 600)
        xyz = np.column_stack(((uv[:, 0]-480)*z/360, (uv[:, 1]-270)*z/360, z))
        for true_forward in [0., 1.]:
            R, t = np.eye(3), np.array([0., 0., -true_forward])
            obs, _ = project(xyz, R, t, K)
            for zoom in [1., 1.2, 1.5]:
                enlarged = K[:2, 2] + zoom*(obs-K[:2, 2])
                for mode in ["fixed_K", "known_zoom_K"]:
                    used = K.copy()
                    if mode == "known_zoom_K":
                        used[0, 0] *= zoom
                        used[1, 1] *= zoom
                    _, _, C, rmse, _ = fit_pose(xyz, enlarged, used, R, t)
                    expected = 8-(8-true_forward)/zoom if scene == "plane_Z8" and mode == "fixed_K" else true_forward
                    if scene == "plane_Z8" or mode == "known_zoom_K":
                        assert abs(C[2]-expected) < 1e-5, (scene, mode, C, expected)
                        assert rmse < 1e-5
                    control.append(dict(scene=scene, true_forward=true_forward, zoom=zoom, mode=mode,
                        estimated_forward=float(C[2]), center_error=float(np.linalg.norm(C-np.array([0,0,true_forward]))),
                        reprojection_rmse_px=rmse))
    write_csv(args.output / "synthetic_controls.csv", control)
    # Numeric sanity: correcting known zoom recovers the same rays and pose.
    corrected = [r["displacement_pct_depth"] for r in rows if r["mode"] == "known_zoom_K" and r["success"]]
    assert corrected and max(corrected) < 1e-4, max(corrected)
    assert len(images) == 89, f"Expected the 89-frame model, got {len(images)}"

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.2), layout="constrained")
    colors = {"fixed_K": "#bd3e38", "known_zoom_K": "#207a69", "zoom_underestimated_1pct": "#a87616"}
    labels = {"fixed_K": "Fixed intrinsics", "known_zoom_K": "Known zoom compensated", "zoom_underestimated_1pct": "Zoom underestimated by 1%"}
    for metric, ax, title, ylabel in [
        ("displacement_pct_depth", axes[0,0], "A  Virtual camera stays still; estimated pose changes", "False displacement / median depth (%)"),
        ("reprojection_rmse_px", axes[0,1], "B  Reprojection error reveals some failures", "Reprojection RMSE (pixels)")]:
        for mode, _ in modes:
            ss = [r for r in summary if r["mode"] == mode]
            x = [r["zoom"] for r in ss]
            ax.plot(x, [r[metric+"_median"] for r in ss], "o-", color=colors[mode], label=labels[mode], ms=4)
            ax.fill_between(x, [r[metric+"_p25"] for r in ss], [r[metric+"_p75"] for r in ss], color=colors[mode], alpha=.12)
        ax.set(xlabel="Injected zoom factor", ylabel=ylabel, title=title)
        ax.grid(alpha=.18)
    axes[0,0].legend(fontsize=8)
    selection = [r for r in rows if r["mode"] == "fixed_K" and r["zoom"] == 1.2 and r["success"]]
    axes[1,0].scatter([r["depth_iqr_over_median"] for r in selection], [r["reprojection_rmse_px"] for r in selection], s=16, alpha=.6, c=colors["fixed_K"])
    axes[1,0].set(xlabel="Depth IQR / median depth", ylabel="Reprojection RMSE (pixels)", title=f"C  Scene dependence at 1.2x ({len(selection)}/89 valid fits)")
    for scene, marker in [("plane_Z8", "o"), ("mixed_depth_4_to_12", "s")]:
        for mode in ["fixed_K", "known_zoom_K"]:
            rr = [r for r in control if r["scene"] == scene and r["mode"] == mode and r["true_forward"] == 0]
            axes[1,1].plot([r["zoom"] for r in rr], [r["estimated_forward"] for r in rr], marker=marker, color=colors[mode], linestyle="-" if scene=="plane_Z8" else "--", label=f"{scene}: {labels[mode]}")
    axes[1,1].set(xlabel="Injected zoom factor", ylabel="Estimated forward motion (synthetic units)", title="D  Independent stationary-camera controls")
    axes[1,1].legend(fontsize=7)
    fig.suptitle("Zoom-to-motion ambiguity: PnP pilot on our first CS2 reconstruction\nFixed correspondences and pose initialization; no end-to-end SLAM or independent game ground truth", fontsize=13)
    fig.savefig(args.output / "zoom_pilot.png", dpi=170)
    fig.savefig(args.output / "zoom_pilot.pdf")
    plt.close(fig)
    metadata = dict(source_commit=SOURCE_COMMIT, model_path=str(args.model.relative_to(ROOT)) if args.model.is_relative_to(ROOT) else str(args.model),
        sha256=hashes,
        frames_read=len(images), points3D_read=len(points), frames_used=len({r["frame"] for r in rows}),
        pnp_cases=len(rows), synthetic_cases=len(control), excluded=excluded, failures=failures,
        zooms=ZOOMS, max_points=args.max_points, seed=20261205,
        selection="positive depth, original reprojection <=2px, inside image at maximum zoom; same subset for all conditions",
        median_baseline_model_error_pct_depth=float(np.median([r["baseline_model_center_error_pct_depth"] for r in rows])),
        max_oracle_displacement_pct_depth=max(corrected), checks="analytic planar ambiguity, mixed-depth oracle recovery, real-observation ray invariance: passed",
        runtime_seconds_excluding_imports=time.perf_counter()-start, python=sys.version.split()[0], numpy=np.__version__, opencv=cv2.__version__, matplotlib=matplotlib.__version__, platform=platform.platform())
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    print(json.dumps(metadata, indent=2))
    print("\nzoom, mode, median false displacement (% depth), median residual (px)")
    for r in summary:
        print(r["zoom"], r["mode"], round(r["displacement_pct_depth_median"],6), round(r["reprojection_rmse_px_median"],4))


if __name__ == "__main__":
    main()
