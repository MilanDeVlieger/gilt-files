import bpy, math, sys, os
from mathutils import Vector
mode,out,W,H,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True
S.render.resolution_x=W; S.render.resolution_y=H; S.render.filepath=out; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - High Contrast'
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.004,.006,.01,1)
def mat(n,c,r,m=1,bump=0):
    M=bpy.data.materials.new(n); M.use_nodes=True; N=M.node_tree; b=N.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=m; b.inputs['Roughness'].default_value=r
    if bump:
        t=N.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=9; t.inputs['Detail'].default_value=8
        R=N.nodes.new('ShaderNodeMapRange'); R.inputs[3].default_value=r*.7; R.inputs[4].default_value=r*1.7; N.links.new(t.outputs[0],R.inputs[0]); N.links.new(R.outputs[0],b.inputs['Roughness'])
        B=N.nodes.new('ShaderNodeBump'); B.inputs['Strength'].default_value=bump; B.inputs['Distance'].default_value=.02; N.links.new(t.outputs[0],B.inputs['Height']); N.links.new(B.outputs[0],b.inputs['Normal'])
    return M
gold=mat('gold',(1,.62,.2),.17,bump=.1); dark=mat('felt',(.012,.013,.016),.55,0,.25); band=mat('band',(.9,.5,.16),.25)
chrome=mat('chrome',(.75,.78,.82),.12,bump=.08); copper=mat('copper',(.95,.42,.26),.2,bump=.1); cloth=mat('cloth',(.02,.022,.028),.6,0,.2); wall=mat('wall',(.03,.035,.045),.5,0,.4)
def smooth(o,m):
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def lathe(prof,m,sx=1,sy=1,seg=96):
    v=[];f=[]
    for r,z in prof:
        for i in range(seg): a=2*math.pi*i/seg; v.append((r*math.cos(a)*sx,r*math.sin(a)*sy,z))
    for j in range(len(prof)-1):
        for i in range(seg): f.append((j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i))
    me=bpy.data.meshes.new('l'); me.from_pydata(v,[],f); o=bpy.data.objects.new('l',me); S.collection.objects.link(o); smooth(o,m); s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=2; return o
def person(x,y,metal,rz=0,hat=True,scale=1):
    root=bpy.data.objects.new('r',None); S.collection.objects.link(root); L=[]
    # head: metaball sculpt -> one smooth mannequin head with a brow, nose and jaw
    mb=bpy.data.metaballs.new('mb'); mb.resolution=mb.render_resolution=.035; mb.threshold=.1; mo=bpy.data.objects.new('mb%d'%len(bpy.data.objects),mb); S.collection.objects.link(mo)
    def e(px,py,pz,sx,sy,sz):
        q=mb.elements.new(); q.type='ELLIPSOID'; q.co=(px,py,pz); q.radius=1; q.size_x,q.size_y,q.size_z=sx,sy,sz; q.stiffness=3
    e(0,.08,2.12,.62,.72,.62); e(0,-.12,1.78,.5,.52,.58); e(0,-.3,1.48,.3,.3,.26); e(0,-.5,1.9,.085,.2,.3); e(0,-.42,2.12,.4,.18,.13); e(0,-.42,1.6,.2,.14,.08); e(0,-.4,1.42,.2,.16,.12)
    bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(mo.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(mo)
    hd=bpy.data.objects.new('head',me); S.collection.objects.link(hd); smooth(hd,metal); s=hd.modifiers.new('s','SMOOTH'); s.iterations=12; L.append(hd)
    hd.scale=(1.3,1.22,1.24); hd.location=(0,.02,-.36)
    L.append(lathe([(.3,1.6),(.27,1.3),(.29,1.05),(.42,.92)],metal))
    L.append(lathe([(.3,1.12),(.46,1.02),(.8,.86),(1.12,.6),(1.22,.2),(1.16,-1.6)],cloth,1,.62))
    for sg in(-1,1): # coat collar
        c=lathe([(.36,1.32),(.4,1.3),(.52,.98),(.5,.96)],cloth,1.05,1.1)
        L.append(c); break
    if hat:
        b=lathe([(.0,2.42),(.66,2.40),(.9,2.37),(.99,2.41),(.98,2.44),(.89,2.41),(.68,2.45),(.655,2.62),(.61,3.0),(.55,3.1),(.35,3.04),(0,2.98)],dark,1,1.12); t=lathe([(.672,2.46),(.685,2.47),(.665,2.64),(.65,2.65)],band,1,1.12); b.rotation_euler=t.rotation_euler=(.09,0,0); b.location=t.location=(0,.1,-.02); b.scale=t.scale=(1.06,1.06,.98); L+= [b,t]
    for o in L: o.parent=root
    root.location=(x,y,0); root.rotation_euler=(0,0,rz); root.scale=(scale,)*3
def area(loc,to,size,e,c,sy=None):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.color=c; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('a',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('c'); C=bpy.data.objects.new('c',cam); S.collection.objects.link(C); S.camera=C
def look(p,t,f): C.location=p; C.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.lens=f
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,7,0),rotation=(math.pi/2,0,0)); smooth(bpy.context.object,wall)
if mode=='avatar':
    person(0,0,gold,-.5)
    area((-3.0,-3.0,1.5),(0,0,1.8),1.1,330,(1,.83,.62),3.4); area((3,1.4,2.8),(0,0,1.9),.5,240,(.45,.68,1),3); area((.6,-4,.4),(0,0,1.6),2.4,45,(1,.72,.48)); area((1.5,5,3.2),(0,7,2.2),2,170,(.25,.42,.6))
    look((0,-8.4,1.6),(0,0,1.98),112)
else:
    person(3.75,0,gold,-.42); person(6.1,1.9,chrome,-.3,False); person(-3.75,0,copper,.42,False); person(-6.1,1.9,gold,.3)
    for x in(-4.7,4.7): area((x*.3,-4,1.6),(x,0,1.8),1.2,520,(1,.83,.62),3.4); area((x*1.9,2,3),(x,0,1.9),.6,420,(.45,.68,1),3)
    area((0,4.6,2),(0,7,1.6),5,300,(.2,.34,.5))
    look((0,-13,1.75),(0,0,2.02),36)
bpy.ops.render.render(write_still=True)
