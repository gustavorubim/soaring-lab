"""2048 × 4096 PBR atlas. Pattern generation and dial graduations are in physical units."""
from math import cos, sin, radians
from pathlib import Path
from functools import lru_cache
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = 2048
HEIGHT = 4096
OUT = Path(__file__).resolve().parents[1] / "JS3" / "objects"
GOLD, ACCENT, ICE, SILVER = "#ffbd45", "#ff5429", "#f7fafc", "#aec6d6"
TILES = {}
base = Image.new("RGB", (SIZE, HEIGHT), "#16191f")
nml = Image.new("RGBA", (SIZE, HEIGHT), (128, 128, 0, 64))
lit = Image.new("RGB", (SIZE, HEIGHT), "black")
rng = np.random.default_rng(317)


@lru_cache
def font(size, face="arialbd"):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    return ImageFont.truetype(str(fonts / (face + ".ttf")), size)


def stamp(name, x, y, img, gloss=64, metallic=0, grain=None, glow=None):
    w, h = img.size
    nm = np.zeros((h, w, 4), np.uint8)
    nm[..., :] = (128, 128, 0, 0)
    nm[...,2] = np.clip(metallic,0,255)
    nm[...,3] = np.clip(gloss,0,255)
    if grain is not None:
        dy, dx = np.gradient(grain)
        nm[..., 0] = np.clip(128 - dx, 1, 255)
        nm[..., 1] = np.clip(128 + dy, 1, 255)
    nml.paste(Image.fromarray(nm), (x, y))
    base.paste(img, (x, y))
    if glow is not None:
        lit.paste(glow, (x, y))
    TILES[name] = x, y, w, h


def fleck(scale,size=512):
    """A single octave of isotropic surface variation."""
    n=max(2,round(size/scale))
    a=rng.normal(0,1,(n,n)).astype("float32")
    return np.asarray(Image.fromarray(a).resize((size,size),Image.Resampling.BICUBIC))


def leather_grain():
    """Pebbled, creased calfskin using warped cell edges and subsurface grain."""
    y,x = np.mgrid[:512,:512]
    x=(x+1.5*fleck(9)+.48*fleck(2))/9
    y=(y+1.4*fleck(8)+.43*fleck(2))/6
    near=np.full(x.shape,100.)
    second=near.copy()
    u,v=rng.uniform(.08,.92,(2,125,125))
    for dx in range(-1,2):
        for dy in range(-1,2):
            i,j=np.floor(x).astype(int)+dx,np.floor(y).astype(int)+dy
            r=np.hypot(x-i-u[i,j],y-j-v[i,j])
            second=np.minimum(second,np.maximum(r,near))
            near=np.minimum(near,r)
    crease=np.exp(-((second-near)/.143)**2)
    fold=np.exp(-(fleck(50)*6)**2)*np.maximum(0,fleck(33))
    return -crease-1.18*fold-near*.23+.13*fleck(2)+.11*fleck(1)


def finishes():
    """Non-uniform gloss, fine normal relief and localized wear on high-touch parts."""
    y,x=np.mgrid[:512,:512]
    grain=leather_grain()
    high=fleck(1)
    worn=.65*fleck(55)+.35*fleck(8)
    for name,color,gloss,mat,metal in [
        ("leather",[35,49,62],92,grain*11,0),
        ("cloth",[70,82,95],76,grain*6+2*np.sin(x*2.1)*np.cos(y*1.9),0),
        ("sill",[114,137,161],139,high*.99+.66*fleck(6),0),
        ("pad",[45,49,56],71,high*1.21+grain*3.8,0),
        ("belt",[40,48,58],57,2*high+6*np.sin(y*1.87)*np.cos(x*1.28)+2*np.sin(x*.44),0),
        ("rubber",[31,34,39],69,high*2.33+3.3*fleck(4),0),
        ("metal",[177,186,193],198,high*1.6+rng.normal(0,4.9,(512,1)),228),
        ("cowl",[28,32,36],51,high*3.22+fleck(3),0),
        ("grip_blue",[19,98,157],108,grain*12+high*1.83,0),
        ("grip_dark",[39,46,53],98,grain*13+high*1.74,0)
    ]:
        # Warm abrasion and a smoother highlight in the hand contact areas.
        polish=4*worn
        if name.startswith("grip") or name=="leather":
            polish+=12*np.exp(-((y-256)/109)**2)
        tone=mat+worn*2.87+polish*.20
        img=Image.fromarray(np.uint8(np.clip(tone[:,:,None]+color,0,255)))
        tx,ty=TILES[name][:2]
        stamp(name,tx,ty,img,gloss+polish+mat*1.63,metal,mat*1.68)


