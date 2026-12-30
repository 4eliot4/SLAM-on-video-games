"""Camera-only path for whole-round evaluations. No depth or point exports."""
import torch
from loopmap.utils.camera import encoding_to_camera, closed_form_inverse_se3

def configure(mapper):
    model = mapper.model
    refine = model.refine_latent_once
    def camera_refine(*args, **kw):
        if kw.get('retained_outputs') == 'dense':
            kw['retained_outputs'] = 'camera'
        return refine(*args, **kw)
    def decode(images, outputs, patch_token_start):
        with torch.autocast(device_type=images.device.type, enabled=False):
            pose = model.camera_head(outputs, patch_token_start=patch_token_start)
        # The model's stopping interface requires a second tensor. Never export it.
        return pose, pose.new_empty((pose.shape[0],0))
    model.refine_latent_once = camera_refine
    model.decode_refinement = decode

@torch.inference_mode()
def predict(mapper, batch):
    from loopmap.inference import _validate_images, _stopping_config
    images = _validate_images(batch).to(mapper.device).unsqueeze(0)
    out = mapper.model(images, _stopping_config(None,None), ())
    ext, intr = encoding_to_camera(out.pose_enc.float(), images.shape[-2:])
    c = torch.eye(4,device=ext.device).repeat(1,ext.shape[1],1,1)
    c[..., :3, :] = closed_form_inverse_se3(ext.reshape(-1,3,4)).reshape(1,-1,4,4)[...,:3,:]
    c = closed_form_inverse_se3(c[:,0,:3,:]).unsqueeze(1) @ c
    return c[0],intr[0]
