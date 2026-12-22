"""AI制作（12/18）：今コードに書いてある「置き場所」を読み出して、3ds Max に目印を置く MaxScript（PlaceMarkers.ms）を作る。
python make_markers_ms.py <プロジェクトのフォルダ> <出力する.ms>
目印はすべて、ダミー「StageLevel」の子にする（K2の書き出しの「Save Level」は、このダミーの子をレベル（tkl）に書く）。
名前の決まり（ゲームはこの名前で読む。くわしくは StageMax/MaxでのステージXXX.md）：
  RP_000          落ちたときに戻る地点（番号の順に進む）
  CAM_07_S/_E     カメラの区間7の始点と終点
  BA_00           戦闘の範囲（箱。中心と大きさ）      BA_00_GATE  戦闘の壁の位置（横の大きさ×100が壁の幅）
  EN_00_Mushroom_0  戦闘0で出る敵（種類：Mushroom / Plant / GoblinArcher / Bat）
  FALL_00         落ちたら戻す範囲（箱。箱の中心の高さより下に落ちたら戻す）
  GOAL            ゴール        CB_00  谷の崩れるブロック（上面の中心）
  ROCK_00         谷の落石（地面の位置）   WIND_00  谷の強い風の範囲（箱）
座標：ゲーム (x, y, z) → Max (x, -z, y)。箱は 200×200×200 の箱を拡大して大きさを表す（拡大率×100 = 半分の大きさ）。
"""
import re, sys
from pathlib import Path
import numpy as np
root = Path(sys.argv[1]); out = Path(sys.argv[2])
G = root / 'Game'
def src(name): return (G / name).read_text(encoding='utf-8-sig').replace('\r\n', '\n')
CANYON = np.array([10000.0, 1020.0, 56000.0])

def to_py(expr):
    e = re.sub(r'(\d)f\b', r'\1', expr)
    e = e.replace('CanyonOffset', 'V(10000,1020,56000)').replace('Vector3::Zero', 'V(0,0,0)')
    e = re.sub(r'Vector3\(', 'V(', e)
    e = re.sub(r'EnemyType::(\w+)', r'"\1"', e)
    return e
def V(*a): return np.array(a, float)
def ev(expr): return eval(to_py(expr), {'V': V})

stage = src('Stage.cpp'); cam = src('FixedCameraController.cpp'); lay = src('CanyonLayout.h')
markers = []   # (kind, name, game_pos, half or None)
# 戻る地点：森と丘（29）＋崖登り（2）＋谷（13）
blk = stage[stage.index('const Vector3 baseReturnPoints[ClimbFirstReturnPoint] = {'):]
blk = blk[:blk.index('};')]
rps = [ev(m.group(0)) for m in re.finditer(r'Vector3\([^)]*\)', blk)]
blk = stage[stage.index('const Vector3 ClimbReturnPoints[] = {'):]; blk = blk[:blk.index('};')]
rps += [ev(m.group(0)) for m in re.finditer(r'Vector3\([^)]*\)', blk)]
blk = lay[lay.index('const Vector3 ReturnPoints[] = {'):]; blk = blk[:blk.index('};')]
rps += [ev(m.group(0)) + CANYON for m in re.finditer(r'Vector3\([^)]*\)', blk)]
assert len(rps) == 44, len(rps)
for i, p in enumerate(rps): markers.append(('point', f'RP_{i:03d}', p, None))
# カメラの区間
for m in re.finditer(r'm_cameraSettings\[(\d+)\]\.(start|end)Position = (Vector3\([^)]*\));', cam):
    p = ev(m.group(3))
    if p[1] < -50000: continue
    markers.append(('point', f'CAM_{int(m.group(1)):02d}_{"S" if m.group(2) == "start" else "E"}', p, None))
# 戦闘
for m in re.finditer(r'\n(\s*)(if \(false\) )?InitializeBattleArea\((\d+), (.*?)\n\s*\}, (.*?)\);', stage, re.S):
    if m.group(2): continue
    idx = int(m.group(3)); body = m.group(4)
    head, spawns = body.split('{', 1)
    args = [a.strip() for a in re.split(r',(?![^()]*\))', head) if a.strip()]
    center, half, gate, width = ev(args[0]), ev(args[1]), ev(args[2]), float(to_py(args[3]))
    markers.append(('box', f'BA_{idx:02d}', center, half))
    if width > 0: markers.append(('gate', f'BA_{idx:02d}_GATE', gate, np.array([width / 2, 100, 50])))
    count = {}
    for s in re.finditer(r'\{\s*(.*?Vector3\([^)]*\)[^,]*),\s*EnemyType::(\w+)\s*\}', spawns):
        t = s.group(2); k = count.get(t, 0); count[t] = k + 1
        markers.append(('enemy', f'EN_{idx:02d}_{t}_{k}', ev(s.group(1)), None))
