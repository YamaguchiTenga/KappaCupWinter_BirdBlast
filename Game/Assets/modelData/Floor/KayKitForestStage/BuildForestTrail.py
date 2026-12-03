"""AI制作のステージ組立スクリプト。KayKitの元FBXは変更しない。
Blender --python で実行。引数: KayKit素材フォルダ 出力フォルダ。
森の装飾はKay Lousberg / CC0。地面・道・橋・配置はこのスクリプトで生成。
ゲーム座標はYが高さ、+Zが進行方向。配置を変更したらStage.cppの敵配置も確認する。
"""
import bpy, sys, math, random, struct, json
from pathlib import Path
from mathutils import Vector, Matrix

args=sys.argv[sys.argv.index('--')+1:]
source,output=Path(args[0]),Path(args[1]); output.mkdir(parents=True,exist_ok=True)
random.seed(1202)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
render_objects=[]; collision_objects=[]; placements=[]; libraries={}
axis=Matrix(((-1,0,0),(0,0,1),(0,-1,0)))
def bp(x,y,z): return Vector((-x,-z,y))

colours=[(0.35,0.53,0.22,1),(0.76,0.64,0.44,1),(0.37,0.27,0.18,1),(0.55,0.35,0.17,1),
         (0.40,0.48,0.49,1),(0.32,0.57,0.65,1),(0.62,0.76,0.36,1),(0.88,0.75,0.42,1)]
