"""design.py の内容を 3ds Max のスクリプトにする（AI制作）。"""
import numpy as np
import design as d
from geo import game_to_max

def m3(R, t):
    r = lambda v: '[%.4f,%.4f,%.4f]' % tuple(v)
    return 'matrix3 %s %s %s %s' % (r(R[0]), r(R[1]), r(R[2]), r(t))

import os, terrain
os.makedirs('terrain_out', exist_ok=True)
for a, z0, z1, col in d.TERRAIN:
    V, F = terrain.grid(z0, z1)
    VM = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)              # ゲーム → Max
    n = np.cross(VM[F[:, 1]] - VM[F[:, 0]], VM[F[:, 2]] - VM[F[:, 0]])
    F = np.where((n[:, 2] < 0)[:, None], F[:, [0, 2, 1]], F)       # Max で上向きの面にそろえる
    with open('terrain_out/ground_A%d.txt' % a, 'w') as f:
        f.write('%d %d\n' % (len(VM), len(F)))
        for v in VM: f.write('%.1f %.1f %.1f\n' % tuple(v))
        for t in F: f.write('%d %d %d\n' % tuple(t + 1))

L = []
w = L.append
w('-- AI制作：巨大な森 エリア2〜10 を置き、当たり判定を作って、エリアごとに OBJ で書き出す（gf/emit_max.py が作ったスクリプト）')
w('-- 座標：Max の -Y がゲームの前（+Z）。部品は LIB_* のインスタンス。当たり判定は COL_A<番号>_*（Collision レイヤー、隠す）')
w('(')
w('\tfn isNewArea nm = ( local r = false; for n = 2 to 16 do ( local p = "A" + n as string + "_*"; if (matchPattern nm pattern:p) or (matchPattern nm pattern:("COL_" + p)) do r = true ); r )')
w('\tfor o in (for o in objects where isNewArea o.name collect o) do delete o')
w('\t-- エリア1：道の中の背の高い飾りを外へ（戦闘中の視界のため）。クローバーは消し、大きな花は壁の外へ動かす')
w('\tfor o in (for o in objects where matchPattern o.name pattern:"A1_Clover_*" collect o) do delete o')
w('\tlocal f4 = getNodeByName "A1_Flower_4_Group_001"; if f4 != undefined do f4.pos = [-1650, -1800, 0]')
w('\tlocal f3 = getNodeByName "A1_Flower_3_Group_001"; if f3 != undefined do f3.pos = [1650, -4300, 0]')
w('\tlocal e = getNodeByName "COL_Wall_End"')
w('\tif e != undefined do delete e   -- エリア1の奥の壁は、道が続くので消す')
w('\tlocal colLayer = LayerManager.getLayerFromName "Collision"')
w('\tif colLayer == undefined do colLayer = LayerManager.newLayerFromName "Collision"')
w('\tcolLayer.isHidden = false')
w('\tlocal layers = #()')
w('\tfor n = 2 to 16 do ( local nm = "Area" + n as string; local l = LayerManager.getLayerFromName nm; if l == undefined do l = LayerManager.newLayerFromName nm; append layers l )')
w('\tlocal g1 = getNodeByName "A1_Ground"')
w('\tlocal floorMat = if g1 != undefined then g1.material else (getNodeByName "A1_Terrain").material')
w('\tif g1 != undefined do delete g1')
w('\tlocal cg = getNodeByName "COL_Ground"')
w('\tif cg != undefined do delete cg')
w('\tfor o in (for o in objects where matchPattern o.name pattern:"*_Terrain" collect o) do delete o')
w('\tfn loadGround path nm mat = (')
w('\t\tlocal f = openFile path')
w('\t\tlocal nv = readValue f; local nf = readValue f')
w('\t\tlocal vs = for i = 1 to nv collect [readValue f, readValue f, readValue f]')
w('\t\tlocal fs = for i = 1 to nf collect [readValue f, readValue f, readValue f]')
w('\t\tclose f')
w('\t\tlocal tv = for v in vs collect [v.x / 600.0, v.y / 600.0, 0]')
w('\t\tlocal m = mesh vertices:vs faces:fs tverts:tv')
w('\t\tbuildTVFaces m')
w('\t\tfor i = 1 to nf do setTVFace m i fs[i]')
w('\t\tfor i = 1 to nf do setFaceSmoothGroup m i 1')
w('\t\tupdate m; m.name = nm; m.material = mat; m')
w('\t)')
w('\tfn lay area = (LayerManager.getLayerFromName ("Area" + area as string))')
# 部品
for area, inst in d.INSTS:
    w('\t( local src = getNodeByName "LIB_%s"; local o = instance src; o.isHidden = false; o.transform = %s; o.name = uniqueName "A%d_%s_"; (lay %d).addNode o' % (inst.name, m3(inst.R, inst.t), area, inst.name, area))
    if inst.collide:
        w('\t  local c = copy o; c.name = "COL_" + o.name; colLayer.addNode c')
    w('\t)')
# 倒木・枝（枝を落とした幹）
for area, name, R, t in d.LOGS:
    w('\t( local o = copy (getNodeByName "LIB_DeadTree_1"); o.isHidden = false; o.transform = (matrix3 1); convertToMesh o')
    w('\t  local del = #{}')
    w('\t  for f = 1 to o.numfaces do ( local fv = getFace o f; if (getVert o fv.x).z > %.3f or (getVert o fv.y).z > %.3f or (getVert o fv.z).z > %.3f do del[f] = true )' % (d.LOG_CUT, d.LOG_CUT, d.LOG_CUT))
    w('\t  meshop.deleteFaces o del delIsoVerts:true')
    w('\t  addModifier o (Cap_Holes()); convertToMesh o')
    w('\t  o.transform = %s; o.name = "%s"; (lay %d).addNode o' % (m3(R, t), name, area))
    w('\t  local c = copy o; c.name = "COL_%s"; colLayer.addNode c )' % name)
