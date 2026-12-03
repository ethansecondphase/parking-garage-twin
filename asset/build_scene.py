"""Capstone garage scene + AGV asset (1 unit = 1 m).  blender -b -P build_scene.py -- <out_dir>
All dimensions are design assumptions for this project, not a vendor specification."""
import bpy, sys, os, math
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--')+1]
NX, SW, SL, AISLE, BAY, FH, ST, FLOORS = 6, 2.6, 5.2, 6.0, 6.5, 2.6, 0.30, 3
LX, WY = NX*SW+BAY, 2*SL+AISLE
X0, Y0 = -LX/2, -WY/2
SHX0, SHX1, SHY0, SHY1 = LX/2-6.0, LX/2-0.5, -1.6, 1.6      # lift shaft opening

def mat(n, c, r=.6, m=0, e=0):
    M = bpy.data.materials.new(n); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m
    if e: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = e
    M.diffuse_color = (*c, 1); return M
def mats():
    return dict(slab=mat('Concrete_Slab',(.20,.21,.22),.9), col=mat('Concrete_Column',(.45,.46,.47),.9), wall=mat('Wall_Panel',(.62,.63,.64),.9),
      white=mat('Paint_White',(.9,.9,.9)), yel=mat('Paint_Yellow',(.95,.62,.02)), steel=mat('Galvanized_Steel',(.5,.52,.55),.35,.8),
      dark=mat('AGV_Chassis',(.035,.035,.04)), org=mat('AGV_Orange',(.9,.18,.01),.45), tire=mat('Tire_Rubber',(.02,.02,.02),.9),
      glass=mat('Car_Glass',(.03,.045,.06),.08), kiosk=mat('Kiosk_Blue',(.02,.12,.45),.4), scr=mat('Kiosk_Screen',(.4,.75,1),.3,0,1.5),
      led=mat('Status_LED',(.05,.9,.15),.3,0,3), red=mat('Barrier_Red',(.75,.03,.03)), lens=mat('Sensor_Lens',(.01,.01,.015),.1))
def coll(n):
    c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); return c
