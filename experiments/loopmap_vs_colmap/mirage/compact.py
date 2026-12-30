from build import *
import zlib
def read(fn):
 with open(fn,'rb') as f:
  while f.readline()!=b'end_header\n':pass
  a=np.fromfile(f,dtype=[('p','<f4',3),('c','u1',3)])
  return a['p'],a['c']
d=Path(sys.argv[1])
p,c=read(d/'scene.ply')
# Retain one RGB sample per 12 cm cell. Quantize positions to centimetres for lossless transport of this derivative.
p,c=voxel(p,c,.12)
print(len(p))
a=np.rint(p*100).astype('<i2')
idx=np.lexsort((a[:,2],a[:,1],a[:,0]))
delta=np.diff(a[idx],axis=0,prepend=np.zeros((1,3),dtype='<i2'))
raw=delta.T.tobytes()+c[idx].T.tobytes()
(d/'compact.bin').write_bytes(zlib.compress(raw,6))

