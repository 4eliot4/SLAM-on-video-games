from pathlib import Path
import cv2
root=Path(__file__).resolve().parents[1]
out=root/'data/walk_crop_frames'
out.mkdir(exist_ok=True)
paths=sorted((root/'data/walk_frames').glob('*.jpg'))
with (root/'data/manifest_walk_crop.txt').open('w') as f:
    for i,path in enumerate(paths):
        im=cv2.imread(str(path))
        dest=out/path.name
        assert cv2.imwrite(str(dest),im[60:390,:],[cv2.IMWRITE_JPEG_QUALITY,95])
        f.write(f'{i/30:.9f} "{dest}"\n')
s=(root/'data/pubg_fov90.yaml').read_text()
s=s.replace('Camera1.cy: 270.0','Camera1.cy: 210.0').replace('Camera.height: 540','Camera.height: 330')
(root/'data/pubg_walk_crop.yaml').write_text(s)
print(f'Prepared {len(paths)} cropped frames; cy corrected by -60 px; fx/fy unchanged.')
