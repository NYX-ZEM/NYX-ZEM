"""Generate original glyph-based profile animations. Python 3 + Pillow + CairoSVG."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import xml.etree.ElementTree as ET
import cairosvg, io, math, random, copy

BASE=Path(__file__).resolve().parent.parent
OUT=BASE/'assets'; OUT.mkdir(exist_ok=True)
W=1200; H=458; N=72; DT=110
BG='#110e19'; BORDER='#342a45'
FONT_PATH='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
FONT=ImageFont.truetype(FONT_PATH,10)
SMALL=ImageFont.truetype(FONT_PATH,9)
random.seed(45)
ns='http://www.w3.org/2000/svg'; ET.register_namespace('',ns)
root=ET.parse(BASE/'source/nyx-original.svg').getroot()

def render(r):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=ET.tostring(r),output_width=W,output_height=H))).convert('RGBA')

def blank():
    return Image.new('RGBA',(W,H),(0,0,0,0))

def glyph(d,x,y,c,col,font=FONT):
    d.text((x,y),c,fill=col,font=font,anchor='mm')

# Separate actual original ASCII glyphs into layers, preserving their coordinates.
static=copy.deepcopy(root); eye=ET.Element('{'+ns+'}svg',root.attrib); stars=[]
for i in range(4,11):
    src=list(root)[i]; target=list(static)[i]; eg=ET.SubElement(eye,src.tag,src.attrib)
    for e,st in zip(list(src),list(target)):
        x=float(e.get('x')); y=float(e.get('y'))
        # The celestial eye is a lens centered on (720, 230).
        in_eye= 448<=x<=992 and 145<=y<=315 and abs(y-230) <= 86*(max(0,1-(abs(x-720)/286)**1.65))**0.53+7
        if in_eye:
            eg.append(copy.deepcopy(e)); target.remove(st)
        elif y<320 and random.random()<.67:
            stars.append((x*W/1440,y*H/550,e.text,src.get('fill'),random.random()*math.tau,random.choice([1,2,3])))
            target.remove(st)
base=render(static); eye_img=render(eye); box=eye_img.getbbox(); eye_crop=eye_img.crop(box)
particles=[(random.uniform(70,W-70),random.uniform(98,260),random.uniform(0,math.tau),random.choice(['.','·','+',':']),random.uniform(5,18)) for _ in range(43)]

def blink(t):
    # Two quick, eased blinks within an otherwise calm loop.
    amt=1.
    for center,half in [(0.35,.045),(0.73,.049)]:
        q=abs(t-center)/half
        if q<1: amt=min(amt, .065+.935*(.5-.5*math.cos(math.pi*q)))
    return amt

def banner_frame(k):
    t=k/N; angle=t*math.tau; im=base.copy(); layer=blank(); d=ImageDraw.Draw(layer)
    for x,y,c,col,phase,freq in stars:
        a=int(75+180*(.5+.5*math.sin(angle*freq+phase)))
        rgb=tuple(bytes.fromhex(col[1:])); glyph(d,x,y-3,c,(*rgb,a))
    for x,y,p,c,amp in particles:
        dx=amp*math.sin(angle+p); dy=amp*.45*math.cos(2*angle+p)
        a=int(35+95*(.5+.5*math.sin(angle+p)))
        glyph(d,x+dx,y+dy,c,(181,155,220,a))
    im.alpha_composite(layer)
    f=blink(t); h=max(3,round(eye_crop.height*f)); resized=eye_crop.resize((eye_crop.width,h),Image.Resampling.BICUBIC)
    im.alpha_composite(resized,(box[0],round((box[1]+box[3]-h)/2)))
    return im.convert('RGB')

# Lower landscape: stable glyph lattice. A coherent wave reforms a mountain
# valley as characters drift into particles and settle back, with a river.
LW=1200; LH=300; step=8
rng=random.Random(732)
points={(x,y):(rng.random(),rng.random(),rng.random()) for y in range(32,LH-29,step) for x in range(36,LW-35,step)}
sky=[(rng.randrange(40,LW-40),rng.randrange(24,125),rng.random()*math.tau,rng.choice(['.','+','·'])) for _ in range(85)]
COLORS=['#30263e','#49375e','#655080','#8b70ae','#b49bd8','#e0d0f5']

def ridge(x,theta,layer):
    z=x/LW
    if layer==0:
        return 117+21*math.sin(13*z+0.2*math.sin(theta))+15*math.sin(25*z+1.2+0.17*math.cos(theta))+9*math.cos(47*z)+8*math.sin(3*z+theta)
    return 158+21*math.sin(11*z+1.7+0.28*math.sin(theta))+10*math.cos(32*z+0.4)+7*math.sin(60*z)+6*math.cos(5*z+theta)

def terrain_frame(k):
    t=k/N; th=t*math.tau
    im=Image.new('RGB',(LW,LH),BG); d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,LW-2,LH-2),radius=11,outline=BORDER,width=2)
    for x,y,p,c in sky:
        a=.5+.5*math.sin(th*2+p); glyph(d,x,y,c,COLORS[1+int(a*3)])
    # Small crescent echo of the cosmic eye, built from characters.
    for y in range(32,105,step):
        for x in range(900,980,step):
            r=math.hypot(x-935,y-65); r2=math.hypot(x-948,y-59)
            if r<31 and r2>27: glyph(d,x,y,'+' if r>25 else '*',COLORS[4 if r>25 else 5])
    for (x,y),(a,b,c) in points.items():
        far=ridge(x,th,0); near=ridge(x,th,1); water=219
        # The river narrows toward the valley and widens in the foreground.
        q=max(0,(y-145)/130); center=600+67*math.sin(q*5.4+0.45)+19*math.sin(th)*q
        inriver= y>145 and abs(x-center)<(8+78*q*q)
        char=None; color=None
        if y>=far and y<near+11 and y<water and (a<.44 or y-far<8):
            char='^/\\.:+'[int(b*6)]; color=COLORS[3 if y-far<9 else 2 if c>.7 else 1]
        if y>=near and y<water+4 and (a<.58 or y-near<8):
            char='/\\|^.:+'[int(b*7)]; color=COLORS[4 if y-near<8 else 3 if b>.7 else 2 if b>.22 else 1]
        if y>=water and a<.24:
            char='-~.='[int(b*4)]; color=COLORS[1 if c<.7 else 2]
        if inriver:
            char=None
            if a<.55:
                char='~=.-'[int(b*4)]; color=COLORS[3+int(c*2)] if abs(x-center)<(5+25*q) else COLORS[2]
        if char:
            wave=.5+.5*math.cos(th- x/LW*math.tau*1.5)
            # A travelling wave briefly disassembles a subset of terrain glyphs.
            dissolve=max(0,(wave-.76)/.24)* (1 if c<.4 else 0)
            yy=y-9*dissolve; xx=x+5*dissolve*math.sin(th+b*math.tau)
            if dissolve>.4: char='.' if b<.65 else '+'
            glyph(d,xx,yy,char,color)
    d.line((35,275,LW-35,275),fill=BORDER,width=1)
    d.text((35,286),'NOCTURNE / 02',font=SMALL,fill='#76628f',anchor='lm')
    d.text((LW-35,286),'THE VALLEY',font=SMALL,fill='#76628f',anchor='rm')
    return im

def save(frames, filename):
    # Shared palette avoids visible color flicker and keeps the file compact.
    palette=Image.new('RGB',(16,16)); colors=[BG,BORDER,'#f1ebfa','#b3a1cc','#76628f',*COLORS,'#3d304d','#5a4573','#785e9a','#9c7ec8','#bca4e5','#d8c6f4','#f3ecff']
    # Use adaptive palette from sample frames rather than quantizing independently.
    sample=Image.new('RGB',(frames[0].width,frames[0].height*3))
    for i,f in enumerate([frames[0],frames[N//3],frames[2*N//3]]): sample.paste(f,(0,i*f.height))
    pal=sample.quantize(colors=192)
    indexed=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    indexed[0].save(OUT/filename,save_all=True,append_images=indexed[1:],duration=DT,loop=0,optimize=True,disposal=1)
    frames[0].save(OUT/filename.replace('.gif','.png'))

if __name__=='__main__':
    save([banner_frame(k) for k in range(N)],'nyx-banner.gif')
    save([terrain_frame(k) for k in range(N)],'nyx-landscape.gif')
