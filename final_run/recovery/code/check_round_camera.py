from loopmap.inference import LoopMapper,load_images
from round_camera import configure,predict
import csv,torch
names=[r['name'] for r in csv.DictReader(open('rounds.csv'))][:16]
batch=load_images(['frames/'+n for n in names],long_side=512,resize_policy='strict')
mapper=LoopMapper.from_checkpoint('weights/model.safetensors',device='cuda')
res=mapper.loop(batch).primary
configure(mapper)
for label,x,y in zip(['camera_to_world','intrinsics'],predict(mapper,batch),(res.camera_to_world,res.intrinsics)):
    print(label,'max abs diff',float((x-y).abs().max()),flush=True)
    torch.testing.assert_close(x,y,rtol=1e-5,atol=1e-5)
print('CAMERA CHECK PASSED')
