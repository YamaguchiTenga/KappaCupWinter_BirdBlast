import numpy as np, sys
import design as d
from geo import *
def world(areas):
    w=World()
    for a,i in d.INSTS:
        if a in areas and i.collide: w.add_inst(i)
    for a,x0,x1,y0,y1,z0,z1 in d.WALLS:
        if a in areas and (y1-y0)<=260: w.add_box(x0,x1,y0,y1,z0,z1)   # 床の箱（倒木）
    for a,nm,R,t in d.LOGS:
        if a in areas: w.add_inst(Inst('DeadTree_1',R,t), d.LOG_MASK)
    import terrain
    for a,z0,z1,col in d.TERRAIN:
        if a in areas and col:
            V,F=terrain.grid(z0,z1); w.add_mesh(V,F)
    w.build(); return w
def test(name, areas, box, start, goal, step=50):
    w=world(areas); pts=w.stand_points(*box,step=step)
    ok,p=reach(pts,start,goal,rise=100,dist=420)
    print(name, ok, np.round(p[-1]) if ok else np.round(p))
if not (len(sys.argv) > 1 and sys.argv[1] == 'canopy'):
  test('A2 log',[2,3],(-1000,1000,6700,10400),(0,6750,0),(0,10300,0))
  test('A4 climb',[4],(-1200,1200,13300,15600),(0,13350,0),(0,15400,480))
  test('A5 rocks',[4,5,6],(-1200,1200,16000,18800),(0,16300,480),(0,18600,480))
  test('A8 branch',[7,8,9],(1000,3500,22400,28000),(1659,22482,2600),(d.PLAT_C[0],d.PLAT_C[1],2600),step=60)
if len(sys.argv) > 1 and sys.argv[1] == 'canopy':
    P = d.PLAT_C
    test('A11 branch1+spiral2', [9, 11], (P[0], d.TOP2[0] + 600, 25800, 28000), (P[0] + 1000, P[1] + 400, 2600), (d.TOP2[0], d.TOP2[2], d.TOP2[1]), step=60)
    test('A12 branch2+pads1', [11, 12, 13], (d.TOP2[0] - 300, 10800, 26000, 32400), (d.TOP2[0], d.TOP2[2], d.TOP2[1]), (d.PADS1[-1][0], d.PADS1[-1][2], d.PADS1[-1][1]), step=60)
    test('A14 arena4', [13, 14], (8500, 12000, 31500, 35600), (d.PADS1[-1][0], d.PADS1[-1][2], d.PADS1[-1][1]), (d.ARENA4[0], d.ARENA4[1], d.Y4), step=70)
    test('A15 branch3+pads2', [14, 15], (5700, 10500, 34200, 38900), (d.ARENA4[0] - 900, d.ARENA4[1] + 800, d.Y4), (d.PADS2[-1][0], d.PADS2[-1][2], d.PADS2[-1][1]), step=60)
    test('A10 nest', [15, 10], (5000, 8000, 38000, 42500), (d.PADS2[-1][0], d.PADS2[-1][2], d.PADS2[-1][1]), (d.GOAL[0], d.GOAL[2], d.GOAL[1]), step=70)
