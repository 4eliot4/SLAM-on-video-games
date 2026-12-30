import argparse
import csv
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pycolmap as pc
from PIL import Image
from scipy.spatial.transform import Rotation

parser = argparse.ArgumentParser()
parser.add_argument("experiment", type=Path)
parser.add_argument("method", choices=["colmap", "vggt", "hybrid", "loopmap", "all"])
parser.add_argument("--dense", action="store_true", help="Run PatchMatch and fusion on COLMAP models")
parser.add_argument("--confidence", type=float, default=5.0)
parser.add_argument("--steps", type=int, help="LoopMap iterations, default adaptive")
args = parser.parse_args()
root = args.experiment.resolve()
images = root / "images"
db = root / "features.db"
settings = json.loads((root / "settings.json").read_text())
with (root / "frames.csv").open() as file:
    times = {row["image"]: float(row["video_seconds"]) for row in csv.DictReader(file)}
names = list(times)
if sorted(p.name for p in images.glob("*.png")) != names:
    raise ValueError("Image list differs from frames.csv")
width, height = Image.open(images / names[0]).size
focal = width / (2 * math.tan(math.radians(settings["hfov"]) / 2))
params = f"{focal},{focal},{width/2},{height/2}"


def save_path(folder, poses):
    rows = []
    for name in names:
        if name in poses:
            rotation = poses[name][:3, :3].T
            center = -rotation @ poses[name][:3, 3]
            rows.append([times[name], *center, *Rotation.from_matrix(rotation).as_quat()])
    np.savetxt(folder / "trajectory.tum", rows, fmt="%.10f")
    print(folder.name, len(rows), "of", len(names), "poses", flush=True)


def neural():
    import torch
    import trimesh
    from vggt.models.vggt import VGGT
    from vggt.utils.load_fn import load_and_preprocess_images
    from vggt.utils.pose_enc import pose_encoding_to_extri_intri
    from vggt.utils.geometry import unproject_depth_map_to_point_map

    folder = root / "vggt"
    folder.mkdir()
    paths = [str(images / name) for name in names]
    batch = load_and_preprocess_images(paths, mode="pad").cuda()
    model = VGGT()
    weights = Path('/tmp/vamrfast/vggt.pt')
    state = torch.load(weights, map_location="cpu", weights_only=True, mmap=True)
    model.load_state_dict(state, assign=True)
    model.cuda().eval()
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        predictions = model(batch)
    extrinsic, intrinsic = pose_encoding_to_extri_intri(
        predictions["pose_enc"].float(), batch.shape[-2:])
    poses = extrinsic[0].cpu().numpy()
    intrinsics = intrinsic[0].cpu().numpy()
    depth = predictions["depth"][0].float().cpu().numpy()
    confidence = predictions["depth_conf"][0].float().cpu().numpy()
    np.savez(folder / "cameras.npz", names=names, extrinsics=poses, intrinsics=intrinsics)
    save_path(folder, dict(zip(names, poses)))
    if not root.name.endswith('_00'):
        return
    points = unproject_depth_map_to_point_map(depth, poses, intrinsics)
    colors = (batch.permute(0, 2, 3, 1).cpu().numpy() * 255).round().astype(np.uint8)
    valid = (confidence >= args.confidence) & np.isfinite(points).all(axis=-1) & (depth[..., 0] > 0)
    # Mirror the official loader's 14-pixel rounding and symmetric padding.
    size = batch.shape[-1]
    w = round(size * width / max(width, height) / 14) * 14
    h = round(size * height / max(width, height) / 14) * 14
    mask = np.zeros((size, size), dtype=bool)
    top, left = (size-h)//2, (size-w)//2
    mask[top:top+h, left:left+w] = True
    valid &= mask
    if not valid.any():
        print("No depth survived the confidence filter; poses retained")
        return
    trimesh.PointCloud(points[valid], colors=colors[valid]).export(str(folder / "cloud.ply"))


def features():
    if db.exists():
        return
    temporary = root / "building.db"
    if temporary.exists():
        raise RuntimeError("Incomplete feature database. Use a fresh experiment.")
    reader = pc.ImageReaderOptions(camera_model="PINHOLE", camera_params=params)
    pc.extract_features(temporary, images, camera_mode=pc.CameraMode.SINGLE, reader_options=reader)
    pc.match_exhaustive(temporary)
    temporary.rename(db)


