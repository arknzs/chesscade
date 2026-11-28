import math
import random
import time

from PIL import Image, ImageTk

from arena import GOLD, MINT, PAPER
from capture_art import portrait
from survival import DuelView


NAMES={"p":"Пешка-рекрут","n":"Боевой конь","b":"Слон-офицер","r":"Страж ладьи","q":"Ферзь"}
SIZE=200


def touches(x,y,polygon,radius=4):
    inside=False
    for i,(a,b) in enumerate(polygon):
        c,d=polygon[i-1]
        dx,dy=c-a,d-b
        t=max(0,min(1,((x-a)*dx+(y-b)*dy)/max(1e-9,dx*dx+dy*dy)))
        if math.hypot(x-a-t*dx,y-b-t*dy)<=radius:
            return True
        if (b>y)!=(d>y) and x<a+(y-b)*dx/dy:
            inside=not inside
    return inside


def stripe(x,y,dx,dy):
    # Clip the band against the square, including diagonal stripes at corners.
    poly=[(0,0),(SIZE,0),(SIZE,SIZE),(0,SIZE)]
    for sign in (-1,1):
        clipped=[]
        for i,end in enumerate(poly):
            start=poly[i-1]
            a=sign*((start[0]-x)*dy-(start[1]-y)*dx)-6
            b=sign*((end[0]-x)*dy-(end[1]-y)*dx)-6
            if (a>0)!=(b>0):
                t=a/(a-b)
                clipped.append(tuple(start[k]+t*(end[k]-start[k]) for k in (0,1)))
            if b<=0:clipped.append(end)
        poly=clipped
    return poly


class CaptureFight:
    def __init__(self,piece,seed):
        self.piece=piece
        self.rng=random.Random(seed)
        self.duration={"p":7,"n":10,"b":10,"r":10,"q":12}[piece]
        self.hp=3 if piece=="q" else 1
        self.x=self.y=100.
        self.vx=self.vy=0.
        self.time=0.
        self.next_attack=.55
        self.invulnerable=0.
        self.stones=[]
        self.zones=[]
        self.reservations=[]

    def attack(self):
        x,y=self.x,self.y
        if self.piece=="p":
            angle=math.atan2(y-3,x-100)+self.rng.uniform(-.07,.07)
            angles=(angle,angle+self.rng.choice((-.22,.22))) if self.rng.random()<.3 else (angle,)
            for aim in angles:
                self.stones.append([100.,3.,228*math.cos(aim),228*math.sin(aim)])
        elif self.piece=="n":
            self.knight_zone()
        else:
            directions=[]
            if self.piece in ("b","q"):
                directions.append((math.sqrt(.5),self.rng.choice((-1,1))*math.sqrt(.5)))
            if self.piece in ("r","q"):
                directions.append(self.rng.choice(((1,0),(0,1))))
            for dx,dy in directions:
                self.zones.append((self.time+1,stripe(x,y,dx,dy)))
        self.next_attack+= {"p":1.45/3,"n":.72,"b":.76,"r":.76,"q":.59}[self.piece]

    def escape_points(self):
        """Places reachable by one short dodge and a stop, including braking distance."""
        points=[]
        dt=.025
        for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
            x,y,vx,vy=self.x,self.y,self.vx,self.vy
            speed=115/max(1,math.hypot(dx,dy))
            for tick in range(1,75):
                t=tick*dt
                if t>.175:
                    moving=t<.70
                    vx+=(dx*speed*moving-vx)*dt*24
                    vy+=(dy*speed*moving-vy)*dt*24
                x+=vx*dt
                y+=vy*dt
                if not (7<x<193 and 7<y<193):break
                if any(start<=self.time+t<=start+.85 and touches(x,y,p,6) for start,p in self.zones):break
            else:
                points.append((x,y))
        return points

    def knight_zone(self):
        self.reservations=[(end,cells) for end,cells in self.reservations if end>self.time]
        occupied=set().union(*(cells for _,cells in self.reservations))
        sx,sy=self.rng.choice((-1,1)),self.rng.choice((-1,1))
        swap=self.rng.randrange(2)
        def offset(u,v):
            return (sx*v,sy*u) if swap else (sx*u,sy*v)
        offsets=[offset(u,v) for u,v in [(0,0),(0,-1),(0,-2),(1,0)]]
        lead=min(.5,52/max(1,math.hypot(self.vx,self.vy)))
        target_x=max(10,min(190,self.x+lead*self.vx))
        target_y=max(10,min(190,self.y+lead*self.vy))
        escapes=self.escape_points()
        if not escapes:return
        candidates=[]
        for i in range(10):
            for j in range(10):
                cells={(i+a,j+b) for a,b in offsets}
                if occupied.isdisjoint(cells) and all(0<=a<10 and 0<=b<10 for a,b in cells):
                    distance=math.hypot(20*i+10-target_x,20*j+10-target_y)
                    candidates.append((distance+self.rng.uniform(0,12),i,j,cells))
        for _,i,j,cells in sorted(candidates):
            corners=[offset(u,v) for u,v in [(-.5,-2.5),(.5,-2.5),(.5,-.5),(1.5,-.5),(1.5,.5),(-.5,.5)]]
            poly=[(20*(i+.5+a),20*(j+.5+b)) for a,b in corners]
            if not any(not touches(x,y,poly,7) for x,y in escapes):continue
            self.zones.append((self.time+1,poly))
            self.reservations.append((self.time+1+.85,cells))
            break

    def step(self,dt,direction):
        self.time+=dt
        if self.time>=self.next_attack:self.attack()
        dx,dy,fast=direction
        speed=(195 if fast else 115)/max(1,math.hypot(dx,dy))
        blend=min(1,dt*(8 if fast else 24))
        self.vx+=(dx*speed-self.vx)*blend
        self.vy+=(dy*speed-self.vy)*blend
        self.x+=self.vx*dt
        self.y+=self.vy*dt
        hit=not(5<self.x<195 and 5<self.y<195)
        self.zones=[(t,p) for t,p in self.zones if self.time<t+.85]
        hit|=any(self.time>=t and touches(self.x,self.y,p) for t,p in self.zones)
        for stone in self.stones:
            stone[0]+=stone[2]*dt
            stone[1]+=stone[3]*dt
            hit|=math.hypot(self.x-stone[0],self.y-stone[1])<=6.5
        self.stones=[s for s in self.stones if -4<s[0]<204 and -4<s[1]<204]
        if hit and self.time>=self.invulnerable:
            self.hp-=1
            self.invulnerable=self.time+.9
        self.x=max(5,min(195,self.x));self.y=max(5,min(195,self.y))
        if self.hp<=0:return False
        if self.time>=self.duration:return True
        return None


