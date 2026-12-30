"""Run after fast.py to export unaligned positions and simultaneous replay references."""
import csv
import json
from pathlib import Path
import numpy as np

base = Path('bench')
with (base/'positions.csv').open('w') as f:
    writer = csv.writer(f)
    writer.writerow('window method time_s local_x local_y local_z ref_x_m ref_y_m ref_z_m'.split())
    for j, player, frames in json.loads((base/'plan.json').read_text()):
        gt = np.loadtxt(base/'gt'/f'm01_r03_{player}_gt.tum')
        window = f'{player}_{j:02}'
        for path in sorted((base/window).glob('*/trajectory.tum')):
            for t, *x in np.loadtxt(path,ndmin=2):
                assert gt[0,0] <= t <= gt[-1,0]
                ref = [np.interp(t,gt[:,0],gt[:,i])*0.0254 for i in (1,2,3)]
                writer.writerow([window,path.parent.name,t,*x[:3],*ref])