def hybrid(folder, options):
    cameras = np.load(root / "vggt/cameras.npz")
    poses = dict(zip(cameras["names"], cameras["extrinsics"]))
    seed = folder / "initial"
    seed.mkdir()
    with sqlite3.connect(db) as connection:
        records = connection.execute("SELECT image_id, name, camera_id FROM images").fetchall()
    camera_id = records[0][2]
    (seed / "cameras.txt").write_text(
        f"{camera_id} PINHOLE {width} {height} {params.replace(',', ' ')}\n")
    (seed / "points3D.txt").touch()
    with (seed / "images.txt").open("w") as file:
        for image_id, name, cid in records:
            pose = poses[name]
            quat = np.roll(Rotation.from_matrix(pose[:, :3]).as_quat(), 1)
            values = " ".join(map(str, [*quat, *pose[:, 3]]))
            file.write(f"{image_id} {values} {cid} {name}\n\n")
    triangulated = folder / "triangulated"
    triangulated.mkdir()
    model = pc.triangulate_points(pc.Reconstruction(seed), db, images, triangulated, options=options)
    if model.num_points3D() == 0:
        raise RuntimeError("VGGT poses produced no triangulated tracks")
    ba = pc.BundleAdjustmentOptions()
    ba.refine_focal_length = ba.refine_extra_params = ba.refine_principal_point = False
    pc.bundle_adjustment(model, ba)
    return model


def geometric(method):
    features()
    folder = root / method
    folder.mkdir()
    options = pc.IncrementalPipelineOptions()
    options.ba_refine_focal_length = options.ba_refine_extra_params = False
    options.min_model_size = min(10, len(names))
    if method == "colmap":
        maps = folder / "components"
        maps.mkdir()
        models = pc.incremental_mapping(db, images, maps, options=options)
        if not models:
            raise RuntimeError("No COLMAP component initialized")
        model = max(models.values(), key=lambda m: m.num_reg_images())
    else:
        model = hybrid(folder, options)
    sparse = folder / "sparse"
    sparse.mkdir()
    model.write(sparse)
    model.export_PLY(folder / "sparse.ply")
    support = {im.name: im.num_points3D for im in model.images.values()}
    (folder / "support.json").write_text(json.dumps(support, indent=2))
    save_path(folder, {im.name: im.cam_from_world().matrix() for im in model.images.values()
                       if im.has_pose and support[im.name] >= 6})
    if args.dense:
        dense = folder / "dense"
        dense.mkdir()
        pc.undistort_images(dense, sparse, images)
        pc.patch_match_stereo(dense)
        pc.stereo_fusion(dense / "fused.ply", dense, output_type="PLY")


def loopmap():
    import subprocess
    import sys
    checkpoint = Path('/tmp/vamrfast/model.safetensors')
    if not checkpoint.exists():
        subprocess.run([str(Path(sys.executable).with_name("hf")), "download",
                        "facebook/loopmap", "model.safetensors",
                        "--local-dir", str(checkpoint.parent)], check=True)
    folder = root / "loopmap"
    folder.mkdir()
    output = folder / "scene.npz"
    if not root.name.endswith('_00'):
        from loopmap.inference import LoopMapper,load_images
        batch=load_images([images/n for n in names],long_side=512,resize_policy='strict')
        mapper=LoopMapper.from_checkpoint(checkpoint,device='cuda')
        result=mapper.loop(batch).primary.to_numpy()
        poses={n:np.linalg.inv(np.vstack([c[:3],[0,0,0,1]]))[:3] for n,c in zip(names,result['camera_to_world'])}
        assert len(poses)==len(names)
        save_path(folder,poses)
        return
    command = [str(Path(sys.executable).with_name("loopmap-infer")),
               "--checkpoint", str(checkpoint), "--images", str(images),
               "--output", str(output), "--ply", str(folder / "cloud.ply")]
    if args.steps is not None:
        command.extend(["--steps", str(args.steps)])
    subprocess.run(command, check=True)
    with np.load(output) as arrays:
        poses = {}
        for name, camera in zip(arrays["frames"], arrays["camera_to_world"]):
            matrix = np.eye(4)
            matrix[:3] = camera[:3]
            poses[str(name)] = np.linalg.inv(matrix)[:3]
        if set(poses) != set(names):
            raise ValueError("LoopMap frame names differ from source")
        save_path(folder, poses)


if args.method == "all":
    import subprocess
    import sys
    failures = []
    for method in ["colmap", "vggt", "hybrid", "loopmap"]:
        command = [sys.executable, __file__, str(root), method, "--confidence", str(args.confidence)]
        if args.steps is not None:
            command.extend(["--steps", str(args.steps)])
        if args.dense:
            command.append("--dense")
        if subprocess.run(command).returncode:
            failures.append(method)
    if failures:
        raise SystemExit(f"Failed methods: {failures}")
elif args.method == "loopmap":
    loopmap()
elif args.method == "vggt":
    neural()
else:
    geometric(args.method)

