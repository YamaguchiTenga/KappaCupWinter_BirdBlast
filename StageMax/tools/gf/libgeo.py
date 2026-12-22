import numpy as np
def load(nm):
    V=[];F=[]
    for l in open(f'lib/{nm}.obj',errors='ignore'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '):
            idx=[int(t.split('/')[0])-1 for t in l.split()[1:]]
            for k in range(1,len(idx)-1): F.append((idx[0],idx[k],idx[k+1]))
    return np.array(V),np.array(F)
def comps(V,F):
    p=list(range(len(V)))
    def f(a):
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    for a,b,c in F:
        ra,rb,rc=f(a),f(b),f(c); p[rb]=ra; p[f(rc)]=ra
    lab=np.array([f(i) for i in range(len(V))])
    return lab
