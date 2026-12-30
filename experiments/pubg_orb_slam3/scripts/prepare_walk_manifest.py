"""Create a checkout-local 30 fps manifest for the extracted walking clip."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
frames = sorted((root / 'data/walk_frames').glob('*.jpg'))
if not frames:
    raise SystemExit('No walking frames found. Extract them first; see REPRODUCING.md.')
with (root / 'data/manifest_walk.txt').open('w') as stream:
    for index, frame in enumerate(frames):
        stream.write(f'{index / 30:.9f} "{frame}"\n')
print(f'Wrote {len(frames)} frame paths.')
