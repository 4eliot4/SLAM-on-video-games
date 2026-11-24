from pathlib import Path
import pycolmap

root = Path(__file__).resolve().parent
if not (root / "selected_sparse" / "cameras.bin").exists():
    raise SystemExit("Run and inspect 03_sparse.py first.")
dense = root / "dense"
pycolmap.undistort_images(
    output_path=dense,
    input_path=root / "selected_sparse",
    image_path=root / "images",
)
options = pycolmap.PatchMatchOptions()
options.max_image_size = 960
options.geom_consistency = True
options.cache_size = 4
pycolmap.patch_match_stereo(workspace_path=dense, options=options)

fusion = pycolmap.StereoFusionOptions()
fusion.use_cache = True
fusion.cache_size = 4
pycolmap.stereo_fusion(
    output_path=dense / "fused.ply",
    workspace_path=dense,
    input_type="geometric",
    options=fusion,
)
