"""付属GetHitOneWeapon.fbxを、現在の鳥の骨格へ合わせてTKAに変換する（AI実装）。
モーション自体はTinyBirdDuoの付属素材。体の動きは確認用プレビューと同じ変換を使う。
blender -b --python ConvertPlayerHitAnimation.py -- <project folder> <output folder>
ゲーム側の操作不能時間0.3秒に合わせて短くし、銃は背中に収納する。
"""
from pathlib import Path
import bpy, sys, struct, json, math
from mathutils import Matrix

args=sys.argv[sys.argv.index('--')+1:]
root,out=map(lambda p:Path(p).resolve(),args[:2]);out.mkdir(parents=True,exist_ok=True)
assets=root/'Game/Assets/modelData/Player'
original=assets.parent/'TinyBirdDuo/Animation'
bpy.ops.wm.read_factory_settings(use_empty=True)

def matrix(data,at):
    values=struct.unpack_from('<12f',data,at);result=Matrix.Identity(4)
    for c in range(4):
        for r in range(3):result[r][c]=values[c*3+r]
    return result

data=(assets/'Player_WithGunMount.tks').read_bytes();count=struct.unpack_from('<I',data)[0]
names,parents,at=[],[],4
for i in range(count):
    length=data[at];names.append(data[at+1:at+1+length].decode());at+=length+2
    parents.append(struct.unpack_from('<i',data,at)[0]);at+=100
assert at==len(data)
ids={n:i for i,n in enumerate(names)}

def load_first_frame(name):
    d=(assets/name).read_bytes();keys,events=struct.unpack_from('<II',d)
    assert events==0 and keys%count==0 and len(d)==8+keys*56
    return [matrix(d,16+i*56) for i in range(count)]

def worlds(local):
    result=[]
    for i,p in enumerate(parents):result.append(local[i] if p<0 else result[p]@local[i])
    return result

ref_local=load_first_frame('Idle_Player.tka');ref_world=worlds(ref_local)
stowed=worlds(load_first_frame('Idle_Stowed_Player.tka'))
gun,back=ids['Weapon_R'],ids['BackPack']
stow_relative=stowed[back].inverted()@stowed[gun]

def import_motion(path):
    before=set(bpy.context.scene.objects);bpy.ops.import_scene.fbx(filepath=str(path))
    added=set(bpy.context.scene.objects)-before
    return next(o for o in added if o.type=='ARMATURE'),added

arm,added=import_motion(original/'Idle/IdleOneWeapon.fbx')
bpy.context.scene.frame_set(round(arm.animation_data.action.frame_range[0]))
source_ref={p.name:p.matrix.copy() for p in arm.pose.bones}
source_parents={p.name:p.parent.name if p.parent else None for p in arm.pose.bones}
for o in added:bpy.data.objects.remove(o,do_unlink=True)
scale=(ref_world[ids['Head']].translation-ref_world[ids['Pelvis']].translation).length
scale/=(source_ref['Head'].translation-source_ref['Pelvis'].translation).length

def retarget(pose):
    world=[]
    for i,name in enumerate(names):
        parent=parents[i]
        if name not in pose:
            world.append(ref_local[i].copy() if parent<0 else world[parent]@ref_local[i]);continue
        src,ref=pose[name],source_ref[name]
        delta=src.to_quaternion()@ref.to_quaternion().inverted()
        new=delta.to_matrix().to_4x4()@ref_world[i]
        new.translation=ref_world[i].translation if parent<0 else (world[parent]@ref_local[i]).translation
        sp=source_parents[name]
        if sp is None:
            new.translation=ref_world[i].translation+(src.translation-ref.translation)*scale
        else:
            local_delta=(pose[sp].inverted()@src).translation-(source_ref[sp].inverted()@source_ref[name]).translation
            new.translation+=pose[sp].to_quaternion()@local_delta*scale
        world.append(new)
    local=[w.copy() if p<0 else world[p].inverted()@w for w,p in zip(world,parents)]
    # 腕の動きは残し、銃の骨だけ背中に対する位置・向きを保つ。
    local[gun]=world[parents[gun]].inverted()@(world[back]@stow_relative)
    return local

arm,added=import_motion(original/'MISC/GetHitOneWeapon.fbx')
first,last=arm.animation_data.action.frame_range
frames=[];output_duration=0.3;max_stow_error=0.0
for f in range(round(first),round(last)+1):
    bpy.context.scene.frame_set(f)
    local=retarget({p.name:p.matrix.copy() for p in arm.pose.bones})
    world=worlds(local);relative=world[back].inverted()@world[gun]
    error=max(abs(relative[r][c]-stow_relative[r][c]) for r in range(4) for c in range(4))
    max_stow_error=max(max_stow_error,error)
    assert error<0.0001
    time=(f-first)/(last-first)*output_duration
    frames.append((time,local))
result=bytearray(struct.pack('<II',len(frames)*count,0))
for time,local in frames:
    for bone,m in enumerate(local):
        values=[m[r][c] for c in range(4) for r in range(3)]
        assert all(math.isfinite(v) for v in values)
        assert abs(m.to_3x3().determinant())>1e-8
        result+=struct.pack('<If12f',bone,time,*values)
(out/'Hit_Stowed_Player.tka').write_bytes(result)
report=dict(animation_source='TinyBirdDuo/Animation/MISC/GetHitOneWeapon.fbx',
    original_motion_ai_created=False,conversion_ai_implemented=True,
    bones=count,frames=len(frames),original_duration=(last-first)/30,
    playback_duration=output_duration,gun_stays_on_back=True,max_gun_attachment_error=max_stow_error,
    preview_retarget_algorithm_preserved=True)
(out/'HitAnimationInfo.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
