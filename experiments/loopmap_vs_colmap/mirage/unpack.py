import struct,zlib,array,math,csv,random
b=zlib.decompress(open("compact.bin","rb").read())
n=len(b)//9
assert n*9==len(b)
from itertools import accumulate
v=[list(accumulate(array.array('h',b[j*n*2:(j+1)*n*2]))) for j in range(3)]
pack=struct.Struct('<fffBBB').pack
def save(name,body):
 assert len(body)%15==0
 h=f"""ply
format binary_little_endian 1.0
comment Mirage LoopMap - visual merge - global replay frame - metres Z up
element vertex {len(body)//15}
property float x
property float y
property float z
property uchar red
property uchar green
property uchar blue
end_header
"""
 with open(name+'.ply','wb') as f:f.write(h.encode());f.write(body)
 print(name,len(body)//15)
cloud=bytearray()
for x,y,z,r,g,b0 in zip(*v,b[n*6:7*n],b[7*n:8*n],b[8*n:]):
 cloud.extend(pack(x*.01,y*.01,z*.01,r,g,b0))
save('Mirage_scene',cloud)
route=bytearray()
random.seed(0)
prev={}
for row in list(csv.reader(open('paths.csv')))[1:]:
 name=row[0];a=list(map(float,row[2:5]));color=list(map(int,row[5:8]))
 if name in prev:
  u=prev[name];length=math.dist(u,a)
  if length<=9:
   steps=max(2,int(length*24))
   for j in range(steps):
    for k in range(5):
     q=[s+(t-s)*j/steps+random.uniform(-.08,.08) for s,t in zip(u,a)]
     route.extend(pack(*q,*color))
 prev[name]=a
assert len(prev)==10
save('Mirage_routes',route)
save('Mirage_with_routes',cloud+route)
