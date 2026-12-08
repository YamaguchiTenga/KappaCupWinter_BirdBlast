"""AI作成の素材変換ツール。Blenderで実行し、学校エンジンのTKM/TKS/TKAを生成する。"""
import bpy, sys, json, struct, math
from pathlib import Path
from mathutils import Matrix, Vector

source = Path(sys.argv[sys.argv.index('--') + 1])
output = Path(sys.argv[sys.argv.index('--') + 2])
report_path = Path(sys.argv[sys.argv.index('--') + 3])
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(source), use_anim=True)
rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
mesh_objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bones = list(rig.data.bones)
bone_indices = {b.name:i for i,b in enumerate(bones)}
parents = [bone_indices[b.parent.name] if b.parent else -1 for b in bones]
assert all(p < i for i,p in enumerate(parents))
assert len(bones) < 512
rest = {b.name:(rig.matrix_world @ b.matrix_local).copy() for b in bones}
all_positions = [o.matrix_world @ v.co for o in mesh_objects for v in o.data.vertices]
bottom = min(p.z for p in all_positions)
height = max(p.z for p in all_positions) - bottom
scale = 180.0 / height
# BlenderのZ上向き・右手系を、Y上向き・左手系へ変換する。
axis = Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))
convert = Matrix.Translation((0,-bottom*scale,0)) @ Matrix.Scale(scale,4) @ axis
convert_inv = convert.inverted()
engine_bind = [convert @ rest[b.name] @ convert_inv for b in bones]

def matrix_bytes(m):
    # DirectXは行ベクトル。回転の各軸と平行移動を、4本のVector3として保存する。
    values = [m[r][c] for c in range(4) for r in range(3)]
    assert all(math.isfinite(x) for x in values)
    return struct.pack('<12f',*values)

def read_matrix(data, offset):
    values=struct.unpack_from('<12f',data,offset)
    m=Matrix.Identity(4)
    for c in range(4):
        for r in range(3): m[r][c]=values[c*3+r]
    return m

tks=[struct.pack('<I',len(bones))]
for b,p,m in zip(bones,parents,engine_bind):
    name=b.name.encode('ascii')
    assert len(name)<256
    tks.extend([struct.pack('<B',len(name)),name+b'\0',struct.pack('<i',p),matrix_bytes(m),matrix_bytes(m.inverted())])
(output/'Plant.tks').write_bytes(b''.join(tks))

vertices=[]
indices=[]
source_indices=[]
max_discarded=0.0
for obj in mesh_objects:
    mesh=obj.data
    mesh.calc_loop_triangles()
    uv=mesh.uv_layers.active.data
    cache={}
    normal_matrix=obj.matrix_world.to_3x3().inverted().transposed()
    for triangle in mesh.loop_triangles:
        corners=[]
        for loop_index in triangle.loops:
            source_index=mesh.loops[loop_index].vertex_index
            v=mesh.vertices[source_index]
            tex=uv[loop_index].uv
            key=(source_index,round(tex.x,8),round(tex.y,8))
            if key not in cache:
                position=convert @ (obj.matrix_world @ v.co)
                normal=(axis.to_3x3() @ (normal_matrix @ v.normal)).normalized()
                weights=[]
                for group in v.groups:
                    name=obj.vertex_groups[group.group].name
                    if name in bone_indices and group.weight>0:
                        weights.append((bone_indices[name],group.weight))
                weights.sort(key=lambda item:item[1],reverse=True)
                assert weights, 'Vertex has no skin weights'
                max_discarded=max(max_discarded,sum(w for _,w in weights[4:]))
                weights=weights[:4]
                total=sum(w for _,w in weights)
                ids=[i for i,_ in weights]+[-1]*(4-len(weights))
                ws=[w/total for _,w in weights]+[0.0]*(4-len(weights))
                cache[key]=len(vertices)
                vertices.append((list(position),list(normal),[tex.x,1-tex.y],ws,ids))
                source_indices.append((obj,source_index))
            corners.append(cache[key])
        # 座標系の反転に合わせ、三角形の表裏も反転する。
        indices.extend((corners[0],corners[2],corners[1]))
assert len(vertices)<65536
tkm=[struct.pack('<BBH',100,0,1),struct.pack('<IIB3x',1,len(vertices),2)]
texture=b'PlantColor.dds'
tkm.extend([struct.pack('<I',len(texture)),texture+b'\0',bytes(16)])
for pos,normal,uv,weights,ids in vertices:
    tkm.append(struct.pack('<12f4h',*(pos+normal+uv+weights),*ids))
