import math
import random
import time
from pathlib import Path

from PIL import Image, ImageTk
from arena import Arena, INK, PAPER, GOLD, MINT, frame_delay
from player_marker import draw_king
from survival import DuelView


class DraughtsArena(DuelView):
    """A stationary king alternates sweeping blades with axis-aligned counters."""
    def __init__(self,parent,done,sprint):
        super().__init__(parent,"practice")
        self.done,self.sprint=done,sprint
        self.x,self.y=100.,140.
        self.age=0.
        self.hp=200
        self.hearts=3
        self.protected_until=0.
        self.next_qte=10.
        self.timing=None
        self.next_throw=1.
        self.discs=[]
        self.sprite=Image.open(Path(__file__).with_name("draughts-king.png")).convert("RGBA")
        self.sword=Image.open(Path(__file__).with_name("draughts-sword.png")).convert("RGBA")
        self.dagger=Image.open(Path(__file__).with_name("draughts-dagger.png")).convert("RGBA")
        self.dagger_at=2.
        self.dagger_direction=None
        self.swing_at=random.uniform(.8,2.)
        self.swing_edge=random.randrange(4)
        self.sword_size=0
        self.photo=None
        self.previous=time.monotonic()
        self.after(16,self.tick)

    def finish_timing(self,success):
        if self.timing is None:
            return
        self.timing.destroy()
        self.timing=None
        if success:
            self.hp=max(0,self.hp-38)
        if not self.hp:
            self.done(True)
            return
        self.focus_set()
        self.previous=time.monotonic()
        self.after(16,self.tick)

    def tick(self):
        now=time.monotonic()
        dt=min(.05,now-self.previous)
        self.previous=now
        self.age+=dt
        dx,dy,fast=self.direction(True)
        speed=(190 if fast else 115)/max(1,math.hypot(dx,dy))
        self.x+=dx*speed*dt
        self.y+=dy*speed*dt
        if self.age>=self.next_throw:
            horizontal=random.choice((True,False))
            lane=min(160,max(0,20*int((self.y if horizontal else self.x)/20)-20))
            start,velocity=random.choice(((-40,76),(200,-76)))
            self.discs.append([start,lane,velocity,0] if horizontal else [lane,start,0,velocity])
            self.next_throw+=2.4
        w,h=self.winfo_width(),self.winfo_height()
        scale=max(.1,min((w-20)/200,(h-12)/272))
        ox,oy=(w-200*scale)/2,(h-272*scale)/2+68*scale
        def pt(x,y):return ox+x*scale,oy+y*scale
        self.delete("all")
        self.create_rectangle(*pt(0,0),*pt(200,200),fill=INK,outline=MINT,width=2)
        size=max(1,round(62*scale))
        if self.photo is None or self.photo.width()!=size:
            self.photo=ImageTk.PhotoImage(self.sprite.resize((size,size),Image.Resampling.NEAREST),master=self)
        self.create_image(*pt(100,-34+math.sin(self.age*2)*.7),image=self.photo)
        bar_left,bar_top=pt(136,-34)
        bar_right,bar_bottom=pt(198,-28)
        self.create_rectangle(bar_left,bar_top,bar_right,bar_bottom,fill="#39283d",outline="")
        self.create_rectangle(bar_left,bar_top,bar_left+(bar_right-bar_left)*self.hp/200,bar_bottom,fill=MINT,outline="")
        self.create_text(*pt(167,-41),text=f"{self.hp} / 200 HP",fill=PAPER,font=("Consolas",max(8,round(6*scale)),"bold"))
        hit=not(4<self.x<196 and 4<self.y<196)
        for disc in self.discs:
            x,y,vx,vy=disc
            x=disc[0]=x+vx*dt
            y=disc[1]=y+vy*dt
            self.create_oval(*pt(x,y),*pt(x+40,y+40),fill="#464153",outline=PAPER,width=2)
            self.create_oval(*pt(x+5,y+5),*pt(x+35,y+35),outline="#aaa2b3")
            hit|=math.hypot(self.x-x-20,self.y-y-20)<24
        self.discs=[d for d in self.discs if -42<=d[0]<=202 and -42<=d[1]<=202]
        dagger_age=self.age-self.dagger_at
        if dagger_age>=0:
            if self.dagger_direction is None:
                self.dagger_direction=math.atan2(self.y+12,self.x-100)
                self.dagger_width=0
            heading=self.dagger_direction
            dx,dy=math.cos(heading),math.sin(heading)
            distance=max(0.,dagger_age-.65)*152
            x,y=100+dx*distance,-12+dy*distance
            if dagger_age<.65:
                self.create_line(*pt(x,y),*pt(x+45*dx,y+45*dy),fill=GOLD,dash=(4,4))
            pixels=max(3,round(29*scale))
            if pixels!=self.dagger_width:
                self.dagger_width=pixels
                art=self.dagger.resize((pixels,max(1,round(pixels*self.dagger.height/self.dagger.width))),Image.Resampling.LANCZOS)
                self.dagger_photo=ImageTk.PhotoImage(art.rotate(-math.degrees(heading),resample=Image.Resampling.BICUBIC,expand=True),master=self)
            self.create_image(*pt(x,y),image=self.dagger_photo)
            hit|=dagger_age>=.65 and abs((self.x-x)*dx+(self.y-y)*dy)<16 and abs((self.y-y)*dx-(self.x-x)*dy)<5
            if distance>330:
                self.dagger_direction=None
                self.dagger_at=self.age+random.uniform(.8,1.8)
        phase=self.age-self.swing_at+2.2
        if phase>=4.5:
            self.swing_at=self.age+random.uniform(.9,2.8)
            self.swing_edge=random.randrange(4)
            phase=self.age-self.swing_at+2.2
        px,py=((115,-15),(215,115),(85,215),(-15,85))[self.swing_edge]
        def eased(t):
            t=max(0,min(1,t))
            return t*t*(3-2*t)
        # Rotate around the grip. The blade and its collision zone share this angle.
        angle=-1.2+1.36*eased((phase-2.2)/.95)+2.82*eased((phase-3.2)/1.0)
        angle+=(2*math.pi-1.2-2.98)*eased((phase-4.2)/.3)
        angle+=self.swing_edge*math.pi/2
        ux,uy=math.cos(angle),math.sin(angle)
        width=max(4,round(169*scale))
        if width!=self.sword_size:
            self.sword_size=width
            self.scaled_sword=self.sword.resize((width,max(1,round(width*self.sword.height/self.sword.width))),Image.Resampling.LANCZOS)
        rotated=self.scaled_sword.rotate(-math.degrees(angle),resample=Image.Resampling.BICUBIC,expand=True)
        self.blade_photo=ImageTk.PhotoImage(rotated,master=self)
        if phase>=2.2:
            self.create_image(*pt(px+62*ux,py+62*uy),image=self.blade_photo)
            if phase<3.2:
                self.create_oval(*pt(min(198,max(2,px))-2,min(198,max(2,py))-2),*pt(min(198,max(2,px))+2,min(198,max(2,py))+2),fill=GOLD,outline="")
        along=(self.x-px)*ux+(self.y-py)*uy
        across=abs(-(self.x-px)*uy+(self.y-py)*ux)
        hit|=3.2<=phase<4.2 and 21<=along<=147 and across<9
        if hit and self.age>=self.protected_until:
            self.hearts-=1
            self.protected_until=self.age+1.
        self.x=max(5,min(195,self.x))
        self.y=max(5,min(195,self.y))
        self.create_text(*pt(30,-34),text="♥"*self.hearts+"♡"*(3-self.hearts),
                         fill="#ff4088",font=("Segoe UI",max(12,round(11*scale)),"bold"))
        if self.age<self.protected_until:
            self.create_oval(*pt(self.x-8,self.y-8),*pt(self.x+8,self.y+8),outline=MINT)
        draw_king(self,*pt(self.x,self.y),13*scale,True)
        if self.hearts==0:
            self.done(False)
        elif self.age>=self.next_qte:
            self.next_qte+=10.
            self.keys.clear()
            self.timing=Arena(self,dict(kind="qte",seed=random.randrange(1000000)),self.finish_timing)
        else:self.after(frame_delay(now),self.tick)