# 落ちたら戻す範囲
blk = stage[stage.index('const FallZone FallZones[] ='):]; blk = blk[:blk.index('};')]
for i, m in enumerate(re.finditer(r'\{\s*(-?[\d.]+)f,\s*(-?[\d.]+)f,\s*(-?[\d.]+)f,\s*(-?[\d.]+)f,\s*(-?[\d.]+)f\s*\}', blk)):
    x0, x1, z0, z1, h = map(float, m.groups())
    markers.append(('box', f'FALL_{i:02d}', np.array([(x0 + x1) / 2, h, (z0 + z1) / 2]), np.array([(x1 - x0) / 2, 20, (z1 - z0) / 2])))
# ゴール
g = re.search(r'Vector3 m_goalPosition\{\s*(-?[\d.]+)f,\s*(-?[\d.]+)f,\s*(-?[\d.]+)f\s*\}', src('Stage.h'))
markers.append(('point', 'GOAL', np.array([float(v) for v in g.groups()]), None))
# 谷のギミック
blk = lay[lay.index('const Vector3 CrumblingBlocks[] = {'):]; blk = blk[:blk.index('};')]
for i, m in enumerate(re.finditer(r'Vector3\([^)]*\)', blk)): markers.append(('point', f'CB_{i:02d}', ev(m.group(0)) + CANYON, None))
blk = lay[lay.index('const Rock Rocks[] = {'):]; blk = blk[:blk.index('};')]
for i, m in enumerate(re.finditer(r'\{\s*(Vector3\([^)]*\))', blk)): markers.append(('point', f'ROCK_{i:02d}', ev(m.group(1)) + CANYON, None))
blk = lay[lay.index('const Wind Winds[] = {'):]; blk = blk[:blk.index('};')]
for i, m in enumerate(re.finditer(r'\{\s*(Vector3\([^)]*\)),\s*(Vector3\([^)]*\))', blk)):
    markers.append(('box', f'WIND_{i:02d}', ev(m.group(1)) + CANYON, ev(m.group(2))))

def mx(p): return '[%.1f,%.1f,%.1f]' % (p[0], -p[2], p[1])
COL = {'RP': '[40,200,255]', 'CAM': '[255,220,40]', 'BA': '[255,80,80]', 'EN': '[255,120,0]', 'FALL': '[120,120,255]', 'GOAL': '[60,255,60]', 'CB': '[200,120,60]', 'ROCK': '[160,160,160]', 'WIND': '[120,255,220]'}
L = []
w = L.append
w('-- AI制作：make_markers_ms.py が作った。今のゲームの「置き場所」を、名前付きの目印として置く。')
w('-- 実行すると、前に置いた目印（StageLevel の子のうち、目印の名前の物だけ）を消して置き直す。小物（部品）や COL_ の箱は消さない。')
w('(')
w('\tlocal root = getNodeByName "StageLevel"')
w('\tlocal prefixes = #("RP_", "CAM_", "BA_", "EN_", "FALL_", "CB_", "ROCK_", "WIND_")')
w('\tfn isMarker nm prefixes = ( if nm == "GOAL" do return true; for p in prefixes do if (substring nm 1 p.count) == p do return true; false )')
w('\tif root != undefined do ( for c in (for c in root.children where isMarker c.name prefixes collect c) do delete c )')
w('\tif root == undefined do ( root = Dummy name:"StageLevel" pos:[0,0,0] boxsize:[300,300,300] )')
w('\tlocal layer = LayerManager.getLayerFromName "StageLevel_Markers"')
w('\tif layer == undefined do layer = LayerManager.newLayerFromName "StageLevel_Markers"')
w('\tlayer.addNode root')
w('\tfn pt nm p c sz = ( local o = Point name:nm pos:p size:sz cross:true box:true wirecolor:c; o.parent = root; layer.addNode o; o )')
w('\tfn bx nm p s c = ( local o = Box name:nm width:200 length:200 height:200 wirecolor:c; o.pivot = o.center; o.pos = p; o.scale = s; o.boxmode = true; o.renderable = false; o.parent = root; layer.addNode o; o )')
for kind, name, p, half in markers:
    c = COL[name.split('_')[0]]
    if kind in ('point', 'enemy'):
        size = 120 if kind == 'enemy' else (200 if name.startswith(('RP', 'GOAL')) else 150)
        w(f'\tpt "{name}" {mx(p)} {c} {size}')
    else:
        s = '[%.4f,%.4f,%.4f]' % (half[0] / 100, half[2] / 100, half[1] / 100)
        w(f'\tbx "{name}" {mx(p)} {s} {c}')
w('\tformat "目印を % 個置きました。\\n" root.children.count')
w(')')
out.write_text('\n'.join(L) + '\n', encoding='utf-8-sig')
kinds = {}
for _, n, _, _ in markers: kinds[n.split('_')[0]] = kinds.get(n.split('_')[0], 0) + 1
print(len(markers), kinds)