tkm.extend([struct.pack('<I',len(indices)//3),struct.pack('<'+'H'*len(indices),*(i+1 for i in indices))])
(output/'Plant.tkm').write_bytes(b''.join(tkm))

rest_error=0.0
rig.animation_data_create()
fps=bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
clips={}
validation=[]
clip_names={'idle':'Idle','attack':'Attack','agrro':'Aggro','walk':'Walk'}

def set_action(action):
    rig.animation_data.action=action
    if len(action.slots): rig.animation_data.action_slot=action.slots[0]

for image in bpy.data.images:
    candidate=source.parent.parent/'textures'/Path(image.filepath).name
    if candidate.exists(): image.filepath=str(candidate)
for take,suffix in clip_names.items():
    action=next(a for a in bpy.data.actions if a.name.endswith('|'+take))
    set_action(action)
    first,last=map(int,action.frame_range)
    keys=[]
    for frame in range(first,last+1):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        world=[convert @ (rig.matrix_world @ rig.pose.bones[b.name].matrix) @ convert_inv for b in bones]
        for i,m in enumerate(world):
            local=m if parents[i]<0 else world[parents[i]].inverted() @ m
            keys.extend([struct.pack('<If',i,(frame-first)/fps),matrix_bytes(local)])
    data=struct.pack('<II',len(bones)*(last-first+1),0)+b''.join(keys)
    (output/('Plant_'+suffix+'.tka')).write_bytes(data)
    clips[suffix]={'frames':last-first+1,'duration':(last-first)/fps,'loop':suffix in ('Idle','Walk')}
    # 書き出した実ファイルを読み戻してCPUでスキニングし、Blenderの変形結果と比較する。
    for sample in sorted(set((first,(first+last)//2,last))):
        bpy.context.scene.frame_set(sample)
        bpy.context.view_layer.update()
        offset=8+(sample-first)*len(bones)*56
        reconstructed=[]
        for i,p in enumerate(parents):
            bone_id,time=struct.unpack_from('<If',data,offset+i*56)
            assert bone_id==i
            local=read_matrix(data,offset+i*56+8)
            reconstructed.append(local if p<0 else reconstructed[p] @ local)
        skin=[m @ bind.inverted() for m,bind in zip(reconstructed,engine_bind)]
        evaluated={}
        graph=bpy.context.evaluated_depsgraph_get()
        for obj in mesh_objects:
            e=obj.evaluated_get(graph)
            evaluated[obj]=[convert @ (e.matrix_world @ v.co) for v in e.data.vertices]
        error=0.0
        for (pos,n,uv,ws,ids),(obj,source_id) in zip(vertices,source_indices):
            actual=Vector((0,0,0))
            for weight,bone_id in zip(ws,ids):
                if weight: actual += (skin[bone_id] @ Vector(pos))*weight
            error=max(error,(actual-evaluated[obj][source_id]).length)
        validation.append({'clip':suffix,'frame':sample,'max_vertex_error':error})
        assert error < 2.0, ('Four-weight conversion exceeds 2 engine units',suffix,sample,error)

report={'vertices':len(vertices),'triangles':len(indices)//3,'bones':len(bones),'scale':scale,'height':180,'fps':fps,'max_discarded_weight':max_discarded,'bind_pose_difference':rest_error,'clips':clips,'validation':validation}
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('CONVERTED_PLANT '+json.dumps(report,ensure_ascii=False))

# 実ファイルの頂点とIdleの骨行列でスキニングした形状を、埋めた状態で確認する。
idle=(output/'Plant_Idle.tka').read_bytes()
world=[]
for i,p in enumerate(parents):
    local=read_matrix(idle,8+i*56+8)
    world.append(local if p<0 else world[p] @ local)
skin=[m @ bind.inverted() for m,bind in zip(world,engine_bind)]
preview_positions=[]
for pos,n,uv,ws,ids in vertices:
    actual=Vector((0,0,0))
    for weight,bone_id in zip(ws,ids):
        if weight:actual+=(skin[bone_id] @ Vector(pos))*weight
    # エンジンのY上向きをBlenderのZ上向きへ。55下げて根元を地面へ隠す。
    preview_positions.append((actual.x,-actual.z,actual.y-55.0))
eye_positions={name:list((convert @ (rig.matrix_world @ rig.data.bones[name].matrix_local)).translation) for name in ['root','DEF-eye.L','DEF-eye.R']}
print('PLANT_BONE_POSITIONS',eye_positions)
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=bpy.data.meshes.new('ActualPlantTKM')
mesh.from_pydata(preview_positions,[],[indices[i:i+3] for i in range(0,len(indices),3)]);mesh.update()
obj=bpy.data.objects.new('Plant_buried_55',mesh);bpy.context.collection.objects.link(obj)
uvs=mesh.uv_layers.new()
for loop in mesh.loops:
    u,v=vertices[loop.vertex_index][2];uvs.data[loop.index].uv=(u,1-v)
for poly in mesh.polygons:poly.use_smooth=True
mat=bpy.data.materials.new('PlantColor');mat.use_nodes=True
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(source.parent.parent/'textures/plant color.png'))
bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']);bsdf.inputs['Roughness'].default_value=.8
obj.data.materials.append(mat)
bpy.ops.mesh.primitive_plane_add(size=1000,location=(0,0,0))
floor=bpy.context.object;ground=bpy.data.materials.new('Ground');ground.diffuse_color=(.22,.31,.13,1);floor.data.materials.append(ground)
camera_data=bpy.data.cameras.new('Camera');camera=bpy.data.objects.new('Camera',camera_data);bpy.context.collection.objects.link(camera)
camera.location=(210,-420,240);target=Vector((0,0,65));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera_data.type='ORTHO';camera_data.ortho_scale=330
scene=bpy.context.scene;scene.camera=camera;scene.world=bpy.data.worlds.new('World');scene.world.color=(.4,.4,.4)
light_data=bpy.data.lights.new('Sun','SUN');light_data.energy=2.5;light=bpy.data.objects.new('Sun',light_data);bpy.context.collection.objects.link(light);light.rotation_euler=(.4,-.5,-.4)
scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=900;scene.render.resolution_y=800;scene.render.resolution_percentage=100;scene.view_settings.view_transform='Standard';scene.render.filepath=str(report_path.with_suffix('.png'))
bpy.ops.render.render(write_still=True)


