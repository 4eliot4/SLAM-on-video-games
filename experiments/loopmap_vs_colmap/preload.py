import json,subprocess as sp
from pathlib import Path
base=Path('/tmp/vamrfast')
plan=json.loads(Path('bench/plan.json').read_text())
for label in dict.fromkeys(a[1] for a in plan[3:]+plan[:3]):
    dest=base/label
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/'ready').exists():continue
    idx=[i for _,n,ii in plan if n==label for i in ii]
    assert idx==list(range(1140,idx[-1]+1,15))
    filt=f"select='between(n,1140,{idx[-1]})*not(mod(n-1140,15))',scale=960:540:flags=area"
    rc=sp.call(['ffmpeg','-y','-nostdin','-v','error','-xerror','-threads','3','-i',f'data/m01_r03_{label}_clean.avi','-vf',filt,'-fps_mode','passthrough','-threads','2','-start_number','0',str(dest/'%06d.png')])
    if rc==0 and len(list(dest.glob('*.png')))==len(idx):
        (dest/'ready').touch()
        print(label,len(idx),flush=True)