class CaptureArena(DuelView):
    def __init__(self,parent,event,done):
        super().__init__(parent,"practice")
        self.model=CaptureFight(event["piece"],event["seed"])
        self.white=event["white"]
        self.sprint=event.get("sprint",True)
        self.done=done
        self.images=[]
        self.image_size=None
        self.previous=time.monotonic()
        self.job=self.after(16,self.tick)
        self.bind("<Destroy>",self.cancel)

    def cancel(self,event):
        if self.job is not None:
            self.after_cancel(self.job)
            self.job=None

    def tick(self):
        self.job=None
        now=time.monotonic()
        outcome=self.model.step(min(.05,now-self.previous),self.direction(True))
        self.previous=now
        if outcome is not None:
            self.done(outcome)
            return
        self.draw()
        self.job=self.after(16,self.tick)

    def draw(self):
        self.delete("all")
        m=self.model
        w,h=self.winfo_width(),self.winfo_height()
        s=min(w/234,h/280)
        if s<.2:return
        left,top=(w-200*s)/2,(h-280*s)/2+60*s
        def pt(x,y):return left+x*s,top+y*s
        def rect(x,y,a,b,**kw):self.create_rectangle(*pt(x,y),*pt(a,b),**kw)
        dim=max(1,round(50*s))
        if self.image_size!=dim:
            self.images=[ImageTk.PhotoImage(portrait(m.piece,self.white,i).resize((dim,round(dim*42/48)),Image.Resampling.NEAREST),master=self) for i in range(3)]
            self.image_size=dim
        phase=int(m.time*5)%3
        self.create_image(*pt(100,-34+(phase==1)),image=self.images[phase])
        self.create_text(*pt(76,-20),anchor="e",text=NAMES[m.piece],fill=PAPER,font=("Segoe UI",max(7,int(7*s)),"bold"))
        self.create_text(*pt(198,-20),anchor="e",text=f"{math.ceil(m.duration-m.time):02d} с",fill=MINT,font=("Consolas",max(8,int(9*s)),"bold"))
        rect(0,0,200,200,fill="#211d34",outline="#ee819a",width=max(1,2*s))
        for x in range(20,200,20):
            for y in range(20,200,20):
                rect(x,y,x+1,y+1,fill="#473c55",outline="")
        for t,poly in m.zones:
            active=m.time>=t
            coords=[v for p in poly for v in pt(*p)]
            self.create_polygon(coords,fill="#dd597c" if active else "",outline="#ffbdcf" if active else GOLD,width=max(1,1.4*s))
        for x,y,_,_ in m.stones:
            rect(x-2.5,y-2,x+2.5,y+2,fill="#b1a4aa",outline="")
            rect(x-2,y-2,x,y,fill=PAPER,outline="")
        self.create_oval(*pt(m.x-4,m.y-4),*pt(m.x+4,m.y+4),outline=MINT,width=2,
                         fill=MINT if m.time<m.invulnerable and phase else PAPER)
        if m.piece=="q":
            self.create_text(*pt(100,212),text="♥ "*m.hp+"♡ "*(3-m.hp),fill="#f57898",font=("Segoe UI",max(9,int(10*s)),"bold"))
        else:
            self.create_text(*pt(100,212),text="Уклоняйтесь стрелками или WASD",fill=MINT,font=("Segoe UI",max(7,int(7*s))))
