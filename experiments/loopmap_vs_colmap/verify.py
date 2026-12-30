"""Recompute position errors from the committed CSV files. Requires NumPy only."""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
from mirage.fit import sim, tr

root = Path(__file__).resolve().parent / 'scores'


def rows(name):
    with (root / (name + '.csv')).open() as f:
        yield from csv.DictReader(f)


def rms(delta):
    return np.sqrt(np.mean(np.sum(delta**2, axis=1)))


def aligned_error(a, b):
    return tr(a, sim(a, b)) - b


def benchmark():
    groups = defaultdict(lambda: defaultdict(dict))
    for r in rows('positions'):
        groups[r['window']][r['method']][round(float(r['time_s']), 6)] = [
            float(r[k]) for k in ('local_x','local_y','local_z','ref_x_m','ref_y_m','ref_z_m')]
    scores = defaultdict(list)
    for r in rows('metrics'):
        methods = groups[r['window']]
        poses = methods[r['method']]
        keys = set(poses) if r['fit']=='available' else set.intersection(*map(set, methods.values()))
        np.testing.assert_equal(len(keys), int(r['n']))
        a = np.array([poses[t] for t in sorted(keys)])
        e = aligned_error(a[:, :3], a[:, 3:])
        ate = rms(e)
        np.testing.assert_allclose(ate, float(r['ate_m']), atol=1e-6)
        np.testing.assert_allclose(100*len(poses)/int(r['total']), float(r['coverage_pct']))
        for h in (1,5):
            pairs = [(i,j) for i,t in enumerate(sorted(keys)) for j,u in enumerate(sorted(keys))
                     if abs(u-t-h)<1e-5]
            np.testing.assert_equal(len(pairs), int(r[f'pairs_{h}s']))
            if pairs:
                disp = rms(np.array([e[j]-e[i] for i,j in pairs]))
                np.testing.assert_allclose(disp, float(r[f'disp_{h}s_m']), atol=1e-6)
        scores[r['method'], r['fit']].append(ate)
    np.testing.assert_equal(len(groups), 37)
    for r in rows('summary'):
        a = scores[r['method'],r['fit']]
        np.testing.assert_equal(len(a), 37)
        np.testing.assert_allclose(np.median(a), float(r['median_ate_m']), atol=1e-6)
        print(r['method'], r['fit'], 'median ATE (m)', round(np.median(a), 5))


def paths(file):
    return {(r['player'],round(float(r['time_s']),6)):
            np.array([float(r[k]) for k in ('x_m','y_m','z_m')]) for r in rows(file)}


def multiplayer():
    gt, old, new = map(paths, ['replay','original_paths','paths'])
    np.testing.assert_equal(len(new),943)
    for r in rows('accuracy'):
        e = np.array([new[k]-gt[k] for k in new if k[0]==r['player']])
        np.testing.assert_allclose(rms(e), float(r['ATE_m']), atol=2e-5)
    print('Pooled RMSE (m)', rms(np.array([new[k]-gt[k] for k in new])))
    keys = sorted(old.keys() & new.keys())
    np.testing.assert_equal(len(keys),783)
    for r in rows('comparison'):
        if r['player']!='ALL':
            continue
        model = old if r['run']=='original' else new
        e = aligned_error(np.array([model[k] for k in keys]), np.array([gt[k] for k in keys]))
        np.testing.assert_allclose(rms(e),float(r['rmse_m']),atol=2e-5)
        print(r['run'], 'shared samples RMSE (m)', rms(e))


if __name__ == '__main__':
    benchmark()
    multiplayer()
