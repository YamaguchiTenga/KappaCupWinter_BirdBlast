# tkmを読み、三角形の一覧と「どの三角形を残すか」で書き戻す（頂点や素材はそのまま）。
import struct, numpy as np
class Tkm:
    def __init__(self, path):
        self.raw=open(path,'rb').read(); d=self.raw
        ver,flat,nparts=struct.unpack_from('<BBH',d,0); o=4
        self.parts=[]
        for _ in range(nparts):
            nmat,nvert,isz=struct.unpack_from('<IIB',d,o); o+=12
            mats=[]
            for m in range(nmat):
                tex=[]
                for t in range(5):
                    l=struct.unpack_from('<I',d,o)[0]; o+=4
                    if l: tex.append(d[o:o+l].decode('latin1')); o+=l+1
                    else: tex.append('')
                mats.append(tex)
            vo=o; V=np.frombuffer(d,dtype=np.float32,count=nvert*14,offset=vo).reshape(nvert,14) if nvert else np.zeros((0,14),np.float32)
            o+=nvert*56
            lists=[]
            fmt={2:np.uint16,4:np.uint32}[isz]
            for m in range(nmat):
                npoly=struct.unpack_from('<I',d,o)[0]; start=o; o+=4
                idx=np.frombuffer(d,dtype=fmt,count=npoly*3,offset=o).reshape(-1,3).astype(np.int64); o+=npoly*3*isz
                lists.append(dict(start=start,end=o,idx=idx,isz=isz))
            self.parts.append(dict(nmat=nmat,nvert=nvert,pos=V[:,0:3].astype(np.float64),mats=mats,lists=lists))
        assert o==len(d),(o,len(d))
    def triangles(self):
        """(部品番号, 素材番号, 三角形番号, 3頂点の座標) の配列を返す"""
        out=[]
        for pi,p in enumerate(self.parts):
            for mi,l in enumerate(p['lists']):
                idx=l['idx']-1
                out.append((pi,mi,idx,p['pos'][idx]))
        return out
    def write(self, path, keep):
        """keep[(部品,素材)] = 残す三角形のbool配列"""
        d=self.raw; pieces=[]; last=0
        for pi,p in enumerate(self.parts):
            for mi,l in enumerate(p['lists']):
                k=keep.get((pi,mi))
                if k is None: continue
                pieces.append(d[last:l['start']])
                idx=l['idx'][k]
                fmt={2:np.uint16,4:np.uint32}[l['isz']]
                pieces.append(struct.pack('<I',len(idx))+idx.astype(fmt).tobytes())
                last=l['end']
        pieces.append(d[last:])
        open(path,'wb').write(b''.join(pieces))
