"""From refined/, export a denser scene and an 8 Hz replay overlay."""
from build import names, ref, tr, ply, colors
import csv
import numpy as np
from scipy.spatial import cKDTree

assert len(names) == 10
transforms = np.load('visual/transforms.npy')
points, rgb = [], []
with open('visual/replay.csv','w') as f:
    writer = csv.writer(f)
    writer.writerow('player time_s x_m y_m z_m r g b'.split())
    for i, name in enumerate(names):
        x, _, t = ref(name)
        gt = np.loadtxt('../../bench/gt/m01_r03_'+name+'_gt.tum')
        assert gt[0,0] <= t[0] <= t[-1] <= gt[-1,0]
        times = np.arange(t[0], t[-1]+0.001, 0.125)
        xyz = np.column_stack([np.interp(times,gt[:,0],gt[:,k]) for k in (1,2,3)])*0.0254
        for stamp, pos in zip(times, xyz):
            writer.writerow([name, stamp, *pos, *colors[i]])
        with np.load(name+'.npz') as data:
            q = tr(data['pts'], transforms[i])
            cameras = tr(x, transforms[i])
            near = cKDTree(cameras).query(q,distance_upper_bound=22)[0] < 22
            keep = (q[:,2]>-12) & (q[:,2]<10) & near
            points.append(q[keep])
            rgb.append(data['rgb'][keep])
p = np.vstack(points)
good = cKDTree(p).query(p,k=5,distance_upper_bound=.19,workers=4)[0][:,-1] < .19
ply('visual/scene_dense',p[good],np.vstack(rgb)[good])
print('Dense points', good.sum())
