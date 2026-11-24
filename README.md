# Camera trajectory and dense reconstruction from CS2 gameplay

![Alt text](assets/image.png)
## Single-clip pilot

COLMAP was used to recover the first-person camera path and a colored point cloud from a 17.75-second CS2 clip. we sampled the 1920 × 1080 recording at 5 fps and resized the frames to 960 × 540. All 89 images shared a pinhole camera model. The initial horizontal field of view of 90° was an assumption, and COLMAP could refine the focal length. The estimator used only images.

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

Each row of `centers` is the estimated first-person viewpoint at one sampled frame. For visualization, connect consecutive rows and overlay the path on `dense/fused.ply`. The cloud and poses share one coordinate system and arbitrary monocular scale. Interpolation between centers draws the line. The estimated positions are the 89 sampled centers.

## Dense output

Using the recovered cameras, PatchMatch estimates per-view depths and surface normals. Stereo fusion combines observations that agree across views into `dense/fused.ply`. In the PyCOLMAP 4.2.1 environment used for this pilot, pass `output_type="PLY"` to `stereo_fusion` when writing a PLY file.


