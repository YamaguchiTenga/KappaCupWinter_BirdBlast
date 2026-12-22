"""AI制作：ジャンプ専用の姿勢のアニメーションを2つ作る（numpy版。Blender不要）。
  Jump_Player.tka : 上がっているときの姿勢。体を丸めて翼を胸の前に寄せ、足を前へ引き寄せる（ループしない。最後の姿勢のまま）
  Fall_Player.tka : 落ちているときの姿勢。翼を少し上げて広げ、足を下へ伸ばす。翼を小さくパタパタさせる（ループする）
  12/16：最初の「バンザイ」の姿勢は不自然だったので、候補の中から C（上がる）と F（落ちる）にした。
土台は Idle_Stowed_Player.tka。銃は背中に付けたまま（Weapon_R の骨を BackPack に対して固定）。
モデルの向き：前が -Y、上が +Z。
"""
import math, numpy as np, animlib as A
FPS = 30
idle = A.load_tka('Idle_Stowed_Player.tka')
base = [m.copy() for m in idle[0][1]]
bw = A.worlds(base)
WEAPON, BACK = A.IDS['Weapon_R'], A.IDS['BackPack']
stow_rel = np.linalg.inv(bw[BACK]) @ bw[WEAPON]

def keep_gun(local):
    w = A.worlds(local)
    local[WEAPON] = np.linalg.inv(w[A.PARENTS[WEAPON]]) @ (w[BACK] @ stow_rel)

def smooth(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def mix_dir(a, b, t):
    v = np.array(a) * (1 - t) + np.array(b) * t; return v / np.linalg.norm(v)

def wing_pose(local, spread, lift=0.0, sweep_back=0.0, bend=0.0):
    """spread=0：体の横にたたむ / 1：大きく広げる。lift：上へ上げる量。bend：先（手首）を上へ曲げる量"""
    for side, sx in (('R', -1.0), ('L', 1.0)):
        w = A.worlds(local)
        up = w[A.IDS['LowerWing_' + side]][:3, 3] - w[A.IDS['UpperWing_' + side]][:3, 3]
        lo = w[A.IDS['Hand_' + side]][:3, 3] - w[A.IDS['LowerWing_' + side]][:3, 3]
        open_up = np.array([sx, -0.15 + sweep_back, 0.12 + lift])
        A.point_at(local, 'UpperWing_' + side, 'LowerWing_' + side,
                   mix_dir(up / np.linalg.norm(up), open_up / np.linalg.norm(open_up), spread))
        open_lo = np.array([sx, -0.05 + sweep_back * 1.2, 0.05 + lift + bend])
        A.point_at(local, 'LowerWing_' + side, 'Hand_' + side,
                   mix_dir(lo / np.linalg.norm(lo), open_lo / np.linalg.norm(open_lo), spread))

def legs(local, direction_l, direction_r, amount):
    """足の付け根を、指定の向きへ amount（0〜1）だけ向ける。"""
    w = A.worlds(local)
    for side, d in (('L', direction_l), ('R', direction_r)):
        cur = w[A.IDS['LowerLeg_' + side]][:3, 3] - w[A.IDS['UpperLeg_' + side]][:3, 3]
        A.point_at(local, 'UpperLeg_' + side, 'LowerLeg_' + side, mix_dir(cur / np.linalg.norm(cur), d, amount))

def jump_pose(k):
    """上がるときの姿勢（k=0：待機 → 1：ジャンプの姿勢）。
    候補C（12/16 決定）：体を丸めて翼を胸の前に寄せ、足を前へ引き寄せる「ボール」の形。前回りとの相性がよい。"""
    local = [m.copy() for m in base]
    A.rotate(local, 'Body01', A.rotmat((1, 0, 0), 18 * k))         # 体を前へ丸める
    A.rotate(local, 'Head', A.rotmat((1, 0, 0), 10 * k))           # 頭も少し下げて丸く
    wing_pose(local, 0.35 * k, lift=-0.1, sweep_back=-0.9)         # 翼を胸の前へ寄せる
    legs(local, (0.1, -0.7, -0.4), (-0.1, -0.7, -0.4), 0.85 * k)   # 足を前へ引き寄せる
    A.rotate(local, 'Tail01', A.rotmat((1, 0, 0), -12 * k))        # しっぽを上げて丸く
    keep_gun(local)
    return local

def fall_pose(k, flap):
    """落ちるときの姿勢（k=0：待機 → 1：落ちる姿勢）。flap：翼の上下（−1〜1）。
    候補F（12/16 決定）：翼を少し上げて広げ、足を下へ伸ばす「着地のかまえ」。"""
    local = [m.copy() for m in base]
    A.rotate(local, 'Body01', A.rotmat((1, 0, 0), -4 * k))         # 少し反らせる
    A.rotate(local, 'Head', A.rotmat((1, 0, 0), 8 * k))            # 下（着地する所）を見る
    wing_pose(local, 0.6 * k, lift=0.5 + 0.12 * flap, sweep_back=0.5, bend=-0.2)  # 翼を少し上げて広げる
    legs(local, (0.12, -0.45, -0.9), (-0.12, -0.45, -0.9), 0.9 * k)  # 足を前下へ伸ばす
    A.rotate(local, 'Tail01', A.rotmat((1, 0, 0), -15 * k))        # しっぽを上げる
    keep_gun(local)
    return local

# 上がる姿勢：0.1秒で姿勢を作り、0.4秒まで保つ（ループしない）
jump = []
for f in range(round(0.4 * FPS) + 1):
    t = f / FPS
    jump.append((t, jump_pose(smooth(t / 0.1))))
# 落ちる姿勢：0.48秒で1往復パタパタ（ループする）。最初からほぼ落ちる姿勢にしておく。
fall = []
FALL_LEN = 0.48
for f in range(round(FALL_LEN * FPS) + 1):
    t = f / FPS
    fall.append((t, fall_pose(1.0, math.sin(t / FALL_LEN * math.tau))))

if __name__ == '__main__':
    import sys, os
    out = sys.argv[1] if len(sys.argv) > 1 else 'out'
    os.makedirs(out, exist_ok=True)
    A.write_tka(os.path.join(out, 'Jump_Player.tka'), jump)
    A.write_tka(os.path.join(out, 'Fall_Player.tka'), fall)
    print('ok', len(jump), len(fall))
