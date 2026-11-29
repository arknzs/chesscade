from player_marker import draw_king
import math
import random
import time

from PIL import Image, ImageTk

from arena import GOLD, MINT, PAPER, frame_delay
from capture_art import portrait
from primal import HELMET_FLIGHT, JUMP_DURATION, SLASH_END, PrimalAttacks, officer_helmet, primal_portrait
from survival import DuelView
from queen_scene import QueenScene, play_laugh


NAMES={"p":"Пешка","n":"Конь","b":"Слон","r":"Ладья","q":"Ферзь"}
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
    def __init__(self,piece,seed,primal=False,attack_rate=1.):
        self.piece=piece
        self.rng=random.Random(seed)
        self.duration={"p":7,"n":10,"b":10,"r":10,"q":12}[piece]
        self.primal=PrimalAttacks() if primal else None
        if primal:self.duration=19 if piece=="q" else 15
        self.hp=3 if piece=="q" or primal else 1
        self.x=self.y=100.
        self.vx=self.vy=0.
        self.time=0.
        self.elapsed=0.
        self.attack_rate=attack_rate
        self.next_attack=1.35 if piece=="p" else .55
        self.invulnerable=0.
        self.defeat_at=None
        self.stones=[]
        self.zones=[]
        self.reservations=[]

    def attack(self):
        x,y=self.x,self.y
        if self.piece=="p":
            origin=self.rng.uniform(5,195) if self.primal else 100
            speed=150 if self.primal else 165
            angle=math.atan2(y-3,x-origin)+self.rng.uniform(-.07,.07)
            angles=(angle,angle+self.rng.choice((-.22,.22))) if self.rng.random()<.3 else (angle,)
            for aim in angles:
                self.stones.append([origin,3.,speed*math.cos(aim),speed*math.sin(aim)])
        elif self.piece=="n":
            self.knight_zone()
        else:
            directions=[]
            if self.piece in ("b","q"):
                directions.append((math.sqrt(.5),self.rng.choice((-1,1))*math.sqrt(.5)))
            if self.piece in ("r","q"):
                directions.append(self.rng.choice(((1,0),(0,1))))
            if self.primal and self.piece=="q":
                directions=[self.rng.choice(directions)]
            for dx,dy in directions:
                self.zones.append((self.time+1,stripe(x,y,dx,dy)))
        self.next_attack+= {"p":1.45/3,"n":.72,"b":.76,"r":.76,"q":.59}[self.piece]
        if self.primal and self.piece=="r":self.next_attack+=.76*(1/.6-1)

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
        self.elapsed+=dt
        self.time+=dt*self.attack_rate
        if self.defeat_at is not None:
            return False if self.time>=self.defeat_at else None
        if self.primal:
            self.primal.update(self,dt)
            if self.piece=="q" and ((self.primal.slash and self.time<self.primal.slash[2]+.5) or self.primal.next_special+.6-self.time<=1):
                self.next_attack=self.time+.25
        if self.time>=self.next_attack:self.attack()
        dx,dy,fast=direction
        speed=(195 if fast else 115)/max(1,math.hypot(dx,dy))
        blend=min(1,dt*(8 if fast else 24))
        self.vx+=(dx*speed-self.vx)*blend
        self.vy+=(dy*speed-self.vy)*blend
        nx,ny=self.x+self.vx*dt,self.y+self.vy*dt
        if not self.primal or not self.primal.block(nx,self.y):self.x=nx
        if not self.primal or not self.primal.block(self.x,ny):self.y=ny
        hit=not(5<self.x<195 and 5<self.y<195)
        self.zones=[(t,p) for t,p in self.zones if self.time<t+.85]
        hit|=any(self.time>=t and touches(self.x,self.y,p) for t,p in self.zones)
        if self.primal:
            if self.primal.slash_hits(self):
                self.hp=0
                self.defeat_at=self.primal.slash[2]+SLASH_END
                return None
            hit|=self.primal.damage(self)
        for stone in self.stones:
            stone[0]+=stone[2]*dt
            stone[1]+=stone[3]*dt
            hit|=math.hypot(self.x-stone[0],self.y-stone[1])<=6.5
        self.stones=[s for s in self.stones if -4<s[0]<204 and -4<s[1]<204]
        if hit and self.elapsed>=self.invulnerable:
            self.hp-=1
            self.invulnerable=self.elapsed+.9
        self.x=max(5,min(195,self.x));self.y=max(5,min(195,self.y))
        if self.hp<=0:return False
        if self.elapsed>=self.duration:return True
        return None


