# AI制作：剣のUI画像（Slot_Sword / Slot_Sword_Selected / Medal_Sword）を、ほかの武器と同じ作り方で作る。
# ・枠：Kenney「UI Pack - Adventure」の丸（選んでいない＝round_brown_dark、選んでいる／メダル＝round_brown）
# ・アイコン：WeaponIcons/SwordIcon.svg（白）と SwordIcon_Selected.svg（色付き）を 128x128 の png にしたもの
#   （rsvg-convert -w 128 -h 128 SwordIcon.svg -o SwordIcon.png のように変換）
# ・大きさと位置は build_ui.py（Slot）・build_ui2.py（Medal）と同じ（Slotはアイコン84、Medalは256の中に168）
import struct
import numpy as np
from PIL import Image

PACK = 'pack/Double/'   # Kenneyの部品のフォルダ（build_ui.py と同じ）
L = lambda n: Image.open(PACK + n + '.png').convert('RGBA')


def save(im, name):
    """png と、非圧縮のDDS（ほかのUIと同じ形式）を書き出す。"""
    im.save(name + '.png')
    a = np.array(im.convert('RGBA'))
    h, w = a.shape[:2]
    hdr = struct.pack('<4s31I', b'DDS ', 124, 0x100F, h, w, w * 4, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                      32, 0x41, 0, 32, 0xFF, 0xFF00, 0xFF0000, 0xFF000000, 0x1000, 0, 0, 0, 0)
    open(name + '.DDS', 'wb').write(hdr + a.tobytes())


def slot(base, icon_png, icon_size=84):
    im = L(base).copy()
    ic = Image.open(icon_png).convert('RGBA').resize((icon_size, icon_size), Image.LANCZOS)
    im.alpha_composite(ic, ((128 - icon_size) // 2, (128 - icon_size) // 2))
    return im


save(slot('round_brown_dark', 'SwordIcon.png'), 'Slot_Sword')
save(slot('round_brown', 'SwordIcon_Selected.png'), 'Slot_Sword_Selected')
medal = L('round_brown').resize((256, 256), Image.LANCZOS)
icon = Image.open('SwordIcon_Selected.png').convert('RGBA').resize((168, 168), Image.LANCZOS)
medal.alpha_composite(icon, (44, 44))
save(medal, 'Medal_Sword')