def add(name, verts, faces, M, c, parent=None, bevel=0):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); o = bpy.data.objects.new(name, me); c.objects.link(o)
    me.materials.append(M); o.parent = parent
    if bevel:
        b = o.modifiers.new('Bevel','BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    return o
def box(name, lo, hi, M, c, parent=None, bevel=0):
    """Vertices are written in metres about the box centre, so object scale is (1,1,1) by construction."""
    ce = [(a+b)/2 for a,b in zip(lo,hi)]; h = [(b-a)/2 for a,b in zip(lo,hi)]
    v = [(x*h[0],y*h[1],z*h[2]) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
    o = add(name, v, [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)], M, c, parent, bevel); o.location = ce; return o
def cyl(name, r, w, loc, axis, M, c, parent=None, n=28):
    v = []
    for s in (-w/2, w/2):
        for i in range(n):
            a = 2*math.pi*i/n; p, q = r*math.cos(a), r*math.sin(a)
            v.append({'y':(p,s,q),'z':(p,q,s),'x':(s,p,q)}[axis])
    f = [tuple(range(n)), tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    o = add(name, v, f, M, c, parent); o.location = loc; return o
def empty(name, loc, c, rz=0):
    e = bpy.data.objects.new(name, None); e.empty_display_size = .4; c.objects.link(e); e.location = loc; e.rotation_euler = (0,0,rz); return e
def prism(name, prof, hw_bot, hw_top, zb, zt, M, c, parent, bevel):
    """Side profile (x,z) extruded across y, narrowing from hw_bot to hw_top with height."""
    n = len(prof); v = []
    for s in (-1, 1):
        for x, z in prof:
            t = min(1,max(0,(z-zb)/(zt-zb))); v.append((x, s*(hw_bot+(hw_top-hw_bot)*t), z))
    f = [tuple(range(n-1,-1,-1)), tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return add(name, v, f, M, c, parent, bevel)
def car(name, loc, rz, paint, c, m):
    r = empty(name, loc, c, rz)      # children are placed in local space, so rotating the root rotates the whole car
    prism(name+'_Body', [(-2.2,.25),(2.2,.25),(2.25,.55),(2.1,.72),(1.0,.88),(-1.75,.92),(-2.2,.85),(-2.25,.5)], .90,.84,.25,.92, paint, c, r, .06)
    prism(name+'_Cabin', [(1.05,.87),(.35,1.38),(-.95,1.42),(-1.8,.90)], .80,.60,.87,1.42, m['glass'], c, r, .04)
    prism(name+'_Roof', [(.40,1.375),(.25,1.41),(-.85,1.45),(-1.05,1.40)], .61,.58,1.37,1.45, paint, c, r, .02)
    for t,(x,y) in dict(FL=(1.4,.80),FR=(1.4,-.80),RL=(-1.4,.80),RR=(-1.4,-.80)).items():
        cyl(f'{name}_Tire_{t}', .32, .20, (x,y,.32), 'y', m['tire'], c, r); cyl(f'{name}_Rim_{t}', .19, .21, (x,y,.32), 'y', m['steel'], c, r, 18)
    return r
def agv(name, loc, rz, c, m, prefix=None):
    """Low-profile unit: 1.30 m wide so it passes between tyres (inner gap 1.40 m); 0.11 m tall, under 0.25 m ground clearance."""
    p = prefix or name; r = empty(p+'_Root', loc, c, rz); P = []
    B = lambda n,lo,hi,M,b=0: P.append(box(f'{p}_{n}',lo,hi,M,c,r,b)); C = lambda n,*a: P.append(cyl(f'{p}_{n}',*a,c,r))
    B('Chassis',(-1.95,-.65,.03),(1.95,.65,.085),m['dark'],.015); B('Deck',(-1.90,-.62,.085),(1.90,.62,.11),m['org'],.008)
    B('BatteryCover',(-.6,-.35,.11),(.6,.35,.115),m['dark'])
    for e,s in (('Front',1),('Rear',-1)):
        B('Bumper'+e,(min(s*1.95,s*2.0),-.60,.035),(max(s*1.95,s*2.0),.60,.085),m['yel']); C('Lidar'+e,.05,.02,(s*1.80,0,.12),'z',m['lens'])
    for t,(x,y) in dict(FL=(1.4,1),FR=(1.4,-1),RL=(-1.4,1),RR=(-1.4,-1)).items():
        for k,s in (('A',-1),('B',1)):           # two arms per tyre, fore and aft of the contact patch
            xc = x+s*.30; ys = sorted((y*.65,y*.93)); B(f'ClampArm{t}{k}',(xc-.05,ys[0],.035),(xc+.05,ys[1],.095),m['steel'])
        C('DriveWheel'+t,.028,.06,(x-.75*(1 if x>0 else -1),y*.5,.028),'y',m['tire']); C('LoadCell'+t,.04,.015,(x,y*.55,.1175),'z',m['steel'])
    C('StatusBeacon',.03,.02,(0,.5,.12),'z',m['led']); return r, P
def light(n, t, loc, e, size=None, rot=(0,0,0)):
    d = bpy.data.lights.new(n,t); d.energy = e
    if size: d.shape = 'RECTANGLE'; d.size, d.size_y = size
    o = bpy.data.objects.new(n,d); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def camera(n, loc, tgt, lens):
    d = bpy.data.cameras.new(n); d.lens = lens; o = bpy.data.objects.new(n,d); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def setup(bg):
    s = bpy.context.scene; s.unit_settings.system = 'METRIC'
    for e in ('BLENDER_EEVEE','BLENDER_EEVEE_NEXT'):
        try: s.render.engine = e; break
        except TypeError: pass
    s.eevee.taa_render_samples = 96
    try: s.eevee.use_raytracing = True
    except Exception: pass
    s.render.resolution_x, s.render.resolution_y = 2400, 1350; s.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('World'); s.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*bg,1); b.inputs[1].default_value = .75
def render(cam, fn):
    s = bpy.context.scene; s.camera = cam; s.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ garage
bpy.ops.wm.read_factory_settings(use_empty=True); setup((.80,.82,.84)); m = mats()
paints = [mat(n,c,.3,.3) for n,c in (('Car_Silver',(.5,.51,.53)),('Car_White',(.75,.75,.74)),('Car_Graphite',(.07,.075,.085)),('Car_Blue',(.03,.10,.26)),('Car_Red',(.35,.02,.02)))]
levels = []
for L in range(1, FLOORS+1):
    c = coll(f'Level_{L:02d}'); levels.append(c); z = (L-1)*FH; p = f'Level_{L:02d}'
    if L == 1: box(p+'_Slab',(X0,Y0,z-ST),(-X0,-Y0,z),m['slab'],c)
    else:      # slab in four pieces around the lift shaft opening
        box(p+'_Slab_West',(X0,Y0,z-ST),(SHX0,-Y0,z),m['slab'],c); box(p+'_Slab_East',(SHX1,Y0,z-ST),(-X0,-Y0,z),m['slab'],c)
        box(p+'_Slab_South',(SHX0,Y0,z-ST),(SHX1,SHY0,z),m['slab'],c); box(p+'_Slab_North',(SHX0,SHY1,z-ST),(SHX1,-Y0,z),m['slab'],c)
    for i in range(0, NX+1, 2):
        for k,y in (('S',Y0+.2),('N',-Y0-.2)): box(f'{p}_Column_{k}{i:02d}',(X0+i*SW-.15,y-.15,z),(X0+i*SW+.15,y+.15,z+FH-ST),m['col'],c)
    box(p+'_Wall_North',(X0,-Y0,z),(-X0,-Y0+.15,z+1.1),m['wall'],c); box(p+'_Wall_West',(X0-.15,Y0,z),(X0,-Y0+.15,z+1.1),m['wall'],c)
    for i in range(NX+1):
        x = X0+i*SW
        box(f'{p}_SlotLine_S{i:02d}',(x-.05,Y0+.1,z),(x+.05,Y0+SL,z+.006),m['white'],c); box(f'{p}_SlotLine_N{i:02d}',(x-.05,-Y0-SL,z),(x+.05,-Y0-.1,z+.006),m['white'],c)
    box(p+'_GuideLine',(X0+.6,-.06,z),(SHX0,.06,z+.006),m['yel'],c)
    k = 0
    for i in range(NX):
        for s in (0,1):
            if (i*5+s*3+L*4) % 11 < 7:
                k += 1; y = (Y0+SL/2) if s == 0 else (-Y0-SL/2)
                car(f'{p}_Car_{k:02d}',(X0+(i+.5)*SW,y,z),math.pi/2 if s else -math.pi/2,paints[(i*3+s*2+L)%5],c,m)
c = coll('CarLift_01'); xs, ys = (SHX0+.12,SHX1-.12),(SHY0+.12,SHY1-.12)
for a,x in enumerate(xs):
    for b,y in enumerate(ys): box(f'CarLift_01_Rail_{a}{b}',(x-.1,y-.1,0),(x+.1,y+.1,FLOORS*FH),m['steel'],c)
for b,y in enumerate(ys): box(f'CarLift_01_HeadBeam_{b}',(xs[0]-.1,y-.1,FLOORS*FH),(xs[1]+.1,y+.1,FLOORS*FH+.2),m['steel'],c)
xc = (SHX0+SHX1)/2; pz = 1.15
box('CarLift_01_Platform',(SHX0+.25,SHY0+.25,pz-.15),(SHX1-.25,SHY1-.25,pz),m['yel'],c)
agv('AGV_02',(xc,0,pz),0,c,m); car('CarLift_01_Payload',(xc,0,pz+.10),0,paints[4],c,m)
c = coll('EntryBay_01'); ex, ey = -X0-3.4, Y0+2.2
box('EntryBay_01_FloorMark',(ex-2.8,ey-1.4,0),(ex+2.8,ey+1.4,.004),m['yel'],c); box('EntryBay_01_FloorInner',(ex-2.65,ey-1.25,.004),(ex+2.65,ey+1.25,.008),m['slab'],c)
car('EntryBay_01_Car',(ex,ey,0),0,paints[1],c,m); agv('AGV_01',(ex,ey,0),0,c,m)
kx, ky = -X0-.7, Y0+4.6
box('Kiosk_01_Cabinet',(kx-.25,ky-.22,0),(kx+.25,ky+.22,1.5),m['kiosk'],c,None,.02); box('Kiosk_01_Screen',(kx-.18,ky-.235,1.0),(kx+.18,ky-.22,1.35),m['scr'],c)
cyl('EntryGate_01_Post',.09,1.1,(ex-3.2,Y0+.3,.55),'z',m['steel'],c); box('EntryGate_01_Boom',(ex-3.2,Y0+.27,1.0),(ex-.2,Y0+.33,1.07),m['red'],c)
box('ControlCabinet_01',(ex-.5,-Y0-.5,0),(ex+.5,-Y0-.1,1.9),m['wall'],c)
c = coll('AGV_03'); agv('AGV_03',(X0+7.8,0,0),0,c,m)
light('Sun_Key','SUN',(0,0,20),2.6,None,(math.radians(42),0,math.radians(32))); light('Area_Fill','AREA',(0,-14,14),1800,(18,8),(math.radians(45),0,0))
for L in range(FLOORS): light(f'Level_{L+1:02d}_AreaLight','AREA',(0,0,L*FH+FH-ST-.04),420,(18,12))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'ParkingGarage_01.blend'))
bpy.context.view_layer.update()
def bb(o):
    q = [o.matrix_world@Vector(k) for k in o.bound_box]; return [min(v[i] for v in q) for i in range(3)],[max(v[i] for v in q) for i in range(3)]
