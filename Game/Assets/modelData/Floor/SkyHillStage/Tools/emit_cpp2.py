import build_stage2 as S, math
def f(v): return f"{float(v):.1f}f"
def V3(p): return f"Vector3({f(p[0])}, {f(p[1])}, {f(p[2])})"
# ---------- カメラ ----------
cam=[]
for i,c in enumerate(S.CAMERAS):
    cam.append(f"    // {i}：{c['name']}")
    cam.append(f"    m_cameraSettings[{i}].startPosition = {V3(c['start'])};")
    cam.append(f"    m_cameraSettings[{i}].endPosition = {V3(c['end'])};")
    cam.append(f"    m_cameraSettings[{i}].cameraOffset = MakeCameraOffset({f(c['yaw'])}, {f(c['pitch'])}, {f(c['dist'])});")
    cam.append(f"    m_cameraSettings[{i}].targetOffset = {V3(c['target'])};")
    cam.append(f"    m_cameraSettings[{i}].lookAhead = {f(c['ahead'])};")
    if 'orbit' in c:
        o=c['orbit']
        cam.append(f"    // 回り込み：塔の中心からプレイヤーへの水平な向きに、水平距離{o['distance']:.0f}・高さ{o['height']:.0f}の位置へカメラを置く")
        cam.append(f"    m_cameraSettings[{i}].isOrbit = true;")
        cam.append(f"    m_cameraSettings[{i}].orbitCenter = {V3(o['center'])};")
        cam.append(f"    m_cameraSettings[{i}].orbitDistance = {f(o['distance'])};")
        cam.append(f"    m_cameraSettings[{i}].orbitHeight = {f(o['height'])};")
        cam.append(f"    // 屋上（高さ{o['top_height']:.0f}以上）では回り込まず、後ろから映す")
        cam.append(f"    m_cameraSettings[{i}].orbitTopHeight = {f(o['top_height'])};")
        cam.append(f"    m_cameraSettings[{i}].orbitBaseOffset = m_cameraSettings[{i}].cameraOffset;")
    cam.append("")
open('cpp2/camera_init.txt','w').write("\n".join(cam))
# ---------- 戦闘 ----------
main=[b for b in S.BATTLES if b['main']]; side=[b for b in S.BATTLES if not b['main']]
names={'village':'村の広場。奥の見張り台（高さ+140）にアーチャー。木箱の段差から登るか、風で落とすか、ボムを投げ込む',
 'sky':'空の庭（最後の戦闘）。奥の遺跡の上にアーチャー、周りにコウモリ。入ると入口の壁が閉じる',
 'meadow':'はじまりの草原。キノコだけの小さな戦闘（素通りできる）',
 'terrace':'段々の坂。段の上にキノコ、いちばん上に植物（素通りできる）',
 'bridge':'谷の橋。コウモリ（素通りできる）',
 'tower':'見張り塔。足場の上にキノコ、屋上にアーチャー、周りにコウモリ（素通りできる）'}
lines=[]; k=0
for b in main+side:
    c,hs=b['entry']; 
    gate=b.get('gate'); g=gate if gate else ((0,0,0),0,0)
    prereq='nullptr' if (not b['main'] or k==0) else f"&m_battleAreas[{k-1}]"
    lines.append(f"    // {k}：{names[b['name']]}")
    lines.append(f"    m_battleAreas[{k}].Initialize({V3(c)}, {V3(hs)},")
    lines.append(f"        {V3(g[0]) if gate else 'Vector3::Zero'}, {f(g[1])}, {f(g[2])},")
    lines.append("        {")
    for p,t in b['spawns']:
        lines.append(f"            {{ {V3(p)}, EnemyType::{t} }},")
    lines.append(f"        }}, {prereq}, {'true' if b['main'] else 'false'});")
    lines.append(""); k+=1
open('cpp2/battles.txt','w').write("\n".join(lines))
focus=",\n".join(f"        CameraFocusRequest{{ {V3(b['focus'][0])}, {V3(b['focus'][1])} }}" for b in main)
rp=",\n".join("        "+V3(p) for p in S.RETURN_POINTS)
open('cpp2/meta.txt','w').write(f"MAIN={len(main)} ALL={len(S.BATTLES)} RP={len(S.RETURN_POINTS)}\n{focus}\n---\n{rp}\n")
print(open('cpp2/meta.txt').read())
