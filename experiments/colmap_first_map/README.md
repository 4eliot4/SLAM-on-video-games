[Front page](../../README.md) · [All parts](../README.md) · [Wiki](../../wiki/Home.md)

# The first 3D map: camera path and dense reconstruction from one CS2 clip

- **Question:** Can offline structure from motion turn a short piece of gameplay into a camera path and a 3D scene?
- **Result (24 November):** Yes. COLMAP places all 89 pictures of a 17.75 s clip in one map with 21,930 points and a reprojection error of 0.393 pixels, and fills it to 873,159 coloured points. Its accuracy in metres was not measured.
- **In the project:** Our first 3D map of the game. It showed that working offline, with all pictures at once, can give a complete map. The [zoom test](../zoom_pose_pilot/README.md) reads this map.

![The dense point cloud of the first map](overview.jpg)

## Single-clip pilot

COLMAP was used to recover the first-person camera path and a colored point cloud from a 17.75-second CS2 clip. We sampled the 1920 × 1080 recording at 5 fps and resized the frames to 960 × 540. All 89 images shared a pinhole camera model. The initial horizontal field of view of 90° was an assumption, and COLMAP could refine the focal length. The estimator used only images.

| Quantity | Result |
|---|---:|
| Images registered in one reconstruction | 89 / 89 |
| Sparse landmarks | 21,930 |
| Mean sparse reprojection error | 0.393 pixels |
| Vertices in the fused dense cloud | 873,159 |

The reprojection error measures how closely the recovered landmarks project back onto the observed image features. Camera-position accuracy and dense surface accuracy remain unmeasured for this clip.

## Recovering the trajectory

COLMAP matches SIFT features across frames, initializes a map from two views, and registers additional views using 2D–3D correspondences. Triangulation adds landmarks, and bundle adjustment refines the poses and landmarks together. The trajectory is already present at the end of sparse reconstruction.

In `selected_sparse/images.txt`, the pose for each registered image maps world coordinates to camera coordinates as **Xc = R Xw + t**. The camera center C is the world point that satisfies **R C + t = 0**, so **C = −Rᵀt**. The following code reads the same poses from the sparse model and orders them by the zero-padded frame filenames.

```python
import numpy as np
import pycolmap

model = pycolmap.Reconstruction("selected_sparse")
frames = sorted(model.images.values(), key=lambda image: image.name)
centers = np.stack([image.projection_center() for image in frames])
```

Each row of `centers` is the estimated first-person viewpoint at one sampled frame. For visualization, connect consecutive rows and overlay the path on `dense/fused.ply` (written by `04_dense.py`; the file is too large for this repository). The cloud and poses share one coordinate system and arbitrary monocular scale. Interpolation between centers draws the line. The estimated positions are the 89 sampled centers.

## Dense output

Using the recovered cameras, PatchMatch estimates per-view depths and surface normals. Stereo fusion combines observations that agree across views into `dense/fused.ply`. In the PyCOLMAP 4.2.1 environment used for this pilot, pass `output_type="PLY"` to `stereo_fusion` when writing a PLY file.