# 飾りの枯れ枝（鳥の巣のふち）。当たり判定なし
for area, name, R, t in d.DECOR_LOGS:
    w('\t( local o = copy (getNodeByName "LIB_DeadTree_1"); o.isHidden = false; o.transform = (matrix3 1); convertToMesh o')
    w('\t  local del = #{}')
    w('\t  for f = 1 to o.numfaces do ( local fv = getFace o f; if (getVert o fv.x).z > %.3f or (getVert o fv.y).z > %.3f or (getVert o fv.z).z > %.3f do del[f] = true )' % (d.LOG_CUT, d.LOG_CUT, d.LOG_CUT))
    w('\t  meshop.deleteFaces o del delIsoVerts:true')
    w('\t  addModifier o (Cap_Holes()); convertToMesh o')
    w('\t  o.transform = %s; o.name = "%s"; (lay %d).addNode o )' % (m3(R, t), name, area))
# 地面（ステージ全体でつながった地形。エリアごとに1つ）
for a, z0, z1, col in d.TERRAIN:
    w('\t( local g = loadGround @"C:\\my\\Obaka\\03\\03_Shooting2\\StageMax\\terrain\\ground_A%d.txt" "A%d_Terrain" floorMat; (lay %d).addNode g' % (a, a, a) if a > 1 else '\t( local g = loadGround @"C:\\my\\Obaka\\03\\03_Shooting2\\StageMax\\terrain\\ground_A1.txt" "A1_Terrain" floorMat; (LayerManager.getLayerFromName "Area1").addNode g')
    if col: w('\t  local c = copy g; c.name = "COL_A%d_Terrain"; colLayer.addNode c' % a)
    w('\t)')
for k, (area, x0, x1, z0, z1, y, nz, col) in enumerate(d.GROUNDS):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    W, Lg = x1 - x0, z1 - z0
    ws, ls = max(2, int(W / 100)), max(2, int(Lg / 100))
    w('\t( local g = Plane name:"A%d_Ground_%d" width:%.1f length:%.1f widthsegs:%d lengthsegs:%d pos:[%.1f,%.1f,%.1f]' % (area, k, W, Lg, ws, ls, cx, -cz, y))
    w('\t  local nzm = NoiseModifier(); nzm.strength = [0,0,%.1f]; nzm.scale = 700; nzm.seed = %d; addModifier g nzm' % (nz, k + 5))
    w('\t  local m = copy floorMat; g.material = m; (lay %d).addNode g' % area)
    if col: w('\t  local c = copy g; c.name = "COL_A%d_Ground_%d"; colLayer.addNode c' % (area, k))
    w('\t)')
# 見えない壁・床の箱
for k, (area, x0, x1, y0, y1, z0, z1) in enumerate(d.WALLS):
    w('\t( local b = Box name:"COL_A%d_Box_%d" width:%.1f length:%.1f height:%.1f pos:[%.1f,%.1f,%.1f]; b.wirecolor = color 255 60 60; colLayer.addNode b )' % (area, k, x1 - x0, z1 - z0, y1 - y0, (x0 + x1) / 2, -(z0 + z1) / 2, y0))
for k, (area, x, z, r, y0, y1) in enumerate(d.CYLS):
    w('\t( local c = Cylinder name:"COL_A%d_Trunk_%d" radius:%.1f height:%.1f sides:24 pos:[%.1f,%.1f,%.1f]; colLayer.addNode c )' % (area, k, r, y1 - y0, x, -z, y0))
# 書き出し
w('\tlocal dir = @"C:\\my\\Obaka\\03\\03_Shooting2\\StageMax\\export\\"')
w('\tlocal report = ""')
w('\tfor n = 1 to 16 do (')
w('\t\tlocal pre = "A" + n as string + "_"')
w('\t\tlocal vis = for o in geometry where (matchPattern o.name pattern:(pre + "*")) and o.name != "A1_SizeRef" and not o.isHidden collect o')
w('\t\tif vis.count > 0 do ( select vis; exportFile (dir + "GiantForest_Area" + n as string + ".obj") #noPrompt selectedOnly:true using:ObjExp )')
w('\t\tlocal col = for o in objects where (matchPattern o.name pattern:("COL_" + pre + "*")) or (n == 1 and (matchPattern o.name pattern:"COL_*") and not (isNewArea o.name)) collect o')
w('\t\tfor o in col do o.material = undefined   -- 当たり判定にマテリアルは要らない（書き出しが止まることがあったので外す）')
w('\t\t-- 当たり判定は col_all.py で作るので、Max からは書き出さない（書き出しが止まることがあるため）')
w('\t\tif false and col.count > 0 do ( select col; exportFile (dir + "GiantForest_Area" + n as string + "Collision.obj") #noPrompt selectedOnly:true using:ObjExp )')
w('\t\treport += " A" + n as string + ":" + vis.count as string + "/" + col.count as string')
w('\t)')
w('\tclearSelection()')
w('\tcolLayer.isHidden = true')
w('\tstageWatchLog ("areas built" + report)')
w('\tsaveMaxFile @"C:\\my\\Obaka\\03\\03_Shooting2\\StageMax\\GiantForest.max" quiet:true')
w(')')
open('050_areas.ms', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(len(L), 'lines')