class CaptureArena(DuelView):
    def __init__(self,parent,event,done):
        super().__init__(parent,"practice")
        self.checkers_queen=event.get("checkers_queen",False)
        self.model=CaptureFight(event["piece"],event["seed"],event.get("primal",False),
                                attack_rate=1.5 if self.checkers_queen else 1.)
        self.white=event["white"]
        self.queen=QueenScene(self.white) if self.model.primal and self.model.piece=="q" else None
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
            if not outcome and self.queen:
                play_laugh(self,self.queen,lambda:self.done(False),hint=not self.checkers_queen and random.random()<.07)
            else:
                self.done(outcome)
            return
        self.draw()
        self.job=self.after(frame_delay(now),self.tick)

    def draw(self):
        self.delete("all")
        m=self.model
        w,h=self.winfo_width(),self.winfo_height()
        regular_queen=m.piece=="q" and not m.primal
        s=min(w/234,h/280)
        if regular_queen:s=min(w/234,h/310)
        if s<.2:return
        left,top=(w-200*s)/2,(h-280*s)/2+60*s
        if regular_queen:top=(h-310*s)/2+90*s
        def pt(x,y):return left+x*s,top+y*s
        def rect(x,y,a,b,**kw):self.create_rectangle(*pt(x,y),*pt(a,b),**kw)
        special=m.primal
        dim=max(2,round((65 if special else 50)*s))
        if regular_queen:dim=max(2,round(78*s))
        if not self.queen and self.image_size!=dim:
            self.images=[]
            count=5 if special and m.piece=="b" else 3
            if regular_queen:count=1
            for i in range(count):
                art=portrait(m.piece,self.white,i%3)
                if special:art=primal_portrait(art,m.piece,self.white,i)
                size=(max(1,round(dim*art.width/art.height)),dim) if regular_queen else (dim,round(dim*art.height/art.width))
                self.images.append(ImageTk.PhotoImage(art.resize(size,Image.Resampling.NEAREST),master=self))
            self.image_size=dim
            if special and m.piece=="b":
                helmet=officer_helmet(self.white)
                square=Image.new("RGBA",(36,36))
                square.alpha_composite(helmet,(7,4))
                extent=max(1,round(17*s))
                self.helmet_frames=[ImageTk.PhotoImage(square.rotate(i*45).resize((extent,extent),Image.Resampling.NEAREST),master=self) for i in range(8)]
        phase=int(m.time*5)%3
        if special and m.piece=="p":phase=1 if special.throw_at-.45<m.time<special.throw_at else 2 if 0<=m.time-special.throw_at<.25 else 0
        if special and m.piece=="b":
            phase=0
            if special.flight:
                age=m.time-special.flight[0]
                phase=1 if age<0 else 2 if age<.18 else 3 if age<HELMET_FLIGHT-.16 else 4
        traveling=special and (special.slash or special.jump)
        avatar_x=100
        if special and m.piece=="p" and -.45<=m.time-special.throw_at<.55:
            age=m.time-special.throw_at
            blend=max(0,min(1,(age+.45)/.23,(.55-age)/.3))
            avatar_x+=(special.spear_x-100-17)*blend
        if regular_queen:
            x,y=pt(100,-45)
            self.create_image(x,y+min(1.,s*.65)*math.sin(m.time*2.15),image=self.images[0])
        elif not traveling and not self.queen:self.create_image(*pt(avatar_x,-32+(phase==1)),image=self.images[phase])
        title="Праймал "+NAMES[m.piece].lower() if special else NAMES[m.piece]
        self.create_text(*(pt(0,-42) if self.queen else pt(69,-20)),anchor="w" if self.queen else "e",text=title,fill=PAPER,font=("Segoe UI",max(7,int(6*s)),"bold"))
        self.create_text(*pt(198,-42 if self.queen else -20),anchor="e",text=f"{math.ceil(max(0,m.duration-m.elapsed)):02d} с",fill=MINT,font=("Consolas",max(8,int(9*s)),"bold"))
        rect(0,0,200,200,fill="#211d34",outline="#ee819a",width=max(1,2*s))
        for x in range(20,200,20):
            for y in range(20,200,20):
                rect(x,y,x+1,y+1,fill="#473c55",outline="")
        for t,poly in m.zones:
            active=m.time>=t
            coords=[v for p in poly for v in pt(*p)]
            self.create_polygon(coords,fill="#dd597c" if active else "",outline="#ffbdcf" if active else GOLD,width=max(1,1.4*s))
        if special:
            if special.wall:
                a,b,c,d,_=special.wall
                rect(a,b,c,d,fill="#51475d",outline="#b7a8ad")
                for row,y in enumerate(range(b,d,5)):
                    for x in range(a-6*(row%2),c,12):
                        rect(max(a,x),y,min(c,x+12),min(d,y+5),fill="#776775",outline="#483b50")
            if special.jump:
                x,y,t=special.jump
                u=max(0,min(1,(m.time-t+JUMP_DURATION)/JUMP_DURATION))
                self.create_image(*pt(100+(x+20-100)*u,-30+(y+50)*u-32*math.sin(math.pi*u)),image=self.images[phase])
            if self.queen:self.queen.draw(self,m,pt,s)
            helmet=special.helmet(m.time)
            if helmet:
                x,y=helmet
                age=m.time-special.flight[0]
                self.create_image(*pt(x,y),image=self.helmet_frames[int(age*24)%8])
            elif special.flight and m.piece=="b" and phase==4:
                start,sign,radius=special.flight
                u=min(1,(m.time-start-HELMET_FLIGHT)/.16)
                self.create_image(*pt((100-sign*radius)*(1-u)+113*u,24*(1-u)-45*u),image=self.helmet_frames[0])
            for x,y in special.spears:
                self.create_line(*pt(x,y-11),*pt(x,y+5),fill=GOLD,width=max(1,2.5*s))
                self.create_polygon(*pt(x-2.5,y+3),*pt(x+2.5,y+3),*pt(x,y+12),fill=PAPER)
        for x,y,_,_ in m.stones:
            rect(x-2.5,y-2,x+2.5,y+2,fill="#b1a4aa",outline="")
            rect(x-2,y-2,x,y,fill=PAPER,outline="")
        if m.elapsed<m.invulnerable and phase:
            self.create_oval(*pt(m.x-6,m.y-6),*pt(m.x+6,m.y+6),outline=MINT,width=2)
        if m.defeat_at is None:
            draw_king(self,*pt(m.x,m.y),12*s,True)
        if m.piece=="q" or special:
            self.create_text(*(pt(198,-29) if self.queen else pt(100,212)),anchor="e" if self.queen else "center",text="♥ "*m.hp+"♡ "*(3-m.hp),fill="#f57898",font=("Segoe UI",max(9,int(10*s)),"bold"))
        else:
            self.create_text(*pt(100,212),text="Уклоняйтесь стрелками или WASD",fill=MINT,font=("Segoe UI",max(7,int(7*s))))
