"""Real-GT regression; placeholder frames never enter a vision or SLAM system."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import types
from pathlib import Path
import tempfile
import time

import numpy as np

from prepare_cut import LEGACY_CUTS, ROOT, image_cut, prepare, read_gt, select_gt

HERE = Path(__file__).resolve().parent
GT_ROOT = ROOT / "experiments/cs2_slam/truepaths"
SOURCE_COMMIT = "7edc1559b528a878fb519a936b7791479eecdbd7"
EXPECTED_GT_SHA = "8e6b3754deb30cfbae6f53aba77a6e10c8e646f888ed19cdc926def6a845c419"
EXPECTED_ORIGINAL_CUTS_SHA = "7d1a45b74ee49e854e869d3da39cd994d8115dcf9a37ca4ca0d87c0571c75208"


def length(g):
    return float(np.linalg.norm(np.diff(g[:, 1:4], axis=0), axis=1).sum())


def load_legacy():
    source = subprocess.check_output(["git", "show", f"{SOURCE_COMMIT}:experiments/cs2_slam/scripts/cuts.py"], cwd=ROOT)
    assert hashlib.sha256(source).hexdigest() == EXPECTED_ORIGINAL_CUTS_SHA
    module = types.ModuleType("original_team_cuts")
    exec(compile(source, "pinned_original_cuts.py", "exec"), module.__dict__)
    return module


def load_patched():
    spec = importlib.util.spec_from_file_location("legacy_team_cuts", LEGACY_CUTS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_checks():
    start = time.perf_counter()
    records = []
    checks = []
    source_hashes = {}
    legacy = load_legacy()
    patched = load_patched()
    with tempfile.TemporaryDirectory(prefix="camera-cut-regression-") as tmp:
        base = Path(tmp)
        frames = base / "fixture_frames"
        frames.mkdir()
        for i in range(900):
            (frames / f"{i+1:06d}.png").touch()
        paths = sorted(str(p) for p in frames.glob("*.png"))
        # Explicit split mode does not use d/ratio to choose a boundary. Stub only
        # image access; execute the team's actual GT-selection and export code.
        legacy.changes = lambda clip: (paths, np.zeros(900), np.zeros(900))
        patched.changes = legacy.changes
        for clip in ("clipD", "clipD2"):
            gt_path = GT_ROOT / f"{clip}_gt.tum"
            gt = read_gt(gt_path)
            source_hashes[str(gt_path.relative_to(ROOT))] = hashlib.sha256(gt_path.read_bytes()).hexdigest()
            assert source_hashes[str(gt_path.relative_to(ROOT))] == EXPECTED_GT_SHA
            duplicate = np.flatnonzero(np.diff(gt[:, 0]) == 0)
            assert len(duplicate) == 1
            boundary = int(duplicate[0]) + 2  # first second-player row, 1-based
            assert boundary == 1922
            jump = float(np.linalg.norm(gt[boundary-1, 1:4] - gt[boundary-2, 1:4]))
            for split_frame in (450, 451, 452):
                folder = base / f"{clip}_{split_frame}"
                folder.mkdir()
                np.savetxt(folder / f"{clip}_gt.tum", gt, fmt="%.9f")
                previous = Path.cwd()
                captured = io.StringIO()
                try:
                    os.chdir(folder)
                    with contextlib.redirect_stdout(captured):
                        legacy.split(clip, str(split_frame))
                finally:
                    os.chdir(previous)
                old = read_gt(folder / f"{clip}b_gt.tum")
                patched_folder = base / f"patched_{clip}_{split_frame}"
                patched_folder.mkdir()
                np.savetxt(patched_folder / f"{clip}_gt.tum", gt, fmt="%.9f")
                try:
                    os.chdir(patched_folder)
                    with contextlib.redirect_stdout(io.StringIO()):
                        patched.split(clip, str(split_frame))
                finally:
                    os.chdir(previous)
                fixed_team = read_gt(patched_folder / f"{clip}b_gt.tum")
                b_start = split_frame - 1
                new, ids = select_gt(gt, boundary, b_start, 899, 15., "after")
                before, before_ids = select_gt(gt, boundary, 0, b_start-1, 15., "before")
                old_global = old.copy()
                old_global[:, 0] += b_start / 15.
                # The first-player endpoint is an independently identified GT row.
                endpoint = gt[boundary-2]
                old_wrong = int(np.count_nonzero(np.all(np.isclose(old_global, endpoint, rtol=0, atol=1e-6), axis=1)))
                # At fixture frame 452 both shared-time rows fall just outside
                # the retained image window. Record this unaffected control too.
                assert old_wrong == int(split_frame in (450,451))
                assert np.all(ids >= boundary) and np.all(before_ids < boundary)
                assert len(np.intersect1d(ids, before_ids)) == 0
                assert np.all(np.diff(new[:, 0]) > 0) and np.all(np.diff(before[:, 0]) > 0)
                assert np.allclose(new[:, 0] + b_start/15, gt[ids-1, 0], rtol=0, atol=1e-12)
                assert np.array_equal(new[:, 1:], gt[ids-1, 1:])
                assert fixed_team.shape == new.shape
                assert np.allclose(fixed_team, new, rtol=0, atol=1e-6)
                assert abs((length(old)-length(new)) - old_wrong*jump) < 1e-6
                records.append(dict(clip=clip, fixture_first_after_frame_1based=split_frame,
                    gt_first_after_row_1based=boundary, shared_timestamp_s=float(gt[boundary-1,0]),
                    original_after_rows=len(old), corrected_after_rows=len(new),
                    original_wrong_player_rows=old_wrong, corrected_wrong_player_rows=0,
                    original_duplicate_times=int(np.count_nonzero(np.diff(old[:,0]) == 0)),
                    corrected_duplicate_times=int(np.count_nonzero(np.diff(new[:,0]) == 0)),
                    original_after_path_game_units=length(old), corrected_after_path_game_units=length(new),
                    wrongly_added_jump_game_units=old_wrong*jump,
                    denominator_inflation_pct=100*(length(old)/length(new)-1),
                    legacy_stdout=captured.getvalue()))
            # End-to-end preparation smoke check: fixtures are never decoded.
            out = base / f"prepared_{clip}"
            meta = prepare(frames, out, 15., 451, gt_path, boundary)
            assert meta["segments"]["after"]["original_clock_offset_s"] == 30.
            assert len(list((out/"before/rgb").glob("*.png"))) == 450
            assert len(list((out/"after/rgb").glob("*.png"))) == 450
            assert np.allclose(np.loadtxt(out/"after/groundtruth.tum"), select_gt(gt,boundary,450,899,15.,"after")[0], rtol=0, atol=1e-8)
            sentinel = out / "do_not_overwrite.txt"
            sentinel.write_text("keep")
            try:
                prepare(frames, out, 15., 451, gt_path, boundary)
                raise AssertionError("Output reuse was not rejected")
            except FileExistsError:
                assert sentinel.read_text() == "keep"
        checks.extend(["six real-GT original-vs-patched team-splitter regressions", "safe preparer agrees with patched team splitter", "no wrong-player rows after fix",
            "strict timestamps within segments", "positions unchanged", "original clock restored",
            "frame links and rgb manifests", "existing output refused without deleting files"])

        # A unique-timestamp control: the ordinary case still keeps source identity.
        gt = read_gt(GT_ROOT / "clipD2_gt.tum")
        gt[1921:,0] += 0.001
        out, ids = select_gt(gt,1922,450,899,15.,"after")
        assert ids.min() == 1922 and np.all(np.diff(out[:,0]) > 0)
        for kwargs in (dict(fps=0.), dict(first_after_frame=1), dict(gt_path=GT_ROOT/"clipD2_gt.tum")):
            invalid = base / "invalid_output"
            try:
                prepare(frames, invalid, **({"fps":15., "first_after_frame":451} | kwargs))
                raise AssertionError("Invalid inputs were accepted")
            except ValueError:
                assert not invalid.exists()
        checks.extend(["unique-timestamp control", "invalid fps/boundary/unpaired GT rejected before writing"])

        # Synthetic pixel fixtures verify detector plumbing, not CS2 accuracy.
        import cv2
        pix = base / "synthetic_pixel_fixture"
        pix.mkdir()
        for i in range(40):
            p = pix / f"{i+1:06d}.png"
            cv2.imwrite(str(p), np.full((24,32), 30 if i<20 else 200, dtype=np.uint8))
        a, b, _, _ = image_cut(sorted(pix.glob("*.png")))
        assert (a,b) == (19,20)
        auto = prepare(pix,base/"synthetic_auto",15.)
        assert auto["first_after_frame_1based"] == 21 and auto["gt_sha256"] is None
        for p in pix.glob("*.png"):
            cv2.imwrite(str(p),np.full((24,32),30,dtype=np.uint8))
        try:
            prepare(pix,base/"synthetic_no_cut",15.)
            raise AssertionError("Flat no-cut fixture was split")
        except ValueError as e:
            assert "No clear visual cut" in str(e)
        checks.extend(["synthetic step cut and constant-image no-cut fixtures (not real detection evidence)"])

    result = dict(source_commit=SOURCE_COMMIT, source_hashes=source_hashes,
        original_cuts_sha256=EXPECTED_ORIGINAL_CUTS_SHA,
        patched_cuts_sha256=hashlib.sha256(LEGACY_CUTS.read_bytes()).hexdigest(),
        scope="Actual D/D2 GT; explicit software fixture split frames; no decoded CS2 video or SLAM runs",
        fixture=dict(num_frames=900,fps=15.,note="placeholder files; original image-change function stubbed"),
        cases=records, passed_checks=checks,elapsed_s=time.perf_counter()-start)
    dest=HERE/"results"
    dest.mkdir(exist_ok=True)
    (dest/"boundary_regression.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"passed_checks":checks,"elapsed_s":result["elapsed_s"],"cases":len(records),
        "D2_frame451":next(r for r in records if r["clip"]=="clipD2" and r["fixture_first_after_frame_1based"]==451)},indent=2))


if __name__ == "__main__":
    run_checks()