def hit(a,b): return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.005 for i in range(3))
O = bpy.data.objects; bodies = [o for o in O if o.name.endswith('_Body')]; tires = [o for o in O if '_Tire_' in o.name]
solid = [o for o in O if any(k in o.name for k in ('_Slab','_Column','_Wall_','_Rail_','Kiosk','Gate_01','Cabinet'))]
agvp = [o for o in O if o.name.startswith('AGV_') and o.type=='MESH']
print('AUDIT cars',len(bodies),'car-car',sum(hit(bb(a),bb(b)) for i,a in enumerate(bodies) for b in bodies[i+1:]),'car-structure',sum(hit(bb(a),bb(b)) for a in bodies for b in solid),
  'AGV-tire/body',[(a.name,b.name) for a in agvp for b in tires+bodies if hit(bb(a),bb(b))][:4],'unit scale',all(abs(s-1)<1e-6 for o in O for s in o.scale),'dotted names',[o.name for o in O if '.' in o.name],
  'objects',len(O),'materials',len(bpy.data.materials),'footprint',round(LX,1),'x',round(WY,1))
bpy.ops.wm.usd_export(filepath=os.path.join(OUT,'ParkingGarage_01.usda'),export_materials=True,root_prim_path='/ParkingGarage_01',export_lights=False,export_cameras=False)
render(camera('Cam_True',(27,-31,19),(1.2,-.4,2.6),42),'render_garage.png')
for i,cn in enumerate(levels):           # exploded view is a render-only offset, the saved file keeps true positions
    for o in cn.objects:
        if o.parent is None: o.location.z += i*3.4
