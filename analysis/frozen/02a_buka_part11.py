"""Buka potongan arsip CODE part11 (data/code15/part2.bin, unduhan pilot yang terpotong) -> ekst/code15/part11.h5 dengan sisa diisi nol."""
import struct,zlib,os
s=open('../data/code15/part2.bin','rb');h=s.read(30);n,x=struct.unpack('<HH',h[26:30]);nm=s.read(n);ex=s.read(x);print(nm,struct.unpack('<H',h[8:10]),len(ex))
u=struct.unpack('<Q',ex[4:12])[0] if ex[:2]==b'\x01\x00' else struct.unpack('<I',h[22:26])[0];print('ukuran asli',u)
d=zlib.decompressobj(-15);o=open('ekst/code15/part11.h5','wb');w=0
while w<1_500_000_000:
    b=s.read(1<<22)
    if not b: break
    y=d.decompress(b);o.write(y);w+=len(y)
o.truncate(max(u,w));o.close();print('terurai',w)
import h5py,numpy as np
f=h5py.File('ekst/code15/part11.h5','r');[print(k,f[k].shape,f[k].dtype,f[k].chunks,f[k].id.get_offset()) for k in f]
i=f['exam_id'][:];print('id',i[:5],(i>0).sum());t=f['tracings'][:2000];print('amplitudo |x| median, p99',np.median(np.abs(t[t!=0])),np.quantile(np.abs(t),.99),'puncak II median',np.median(np.abs(t[:,:,1]).max(1)))
