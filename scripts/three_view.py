from pathlib import Path
import numpy as np
from numba import njit
from PIL import Image, ImageDraw, ImageFont

@njit
def raster(img,depth,v,idx,tex,alpha):
    h,w,_=img.shape
    for inds in idx:
        a,b,c=v[inds]
        u=b-a
        q=c-a
        denom=u[0]*q[1]-u[1]*q[0]
        if denom<=1e-5: continue
        for y in range(max(int(min(a[1],b[1],c[1])),0),min(int(max(a[1],b[1],c[1]))+1,h)):
            for x in range(max(int(min(a[0],b[0],c[0])),0),min(int(max(a[0],b[0],c[0]))+1,w)):
                f=((x-a[0])*q[1]-(y-a[1])*q[0])/denom
                g=((y-a[1])*u[0]-(x-a[0])*u[1])/denom
                if min(f,g,1-f-g)<0:continue
                p=a+u*f+q*g
                if p[2]<=depth[y,x]:continue
                depth[y,x]=p[2]
                sx=int(p[6]*tex.shape[1])%tex.shape[1]
                sy=int((1-p[7])*tex.shape[0])%tex.shape[0]
                lum=.68+.29*(p[3]*-.24-p[4]*.77+p[5]*.58)
                shine=105*max(0,-p[3]*.12-p[4]*.47+p[5]*.875)**100
                fresnel=.05+.95*(1-min(abs(p[5]),1))**4
                for j in range(3):
                    img[y,x,j]=min(255,img[y,x,j]*(1-alpha)+(tex[sy,sx,j]*lum)*alpha+shine+fresnel*20)

meshes=[]
for name in ('exterior','cockpit','res','exterior_glass'):
    p=Path('aircraft/JS3/objects')/name
    v=[]; idx=[]
    for l in p.with_suffix('.obj').read_text().splitlines():
        if l.startswith('VT'): v.append(l.split()[1:])
        if l.startswith('IDX'): idx+=l.split()[1:]
    verts=np.array(v,float)
    tris=np.array(idx,int).reshape(-1,3)
    pa,pb,pc=np.moveaxis(verts[tris],1,0)
    dot=np.sum(np.cross((pb-pa)[:,:3],(pc-pa)[:,:3])*(pa+pb+pc)[:,3:6],axis=1)
    print(name,len(dot),sum(dot>0),sum(dot==0),np.max(dot))
    meshes.append((name,verts,tris,np.asarray(Image.open(p.with_suffix('.png')).convert('RGB')), .20 if 'glass' in name else 1))


def project(size, origin, camera, scale, up=(0,1,0), factor=2, powered=False):
    w,h=np.array(size)*factor
    d=np.array(camera)/np.linalg.norm(camera)
    u=np.cross(up,d)
    u/=np.linalg.norm(u)
    matrix=np.array([u,np.cross(u,d),d]).T
    img=np.zeros((h,w,3),'uint8')
    depth=np.full((h,w),-1e9)
    for name,data,idx,texture,opacity in meshes:
        if name=='res' and not powered:
            continue
        vertices=data.copy()
        vertices[:,:3]=(vertices[:,:3]-origin)@matrix*scale*factor+[w/2,h/2,0]
        vertices[:,3:6]=vertices[:,3:6]@matrix
        raster(img,depth,vertices,idx,texture,opacity)
    out=Image.fromarray(img)
    out.putalpha(Image.fromarray(((depth>-1e8)*255).astype('uint8')))
    return out.resize(size,Image.Resampling.LANCZOS)


for model,y,camera,scale in [('JS3',.55,(-.82,.38,-.75),113),
                             ('JS3_RES',.89,(-.9,.27,-.63),131)]:
    icon=project((1600,900),(0,y,2.66),camera,scale,powered=model=='JS3_RES')
    left,top,right,bottom=icon.getbbox()
    assert left>0 and top>0 and right<icon.width and bottom<icon.height, 'Cropped icon'
    for sz, suffix in [((800,450),''),((174,107),'_thumb')]:
        icon.resize(sz,Image.Resampling.LANCZOS).save(f'aircraft/JS3/{model}_icon11{suffix}.png')

sheet=Image.new('RGB',(1800,1540),'#193047')
draw=ImageDraw.Draw(sheet)
ink='#e8f1ff'
accent='#ff895c'
def text(pos,s,size=24,color=ink,anchor='la'):
    draw.text(pos,s,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size),anchor=anchor)

def dim(x1,x2,y,label):
    for x in (x1,x2): draw.line([x,y-9,x,y+9],fill=accent,width=2)
    draw.line([x1,y,x2,y],fill=accent,width=2)
    text(((x1+x2)/2,y-8),label,23,accent,'mb')

for x in range(100,1750,90): draw.line([x,125,x,1430],fill='#20394f')
for y in range(125,1430,90): draw.line([88,y,1712,y],fill='#20394f')
text((80,45),'JS3 RAPTURE   /   18 M',44)
text((1712,56),'SOARING LAB     /     PROTOTYPE 01',24,accent,'ra')
text((87,155),'PLAN')
dim(90,1710,232,'18.00 m')
dim(90,707,1025,'6.86 m')
text((86,935),'PORT')
text((87,1221),'FRONT')
for pos,pic in [((60,245),project((1680,650),(0,.15,3.43),(0,1,0),90,(0,0,-1))),
                ((60,1030),project((680,200),(0,.61,3.43),(-1,0,0),90)),
                ((60,1235),project((1680,195),(0,.61,3.43),(0,0,-1),90))]:
    sheet.paste(pic,pos,pic)
text((85,1465),'ORTHOGRAPHIC   /   90 px per metre     •     Wing area 9.95 m²     •     Retracted main wheel     •     Simulator model',23)
Path('docs').mkdir(exist_ok=True)
sheet.save('docs/JS3-three-view.png')