for o in O:
    if o.name.startswith('Level_') and o.type=='LIGHT': o.location.z += (int(o.name[6:8])-1)*3.4
for n in ('CarLift_01',):
    for o in bpy.data.collections[n].objects: o.hide_render = True
render(camera('Cam_Exploded',(33,-40,29),(.9,0,4.6),40),'render_exploded.png')

# ------------------------------------------------------------------ AGV asset
bpy.ops.wm.read_factory_settings(use_empty=True); setup((.80,.82,.84)); m = mats(); c = coll('AGV_01')
root, P = agv('AGV_01',(0,0,0),0,c,m)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'ParkingAGV_01.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in [root]+P: o.select_set(True)
bpy.ops.wm.usd_export(filepath=os.path.join(OUT,'ParkingAGV_01.usda'),selected_objects_only=True,export_materials=True,root_prim_path='/ParkingAGV_01')
bpy.context.view_layer.update(); q = [bb(o) for o in P]
print('AUDIT AGV parts',len(P),'size',[round(max(b[1][i] for b in q)-min(b[0][i] for b in q),3) for i in range(3)])
k = coll('Context'); box('Floor',(-9,-9,-.1),(9,9,0),m['slab'],k); light('Key','AREA',(3,-4,6),700,(5,5),(math.radians(35),math.radians(20),0)); light('Sun','SUN',(0,0,9),1.6,None,(math.radians(45),0,math.radians(30)))
render(camera('Cam_AGV',(4.2,-4.0,2.5),(0,0,.05),48),'render_agv.png')
g = mat('Car_Ghost',(.75,.75,.74),.3); car('Car_01',(0,0,0),0,g,k,m); render(camera('Cam_Under',(3.6,-4.6,.75),(0,0,.45),42),'render_agv_under_car.png')
