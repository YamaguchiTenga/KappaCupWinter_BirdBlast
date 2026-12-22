"""Blender用の変換ツール（AI実装）。Quaternius制作のArrow.fbxをTKMへ変換。

blender -b --python convert_downloaded_arrow.py -- <Arrow.fbx> <出力フォルダ>
矢の全長100、矢先が原点、矢先の向きはゲームの+Z。形状と色は元モデルを使用。
"""
from pathlib import Path
import bpy,sys,struct,json,math
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
source,out=Path(args[0]).resolve(),Path(args[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(source))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
positions=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
tail=min(p.z for p in positions);tip=max(p.z for p in positions)
scale=100/(tip-tail)
colors=[];vertices=[];triangles=[];preview_colors=[]
for obj in objects:
    mesh=obj.data;mesh.calc_loop_triangles()
    mat_indices=[]
    for mat in mesh.materials:
        # FBXのマテリアルの色を、そのままパレット画像へ移す。
        rgba=tuple(mat.diffuse_color)
        if rgba not in colors:colors.append(rgba)
        mat_indices.append(colors.index(rgba))
    for tri in mesh.loop_triangles:
        points=[obj.matrix_world@mesh.vertices[i].co for i in tri.vertices]
        # 元の矢はZ方向に伸びている。+Z端が金属の矢先なので、その端を原点へ移す。
        points=[Vector((p.x*scale,p.y*scale,(p.z-tip)*scale)) for p in points]
        n=(points[1]-points[0]).cross(points[2]-points[0])
        if n.length<1e-7:continue
        n.normalize();color=mat_indices[tri.material_index]
        base=len(vertices)
        for p in points:vertices.append((*p,*n,color,.5))
        triangles.append((base,base+1,base+2));preview_colors.append(color)

tex=b'GoblinArrowPalette.dds'
data=bytearray(struct.pack('<BBHIIB3x',100,1,1,1,len(vertices),2))
data+=struct.pack('<I',len(tex))+tex+b'\0'+bytes(16)
for v in vertices:
    data+=struct.pack('<12f4h',*v[:6],(v[6]+.5)/len(colors),v[7],0,0,0,0,-1,-1,-1,-1)
indices=[i+1 for tri in triangles for i in tri]
data+=struct.pack('<I',len(triangles))+struct.pack('<'+'H'*len(indices),*indices)
(out/'GoblinArrow.tkm').write_bytes(data)
def srgb(v):
    return round(255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055))
palette=bytes(v for c in colors for v in (*[max(0,min(255,srgb(v))) for v in c[:3]],255))
header=bytearray(128);header[:4]=b'DDS '
struct.pack_into('<7I',header,4,124,0x100f,1,len(colors),len(palette),0,1)
struct.pack_into('<8I',header,76,32,0x41,0,32,255,65280,16711680,4278190080)
struct.pack_into('<I',header,108,0x1000)
(out/'GoblinArrowPalette.dds').write_bytes(header+palette)
report=dict(model_creator='Quaternius',model_ai_created=False,conversion_ai_implemented=True,
    source_url='https://poly.pizza/m/Rt48KEPDGt',license='CC0',forward_axis='+Z',
    origin='arrow tip',length=100,triangles=len(triangles),vertices=len(vertices),
    bounds=[[min(v[k] for v in vertices) for k in range(3)],[max(v[k] for v in vertices) for k in range(3)]])
(out/'AssetInfo.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

# 確認用の画像はゲーム用TKMへ書き出した位置・面・色から作る。
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
preview=bpy.data.meshes.new('ConvertedArrow')
preview.from_pydata([(v[2],v[0],v[1]) for v in vertices],[],triangles);preview.update()
for i,c in enumerate(colors):
    mat=bpy.data.materials.new('SourceColor'+str(i));mat.diffuse_color=c;preview.materials.append(mat)
for f,c in zip(preview.polygons,preview_colors):f.material_index=c
for i in range(2):
    ob=bpy.data.objects.new('Arrow'+str(i),preview);bpy.context.collection.objects.link(ob)
    ob.location=(50,0,22-i*44);ob.rotation_euler.x=i*math.pi*.5
scene=bpy.context.scene
bpy.ops.object.camera_add(location=(10,-200,80))
camera=bpy.context.object;camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=125;scene.camera=camera
scene.render.engine='BLENDER_WORKBENCH'
sh=scene.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL'
sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD'
if scene.world is None:scene.world=bpy.data.worlds.new('PreviewWorld')
scene.world.color=(.18,.2,.22)
scene.render.resolution_x=1100;scene.render.resolution_y=650;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(out/'GoblinArrow_Preview.png')
bpy.ops.render.render(write_still=True)
print(json.dumps(report))