def dial(kind, slot, title, unit, marks, labels, angle, major, arcs=()):
    # Angles are clockwise from north, matching the OBJ needles.
    row, col = divmod(slot,4)
    y, x = np.mgrid[-256:256, -256:256]
    radius = np.hypot(y, x)
    light = 0.4 + 0.55 * np.exp(-(radius / 220)**6) - y / 940
    bg = (light[:, :, None]*[23, 33, 44] + rng.normal(0, 1.0, (512, 512, 1)))
    img = Image.fromarray(np.uint8(bg.clip(0, 255)))
    d = ImageDraw.Draw(img)

    def place(deg, r):
        return (256+sin(radians(deg))*r, 256-cos(radians(deg))*r)

    for start, end, fill in arcs:
        d.arc((24, 24, 488, 488), angle(start)-90, angle(end)-90, fill, 12)
    for val in marks:
        thick = val in major
        d.line((place(angle(val), 216), place(angle(val), 186 if thick else 202)),
               ICE if thick else SILVER, width=6 if thick else 3)
    for val, label in labels.items():
        if kind == "hdg":
            patch = Image.new("L",(512,512))
            ImageDraw.Draw(patch).text((256,104),label,255,font(39, "arialnb"),"mm")
            img.paste(ICE, (0,0,512,512), patch.rotate(-angle(val),Image.Resampling.BICUBIC))
        else:
            d.text(place(angle(val), 152), label, ICE, font(40 if len(label) <= 2 else 36, "arialnb"), "mm")
    if title:
        d.text((256, 185), title, SILVER, font(25), "mm")
        d.text((256, 332), unit, ICE, font(31), "mm")
    if kind == "te":
        d.text((336, 195), "+", "#72ffb1", font(44), "mm")
        d.text((336, 317), "–", ACCENT, font(44), "mm")
    elif kind == "alt":
        d.text((256, 376), "× 100", SILVER, font(21), "mm")
    elif kind == "qnh":
        d.text((256, 382), "+1000", SILVER, font(24), "mm")
    elif kind == "hdg":
        d.ellipse((140,140,372,372), outline="#5e7687", width=3)
        for deg in range(0, 360, 45):
            d.polygon((place(deg-12,30),place(deg,114 if deg%90==0 else 70),
                       place(deg+12,30)), ICE if deg==0 else "#869bad")
    stamp(kind, col*512, row*512, img, 36, glow=img.point(lambda a: max(0, (a - 58)*.50)))