# 小さな色見本テクスチャ。地面・道・木材などの単色部分に使う。
pixels=bytearray()
for y in range(16):
    for x in range(16):
        colour=colours[(y//4)*4+x//4] if y<8 else colours[0]
        pixels.extend(round(c*255) for c in colour)
header=bytearray(128); header[:4]=b'DDS '
struct.pack_into('<7I',header,4,124,0x100f,16,16,64,0,0)
struct.pack_into('<8I',header,76,32,0x41,0,32,0xff,0xff00,0xff0000,0xff000000)
struct.pack_into('<I',header,108,0x1000)
(output/'StagePalette.dds').write_bytes(header+pixels)
palette=bpy.data.images.new('StagePalette',width=16,height=16,alpha=True)
# Blender画像の座標は下原点なので、DDSの行を逆にする。
palette.pixels=[v/255 for row in range(15,-1,-1) for v in pixels[row*64:(row+1)*64]]
palette.filepath_raw=str(output/'StagePalette.png'); palette.file_format='PNG'; palette.save()
forest_image=bpy.data.images.load(str(source/'Textures/forest_texture.png'))
def material(name,image):
    mat=bpy.data.materials.new(name); mat.use_nodes=True
    bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value=0.85
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=image
    mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    return mat
forest_mat=material('KayKit forest',forest_image)
palette_mat=material('Stage palette',palette)
def palette_uv(index): return ((index%4+0.5)/4,1-(index//4+0.5)/4)

def mesh_object(name,points,faces,colour=0,collision=False):
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(points,[],faces); mesh.update()
    obj=bpy.data.objects.new(name,mesh); scene.collection.objects.link(obj)
    mesh.materials.append(palette_mat)
    uv=mesh.uv_layers.new()
    for polygon in mesh.polygons:
        index=colour if isinstance(colour,int) else colour[polygon.index]
        for loop in polygon.loop_indices: uv.data[loop].uv=palette_uv(index)
    if collision:
        collision_objects.append(obj); obj.hide_render=True; obj.hide_set(True)
    else: render_objects.append(obj)
    return obj

def box(name,x,y,z,w,h,d,colour=0,solid=False):
    # yは下面。上面の頂点順はBlenderの上向きにする。
    points=[bp(x+dx*w/2,y+dy*h,z+dz*d/2) for dx,dy,dz in
            [(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    colours_for_faces=[2,colour,2,2,2,2] if colour==0 else colour
    obj=mesh_object(name,points,faces,colours_for_faces)
    if solid: mesh_object('COL_'+name,points,faces,0,True)
    return obj

names=['Tree_1_A_Color1','Tree_2_C_Color1','Tree_3_A_Color1','Tree_4_A_Color1',
       'Bush_1_C_Color1','Bush_3_A_Color1','Grass_1_A_Color1','Rock_1_F_Color1','Rock_2_C_Color1','Rock_3_F_Color1']
for name in names:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(source/'Assets/fbx'/(name+'.fbx')),use_anim=False)
    imported=list(set(bpy.data.objects)-before)
    meshes=[o for o in imported if o.type=='MESH']
    points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    low=Vector(tuple(min(p[a] for p in points) for a in range(3)))
    high=Vector(tuple(max(p[a] for p in points) for a in range(3)))
    pivot=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    height=high.z-low.z
    data=[]
    for obj in meshes:
        mesh=obj.data; mesh.calc_loop_triangles(); uv=mesh.uv_layers.active.data
        vertices=[]; faces=[]; uvs=[]
        for triangle in mesh.loop_triangles:
            ids=[]
            for loop in triangle.loops:
                ids.append(len(vertices))
                vertices.append((obj.matrix_world@mesh.vertices[mesh.loops[loop].vertex_index].co-pivot)/height)
                uvs.append(tuple(uv[loop].uv))
            faces.append(ids)
        new=bpy.data.meshes.new(name+'_library'); new.from_pydata(vertices,[],faces); new.update()
        new.materials.append(forest_mat); layer=new.uv_layers.new()
        for poly in new.polygons:
            for loop in poly.loop_indices: layer.data[loop].uv=uvs[new.loops[loop].vertex_index]
        data.append(new)
    libraries[name]=(data,(high-low)/height)
    for obj in imported: bpy.data.objects.remove(obj,do_unlink=True)
print('IMPORTED_KAYKIT',len(libraries),flush=True)

def place(name,x,y,z,height,angle=0,solid=False):
    meshes,dimensions=libraries[name]
    for mesh in meshes:
        obj=bpy.data.objects.new(name,mesh); scene.collection.objects.link(obj)
        obj.location=bp(x,y,z); obj.scale=(height,)*3; obj.rotation_euler.z=angle
        render_objects.append(obj)
    placements.append({'asset':name,'position':[x,y,z],'height':height,'rotation':angle})
    if solid:
        if name.startswith('Tree'):
            # 幹だけに当たり判定を置き、葉はカメラを遮らないようにする。
            points=[bp(x+dx*23,y+dy*height*0.4,z+dz*23) for dx,dy,dz in
                    [(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
            faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
            mesh_object('COL_trunk',points,faces,0,True)
        else:
            # 岩の判定は、見た目の中に収まる少し小さめの箱にする。
            proxy=box('rock_proxy',x,y,z,dimensions.x*height*0.65,height*0.75,dimensions.y*height*0.65,4,True)
            proxy.hide_render=True; render_objects.remove(proxy)

# 落下復帰を増やさず試せるよう、道の下には連続した地面を用意する。
box('Forest ground',0,-150,10500,6500,150,24000,0,True)
for side in (-1,1):
    box('Raised forest bank',side*2150,0,10500,1400,430,24000,0,True)
box('Start boundary',0,0,-1400,3000,500,220,0,True)
box('Goal boundary',0,0,22300,3000,500,220,0,True)

# ゆるく蛇行する土の道。広場では丸い土の地面を重ねる。
points=[]
for i in range(121):
    z=-1100+i*193
    x=180*math.sin(z/1300)
    points.extend([bp(x-260,1,z),bp(x+260,1,z)])
faces=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(120)
       if points[i*2].y > -2900 or points[(i+1)*2].y < -4900]
mesh_object('Winding dirt trail',points,faces,1)

# 広場1の先だけを、右へ上り、左へ折り返して下る区間へ作り直す。
# 単なる線の模様ではなく、厚みのある通路に同じ当たり判定を持たせる。
high_route=[(0,0,3000),(1000,150,3300),(1000,300,3700),
            (1000,300,4050),(650,300,4050),(-650,180,4250),(-650,0,4650),(0,0,4850)]
route_points=[]
for i,(x,y,z) in enumerate(high_route):
    previous_point=high_route[max(0,i-1)]
    next_point=high_route[min(len(high_route)-1,i+1)]
    previous=Vector((previous_point[0],previous_point[2]))
    following=Vector((next_point[0],next_point[2]))
    current=Vector((x,z))
    incoming=(current-Vector(previous)).normalized() if i>0 else (Vector(following)-current).normalized()
    outgoing=(Vector(following)-current).normalized() if i+1<len(high_route) else incoming
    right_in=Vector((incoming.y,-incoming.x)); right_out=Vector((outgoing.y,-outgoing.x))
    right=(right_in+right_out).normalized()
    distance=210/max(0.45,right.dot(right_out))
    left=current-right*distance; right_point=current+right*distance
    route_points.extend([bp(left.x,y+0.5,left.y),bp(right_point.x,y+0.5,right_point.y),
                         bp(left.x,-20,left.y),bp(right_point.x,-20,right_point.y),bp(x,y+0.5,z)])
route_faces=[]; route_colours=[]
for i in range(len(high_route)-1):
    a=i*5; b=a+5
    route_faces.extend([(a,a+4,b+4,b),(a+4,a+1,b+1,b+4),(a+2,b+2,b+3,a+3),(a,b,a+2),(b,b+2,a+2),
                        (a+1,a+3,b+1),(b+1,a+3,b+3)])
    route_colours.extend([1,1,2,2,2,2,2])
route_faces.extend([(0,2,3,1),(len(route_points)-5,len(route_points)-4,len(route_points)-2,len(route_points)-3)])
route_colours.extend([2,2])
mesh_object('Turning uphill trail',route_points,route_faces,route_colours)
mesh_object('COL_Turning uphill trail',route_points,route_faces,0,True)
box('Lookout plateau',1000,0,4050,700,300,300,0,True)
# 地面の直進ルートは丘で遮る。東側の坂と西側の下り道にだけ通り口を残す。
for name,x,z,w,h in [('South ridge west',-330,3400,2240,420),('South ridge east',1330,3400,240,420),
                     ('North ridge west',-1155,4350,590,480),('North ridge east',505,4350,1890,480)]:
    box(name,x,0,z,w,h,180,0,True)
    place('Tree_4_A_Color1',x,h,z,420,0,False)
place('Tree_3_A_Color1',1210,300,4000,350,0.4,False)
place('Bush_3_A_Color1',1230,300,4100,90,0,False)
arena_centres=[2000,5500,9000,13000,17000]
gates=[2900,6500,10000,14000,18000]
for number,(centre,gate) in enumerate(zip(arena_centres,gates),1):
    points=[bp(0,2,centre)]+[bp(math.cos(i*math.tau/48)*1100,2,centre+math.sin(i*math.tau/48)*850) for i in range(48)]
    mesh_object('Battle clearing '+str(number),points,[(0,i+1,(i+1)%48+1) for i in range(48)],1)
    # 元からある戦闘ゲートの幅に合わせ、両側を地形で絞る。
    for side in (-1,1):
        box('Gate bank '+str(number),side*840,0,gate,1220,450,300,0,True)
        # 岩を壁へ埋め込む装飾は置かない。上の木だけで目印をつける。
        random.random()  # 後続区画の乱数列は元の配置にそろえる。
        place('Tree_4_A_Color1',side*700,450,gate,520,0,False)

# 戦闘中に遮蔽物として使える岩と、弓兵が立つ低い足場。
for z in [1880,5320,8770,12840,16840]:
    for side in (-1,1): place('Rock_1_F_Color1',side*530,0,z,170,side*0.6,True)
for centre in [5500,13000,17000]:
    for side in (-1,1): box('Archer ledge',side*850,0,centre+120,430,80,450,4,True)

# 移動区間の岩を左右交互に置き、直進だけにならないようにする。
for i,z in enumerate([3500,4000,4500,7100,7600,8100,15100,15600,16100,19000,19700]):
    angle=random.random()*6
    if z>4800:
        place('Rock_2_C_Color1',(-1 if i%2 else 1)*260,0,z,210,angle,True)

# 低い段差。ジャンプが必要な高さは45ずつに抑える。
for i in range(3): box('Low jump step',0,0,10400+i*180,440,45*(i+1),180,4,True)
# 下に地面を残した短い橋。両端の坂から歩いて上がれる。
box('Bridge deck',0,95,11500,620,25,1000,3,True)
for z0,z1,h0,h1 in [(10850,11000,135,120),(12000,12350,120,0)]:
    points=[bp(-310,h0,z0),bp(310,h0,z0),bp(310,h1,z1),bp(-310,h1,z1)]
    mesh_object('Bridge approach',points,[(0,1,2,3)],3)
    mesh_object('COL_Bridge approach',points,[(0,1,2,3)],0,True)
for side in (-1,1):
    for z in range(11100,12000,200): box('Bridge post',side*285,120,z,30,90,30,3,True)
    box('Bridge rail',side*285,185,11500,25,25,1000,3,True)

# 外周の大きな木と、道の縁の茂み。中央の戦闘スペースは空ける。
for z in range(-900,22100,350):
    for side in (-1,1):
        tree=random.choice(names[:4])
        place(tree,side*random.uniform(1750,2500),430,z+random.uniform(-110,110),random.uniform(500,850),random.random()*math.tau)
        if random.random()<0.65:
            place(random.choice(names[:4]),side*random.uniform(2700,3100),430,z,random.uniform(550,950),random.random()*math.tau)
        bush=random.choice(names[4:6]); bx=side*random.uniform(1050,1320); bh=random.uniform(95,170); ba=random.random()*6
        gx=side*random.uniform(650,1100); gz=z+random.uniform(-150,150); gh=random.uniform(45,90); ga=random.random()*6
        if not 3050<z<4800:
            place(bush,bx,0,z,bh,ba)
            place('Grass_1_A_Color1',gx,1,gz,gh,ga)
for z in [-700,500,3300,4700,6900,8200,10200,12400,14500,16200,18500,21000]:
    for side in (-1,1):
        height=random.uniform(450,600); angle=random.random()*6
        if not 3050<z<4800:
            place('Tree_3_A_Color1',side*1180,0,z,height,angle,True)
print('ASSEMBLED_STAGE',len(render_objects),len(collision_objects),flush=True)

def export_tkm(path,objects):
    # 16bitインデックスの上限を超えないよう、材質ごとに複数メッシュへ分ける。
    groups={}; total_triangles=0
    for obj in objects:
        mesh=obj.data; mesh.calc_loop_triangles(); uv=mesh.uv_layers.active.data
        normal_matrix=obj.matrix_world.to_3x3().inverted().transposed()
        cache={}
        for triangle in mesh.loop_triangles:
            mat=mesh.materials[triangle.material_index]
            texture='forest_texture.dds' if mat==forest_mat else 'StagePalette.dds'
            chunks=groups.setdefault(texture,[[[],[]]])
            if len(chunks[-1][0])+3>=60000: chunks.append([[],[]]); cache={}
            vertices,indices=chunks[-1]
            ids=[]
            normal=(axis@(normal_matrix@triangle.normal)).normalized()
            for loop in triangle.loops:
                source_id=mesh.loops[loop].vertex_index
                tex=uv[loop].uv
                key=(source_id,round(tex.x,6),round(tex.y,6),*(round(v,5) for v in normal))
                if key not in cache:
                    p=axis@(obj.matrix_world@mesh.vertices[source_id].co)
                    cache[key]=len(vertices)
                    vertices.append((*p,*normal,tex.x,1-tex.y))
                ids.append(cache[key])
            indices.extend((ids[0],ids[2],ids[1])); total_triangles+=1
    parts=[(texture,vertices,indices) for texture,chunks in groups.items() for vertices,indices in chunks if vertices]
    output_data=[struct.pack('<BBH',100,0,len(parts))]
    for texture,vertices,indices in parts:
        output_data.append(struct.pack('<IIB3x',1,len(vertices),2))
        encoded=texture.encode('ascii'); output_data.extend([struct.pack('<I',len(encoded)),encoded+b'\0',bytes(16)])
        for vertex in vertices:
            assert all(math.isfinite(v) for v in vertex)
            output_data.append(struct.pack('<12f4h',*vertex,0,0,0,0,-1,-1,-1,-1))
        output_data.extend([struct.pack('<I',len(indices)//3),struct.pack('<'+'H'*len(indices),*(i+1 for i in indices))])
    path.write_bytes(b''.join(output_data))
    return {'parts':len(parts),'vertices':sum(len(v) for _,v,_ in parts),'triangles':total_triangles,'bytes':path.stat().st_size}

bpy.context.view_layer.update()
report={'render':export_tkm(output/'ForestTrail.tkm',render_objects),
        'collision':export_tkm(output/'ForestTrailCollision.tkm',collision_objects),
        'arena_centres':arena_centres,'gate_z':gates,'goal':[0,50,21500],'turning_high_route':high_route,
        'bounds':[-1450,1450,-1400,22300],'placements':placements}
(output/'ForestTrailLayout.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('EXPORTED_STAGE '+json.dumps({k:v for k,v in report.items() if k!='placements'}),flush=True)

# 編集用のBlenderファイルと、全体配置のプレビューも残す。
for image in bpy.data.images:
    if image.source=='FILE': image.pack()
world=bpy.data.worlds.new('Forest daylight'); world.color=(0.35,0.45,0.55); scene.world=world
bpy.ops.object.light_add(type='SUN',location=(0,0,20000))
sun=bpy.context.object; sun.data.energy=2.4; sun.rotation_euler=(0.35,-0.45,-0.5)
bpy.ops.object.camera_add(location=(15000,12000,24000))
camera=bpy.context.object; camera.data.type='ORTHO'; camera.data.ortho_scale=28500; camera.data.clip_end=100000
camera.rotation_euler=(Vector((0,-10500,0))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera; scene.render.engine='CYCLES'; scene.cycles.samples=12
scene.render.resolution_x=1100; scene.render.resolution_y=1600; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'; scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(output/'ForestTrailOverview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(output/'ForestTrail.blend'))
bpy.ops.render.render(write_still=True)
