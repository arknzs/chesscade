"""Monochrome character animation and katana effects for the primal queen."""
import math
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageTk


def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)


class QueenScene:
    def __init__(self,white):
        self.poses=[]
        with Image.open(Path(__file__).with_name("queen_atlas.png")) as sheet:
            # 16 full-body key drawings with three in-betweens per interval.
            # The last row contains eyelid-only variations of the neutral stance.
            cell=sheet.width//8
            for i in range(68):
                x,y=(i%8)*cell,(i//8)*cell
                tile=sheet.crop((x,y,x+cell,y+cell)).convert("RGBA")
                if white:
                    # Silver regalia for the white side, ink regalia for the black.
                    luma=ImageOps.grayscale(tile).point(lambda v:round(255*(v/255)**.68))
                    tile=Image.merge("RGBA",(luma,luma,luma,tile.getchannel("A")))
                self.poses.append(tile)
        self.scaled={}
        self.geometry=None
        self.visible=[]

    def sprite(self,canvas,center,size,frame,*,mirror=False,opacity=1.):
        if opacity<=0:return
        size=max(4,round(size))
        key=(size,mirror,frame)
        if key not in self.scaled:
            art=self.poses[frame].resize((size,size),Image.Resampling.NEAREST)
            self.scaled[key]=ImageOps.mirror(art) if mirror else art
        art=self.scaled[key]
        if opacity<1:
            art=art.copy()
            art.putalpha(art.getchannel("A").point(lambda v:round(v*opacity)))
        self.blit(canvas,center,art)

    def blit(self,canvas,center,image):
        bitmap=ImageTk.PhotoImage(image,master=canvas)
        self.visible.append(bitmap)
        canvas.create_image(*center,image=bitmap)

    def wave(self,canvas,edge,lane,age,pt,s):
        """Draw in sword coordinates, then turn the whole brushstroke toward the arena."""
        width,height=max(8,round(200*s)),max(6,round(40*s))
        ink=Image.new("RGBA",(width,height))
        brush=ImageDraw.Draw(ink)
        progress=ease(age/.5)
        fade=1-ease((age-.42)/.31)
        def ribbon(center,thickness,alpha,ripple):
            high,low=[],[]
            for i in range(51):
                u=i/50
                arc=math.sin(math.pi*u)
                v=center+arc*(.18*math.sin(progress*4.1+u*2.6)+ripple)
                radius=thickness*(.20+.80*arc)
                high.append((u*width,(v-radius)*height))
                low.append((u*width,(v+radius)*height))
            brush.polygon(high+low[::-1],fill=(255,255,255,round(alpha*fade)))
        ribbon(.50,.34,135,-.09)
        glow=ink.filter(ImageFilter.GaussianBlur(max(1,3*s)))
        ink=Image.new("RGBA",ink.size)
        brush=ImageDraw.Draw(ink)
        for i in range(5):
            ribbon(.12+i*.18,.014,135-14*i,.03*math.sin(age*9+i))
        ribbon(.52,.065,250,-.10)
        # Tapered shards detach from the back of the wave and fade into ink.
        for i in range(15):
            u=((i*.173+age*(.16+.03*(i%4)))%1)
            v=.5+.35*math.sin(i*1.91+age*6)
            x,y=u*width,v*height
            tail=(.012+.007*(i%5))*width*(.5+progress)
            brush.polygon([(x-tail,y+1),(x+tail*.2,y-1),(x,y+1.3)],fill=(255,255,255,int(175*fade)))
        # The cutting front flashes, bends and sheds narrower silver trails.
        for lag,alpha in ((.20,50),(.10,110),(0,248)):
            front=min(1.2,max(-.1,(age-lag)/.22))
            spine=[((front-.17*math.sin(i*math.pi/28))*width,i*height/28) for i in range(29)]
            brush.line(spine,fill=(255,255,255,int(alpha*fade)),width=max(1,round(2*s)))
        glow.alpha_composite(ink)
        turn={0:Image.Transpose.ROTATE_270,1:Image.Transpose.FLIP_LEFT_RIGHT,2:Image.Transpose.ROTATE_90}
        if edge in turn:glow=glow.transpose(turn[edge])
        self.blit(canvas,pt(lane+20,100) if edge%2==0 else pt(100,lane+20),glow)

    def draw(self,canvas,m,pt,s):
        self.visible.clear()
        w,h=canvas.winfo_width(),canvas.winfo_height()
        if self.geometry!=(w,h):
            self.scaled.clear()
            self.geometry=(w,h)
        home=pt(100,-31)
        size=58*s
        now=m.time
        slash=m.primal.slash
        age=now-slash[2] if slash else 0
        if not slash or age<-.45 or age>.55:
            opacity=1. if not slash else (1-ease((age+.6)/.15) if age<0 else ease((age-.55)/.23))
            # Breathing translates the same drawing by at most one screen pixel.
            breath=min(1.,s*.65)*math.sin(now*2.15)
            self.sprite(canvas,(home[0],home[1]+breath),size,0,opacity=opacity)
        if not slash:return
        edge,lane,_=slash
        lx,ty=pt(0,0)
        rx,by=pt(200,200)
        gutter=(ty,w-rx,h-by,lx)[edge]
        side_size=min(size,gutter-7*s)
        if side_size<4:return
        inward=5*s*ease((age+.06)/.10)*(1-ease((age-.11)/.25))
        gap=side_size/2+6*s-inward
        if edge==0:x,y=pt(lane+20,0);y-=gap
        elif edge==1:x,y=pt(200,lane+20);x+=gap
        elif edge==2:x,y=pt(lane+20,200);y+=gap
        else:x,y=pt(0,lane+20);x-=gap
        # Lunge parallel to the rim. Even the overshoot keeps the model off the board.
        travel=s*(-9*ease((age+.6)/.20)+23*ease((age+.035)/.13)-12*ease((age-.16)/.35))
        if edge%2:y+=travel
        else:x+=travel if lane<=80 else -travel
        x=max(side_size/2,min(w-side_size/2,x))
        y=max(side_size/2,min(h-side_size/2,y))
        opacity=ease((age+.6)/.16)*(1-ease((age-.5)/.23))
        if age<0:
            frame=16+round(12*ease((age+.59)/.36)+4*ease((age+.105)/.105))
            # Paired marks on the outside lip indicate the breadth of the swing.
            for cross in (lane,lane+40):
                start,end=[((cross,-7),(cross,-1)),((207,cross),(201,cross)),
                           ((cross,207),(cross,201)),((-7,cross),(-1,cross))][edge]
                canvas.create_line(*pt(*start),*pt(*end),fill="#ebeaf0",width=max(1,2*s))
        elif age<.16:
            frame=32+round(16*ease(age/.16))
        else:
            frame=48+round(15*ease((age-.16)/.46))
        mirror=edge==1 or (edge%2==0 and lane>80)
        if age>=0:
            self.wave(canvas,edge,lane,age,pt,s)
        self.sprite(canvas,(x,y),side_size,frame,mirror=mirror,opacity=opacity)


def play_laugh(view,queen,done,hint=False):
    frames=[]
    for mouth in (0,1,2,1):
        face=queen.poses[67].crop((52,14,95,65))
        ImageDraw.Draw(face).ellipse((26,34,29,34+mouth),fill="#312934")
        frames.append(ImageTk.PhotoImage(face.resize((172,204),Image.Resampling.NEAREST),master=view))
    glyphs={"H":("101","101","111","101","101"),
            "A":("010","101","111","101","101"),
            "-":("000","000","111","000","000")}
    glyphs.update({c:bits.split("/") for c,bits in {
        "я":"011/101/011/101/101","с":"000/011/100/100/011",
        "л":"000/011/101/101/101","ы":"000/10001/11001/10101/11001",
        "ш":"00000/10101/10101/10101/11111","а":"000/010/001/111/011",
        "в":"000/110/101/110/111","и":"000/101/101/111/101",
        "г":"000/111/100/100/100","р":"000/110/101/110/100",
        "е":"000/010/101/110/011","т":"000/111/010/010/010",
        "ь":"000/100/110/101/110","к":"000/101/110/110/101"," ":"00/00/00/00/00"
    }.items()})
    speech=[]
    for word in (("HA","HA-HA","я слышала в игре есть шашки") if hint else ("HA","HA-HA")):
        sprite=Image.new("RGBA",(sum(len(glyphs[c][-1])+1 for c in word)-1,5))
        offset=0
        for char in word:
            for row,line in enumerate(glyphs[char]):
                for x,bit in enumerate(line):
                    if bit=="1":sprite.putpixel((offset+x,row),(255,247,236,255))
            offset+=len(glyphs[char][-1])+1
        speech.append(ImageTk.PhotoImage(sprite.resize((sprite.width*3,15),Image.Resampling.NEAREST),master=view))
    started=time.monotonic()
    def laugh():
        now=time.monotonic()
        elapsed=now-started
        beat=elapsed/.32
        cx,cy=view.winfo_width()/2,view.winfo_height()/2
        bob=-6*math.sin(math.pi*beat)**2
        view.delete("all")
        view.create_image(cx,cy+bob,image=frames[int(beat*4)%4])
        for burst in range(5):
            age=elapsed-(burst+.25)*.32
            if 0<=age<.65:
                # Mouth at (28,35) in the 43x51 portrait, shown at 4x.
                x=cx+26+min(125,cx*.55)*age/.65
                y=cy+38-3-80*age-50*age*age
                view.create_image(x,y,image=speech[burst%2],anchor="w")
        if hint and elapsed>=1.7:
            offset=min(1.,(elapsed-1.7)/.5)
            x=max(0,min(cx+26+18*offset,view.winfo_width()-speech[2].width()-8))
            view.create_image(x,cy+35-34*offset,image=speech[2],anchor="w")
        if elapsed<(4.7 if hint else 1.8):view.after(16,laugh)
        else:done()
    laugh()