def make_materials():
    # Large dials in row one and two smaller indicators in row two.
    def labels(start, finish, interval):
        return {v:str(v) for v in range(start,finish+1,interval)}
    dial("ias", 0, "IAS", "km/h", range(0, 301, 5), labels(0, 300, 30),
         lambda v: -150 + v, range(0,301,30), [(70,150,"#72c8a6"),(150,240,"#e9bf65")])
    dial("alt", 2, "ALT", "m", range(100), {i*10:str(i) for i in range(10)},
         lambda v: v*3.6, range(0,100,5))
    for i,txt in enumerate(["ACK","ESC"]):
        b=Image.new("RGB",(128,128),"#192739")
        ImageDraw.Draw(b).text((64,64),txt,ICE,font(38,"arialnb"),"mm")
        stamp(txt.lower(),537+155*i,32,b,103)

    dial("qnh", 7, "QNH", "hPa", range(-50, 51, 2), labels(-50,50,10),
         lambda v: 2.8*v, range(-50,51,10))

    for i,name in enumerate(("leather","cloth","sill","pad","belt","rubber","metal","cowl")):
        TILES[name]=(i%4*512,1024+i//4*512,512,512)
    TILES["grip_blue"]=(0,512,512,512)
    TILES["grip_dark"]=(512,512,512,512)
    finishes()

    for i,(name,color,g,m) in enumerate([
        ("black","#12161b",84,0),("bezel","#2b343b",136,65),("alloy","#a1a8af",178,212),
        ("white",ICE,80,0),("orange",ACCENT,110,0),("blue","#007ddb",82,0),
        ("red","#df2b20",182,0),("green","#14ad7d",91,0),("gold",GOLD,134,0),
        ("thread","#91a4b8",48,0),("bright","#dce4e7",215,185),("ink","#090e15",37,0),
        ("navy","#10253c",96,0),("steel","#566471",163,187),
        ("seam","#ad6745",47,0),("nickel","#d6d3c6",186,205),
    ]):
        img=Image.new("RGB",(64,64),color)
        patina=rng.normal(0,1.9,(64,64))
        stamp(name,1024+64*(i%8),512+64*(i//8),img,g+patina*1.77,m,patina,
              glow=img.point(lambda a: a*.35) if name in ("white","orange","gold") else None)

    for i,(name,title) in enumerate([("brk","AIRBRAKE"),("trim","TRIM"),("fl","1   2   3   4   5   L"),
                                   ("gear","GEAR       UP     /     DN"),("seat","J S 3"),("hook","RELEASE")]):
        img=Image.new("RGB",(512,64),"#151d27")
        d=ImageDraw.Draw(img)
        d.text((256,32),title,ICE,font(39),"mm")
        stamp(name,1024,640+i*64,img,63)
    img=Image.new("RGB",(942,414),"#1e252e")
    d=ImageDraw.Draw(img)
    for x,title in [(284,"FLAP"),(688,"GEAR")]:
        d.text((x,99),title,SILVER,font(60),"mm")
    d.line((506,65,506,340),"#586272",4)
    for x,title in zip((109,179,249,319,389,459,616,769),("1","2","3","4","5","L","UP","DN")):
        d.text((x,201),title,ICE,font(57),"mm")
    d.rounded_rectangle((81,266,478,334),radius=30,fill="#090f14")
    d.rounded_rectangle((569,266,816,334),radius=30,fill="#090f14")
    # Split a piece off the brushed alloy tile for a small flap/gear indicator.
    TILES["metal"]=1024,1536,512,260
    img=img.resize((471,207),Image.Resampling.LANCZOS)
    stamp("readout",1044,1820,img,68,glow=img.point(lambda v: max(0,v-60)*.36))
    TILES["cowl"]=1536,1536,512,365
    keycaps = Image.new("RGB",(470,80),"#1c252c")
    d = ImageDraw.Draw(keycaps)
    for i,title in enumerate(["−","+","MENU","ESC","ENT"]):
        x=47+94*i
        d.rounded_rectangle((x-42,5,x+42,75),radius=9,fill="#3e4851",outline="#52606a",width=2)
        d.text((x,40),title,ICE,font(26 if i>=2 else 50, "arialnb"),"mm")
    stamp("keys",1557,1921,keycaps,82,glow=keycaps.point(lambda v:max(0,v-80)*.22))
    reference_face()
    OUT.mkdir(parents=True,exist_ok=True)
    for image,suffix in ((base,""),(nml,"_NML"),(lit,"_LIT")):
        image.save(OUT / f"cockpit{suffix}.png")


def reference_face():
    """Silk-screened legends and recessed mounting shadows, positioned in mm."""
    def coords(x,y):
        return round(1024+4.55*x),round(564-4.55*y)
    y,x=np.mgrid[:1024,:2048].astype("float32")
    shade = .70+.25*np.exp(-((y-640)/670)**2)+.07*np.sin(x*.0016)
    mounts=[(-106,22,34), (106,24,34),(-106,-56,34),(-179,-56,34),(179,-56,33)]
    for cx,cy,r in mounts:
        u,v=coords(cx,cy)
        shade*=1-.56*np.exp(-((np.hypot(x-u,y-v-6)-4.55*r)/24)**2)
        for s in (-1,1):
            for t in (-1,1):
                sx,sy=coords(cx+28*s,cy+28*t)
                block=shade[sy-30:sy+30,sx-30:sx+30]
                gy,gx=np.mgrid[:block.shape[0],:block.shape[1]]
                block*=1-.44*np.exp(-((gx-30)**2+(gy-34)**2)/243)
    shade*=1-.76*np.exp(-np.maximum(np.abs(x-1024)-308,0)/26)
    distance=564-y-4.55*(119-6*((x-1024)/1006)**2-167*np.abs((x-1024)/1006)**3.4)
    shade*=1-.55*np.exp(np.minimum(0,distance)/130)
    grain=rng.normal(0,1.9,x.shape)
    a=Image.fromarray(np.uint8((shade[:,:,None]*[127,139,151]+grain[:,:,None]).clip(0,255)))
    d=ImageDraw.Draw(a)
    def tag(cx,cy,w,h):
        d.rounded_rectangle([coords(cx-w/2,cy+h/2),coords(cx+w/2,cy-h/2)],8,"#17202c",outline="#47546a",width=2)
    def text(x,y,t,sz=14):
        d.text(coords(x,y),t,ICE,font(sz,"arialbd"),"mm")
    for cx,cy,title,sub in [
        (-97,72,"INSTR BUSBAR","1           2"),(94,73,"VARIO   ELEC","AUDIO    SELECT"),
        (-166,-4,"MASTER","12V    ELECT")]:
        tag(cx,cy,39,25)
        text(cx,cy+8,title,14)
        text(cx,cy+3.8,sub,13)
        text(cx+16,cy-5,"R",10)
        text(cx+16,cy-9,"C",10)
    tag(-153,8,19,13)
    text(-153,12,"AVION",12)
    d.polygon([coords(-191,17),coords(-171,48),coords(-142,48),coords(-142,17)],"#ddd9cc")
    for i,line in enumerate(("IAS    /    kt","90 km/h   49 kt","110 km/h   59 kt","130 km/h   70 kt","150 km/h   81 kt")):
        d.text(coords(-145,44-i*5.5),line,"#162332",font(18,"arialnb"),"rm")
    tag(-82,-92,26,9)
    text(-82,-92,"N318SL",19)
    tag(82,-92,26,9)
    text(82,-92,"HEADSET",14)
    # Retain the placement of the pilot's reference card but omit unverified limits.
    tag(168,3,37,34)
    text(168,15,"J S 3",21)
    text(168,8,"PREFLIGHT",15)
    for i,line in enumerate(("BALLAST  /  TRIM","CANOPY LOCK","GEAR  /  FLAPS","CONTROLS FREE")):
        text(168,2-i*4.1,line,12)
    stamp("face",0,2048,a,94,grain=grain)

    a=Image.new("RGB",(512,1000),"#98a5b6")
    d=ImageDraw.Draw(a)
    # Millimetres, with the top edge at Y=-95.
    for i,(num,label) in enumerate(zip([3,3,5,1,10,3,1,15],
        ("FLARM","NAV","VHF","SPARE","BUG","XPDR","GPS","ELECT"))):
        x=256+(i%4-1.5)*103
        y=685+i//4*166
        d.ellipse((x-46,y-43,x+46,y+49),"#5d6877")
        d.rounded_rectangle((x-44,y+47,x+44,y+94),18,"#293547")
        d.text((x,y+69),label,ICE,font(20,"arialnb"),"mm")
        b=Image.new("RGB",(64,64),"#323d49")
        ImageDraw.Draw(b).text((32,32),str(num),ICE,font(34,"arialnb"),"mm")
        stamp("fuse"+str(i),1024+80*i,3090,b,84)
    stamp("stem",0,3072,a,82)
    for i,labels in enumerate([("COM","MON","MEM","VOL","MHz","↔"),("XPDR","VFR","FN","MODE","CODE","ENT")]):
        a=Image.new("RGB",(448,320),"#1b2430")
        d=ImageDraw.Draw(a)
        d.text((224,29),labels[0],SILVER,font(28),"mm")
        d.rounded_rectangle((91,48,357,191),12,"#090d10",outline="#3f4a55",width=3)
        for x,y,st in [(48,113,labels[1]),(400,113,labels[2]),(224,256,labels[5])]:
            d.rounded_rectangle((x-32,y-30,x+32,y+30),26,"#dfe6e9",outline="#939fa6",width=2)
            d.text((x,y),st,"#101c29",font(23,"arialnb"),"mm")
        for x,st in [(93,210),(355,210)]:
            d.text((x,st),labels[3 if x<200 else 4],ICE,font(17),"mm")
        stamp("radio"+str(i),544,3090+i*352,a,86)
    for i in range(3):
        a=Image.new("RGB",(448,320),"#090e16")
        v,u=np.mgrid[:320,:448]
        c=(.55+.31*np.sin((v+u)*.011)+.09*np.cos((v+u)*.036))[:,:,None]
        if i<2:
            a=Image.fromarray(np.uint8((.92+c*.1)*[167,193,212]))
            if i==1:
                ImageDraw.Draw(a).text((224,260),"X P D R       /       C O D E","#243249",font(36,"arialnb"),"mm")
        else:
            a=Image.fromarray(np.uint8(c*[23,40,59]))
        stamp("lcd"+str(i),1040+488*(i%2),3180+370*(i//2),a,155,
              glow=a.point(lambda v:v*.44) if i<2 else None)
    for i in range(10):
        b=Image.new("RGB",(68,100),"#a4bed1")
        ImageDraw.Draw(b).text((34,48),str(i),"#172845",font(90,"arialbd"),"mm")
        stamp("digit"+str(i),1036+98*i,3930,b,155,glow=b.point(lambda v:v*.44))
