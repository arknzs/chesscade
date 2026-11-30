"""Side-scrolling royal courtyard, measured in viewport widths."""
import math
import time
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageOps, ImageTk
from arena import movement_key


class Courtyard(tk.Canvas):
    east_camera_limit=1.
    stops=((.5,"Шахматная площадь","Новая партия","board"),
           (1.10,"Зал поединков","Выбрать бой","duels"),
           (1.72,"Тренировочный лагерь","Практика","camp"),
           (-.53,"Дворец Шашечного короля","Шашки","palace"))

    def __init__(self,parent,actions,position,remember,unlocked):
        super().__init__(parent,bg="#393643",highlightthickness=0,takefocus=True)
        self.actions,self.remember,self.unlocked=actions,remember,unlocked
        self.y=.88
        self.gate_open=unlocked()
        self.west_camera_limit=-.8 if self.gate_open else -.43
        self.x=position
        self.camera=max(self.west_camera_limit,min(self.east_camera_limit,self.x-.5))
        self.keys=set()
        self.goal=None
        self.enter_on_arrival=False
        self.distance=0.
        self.walking=False
        self.pose="front"
        self.size=None
        self.images={}
        self.previous=time.monotonic()
        self.bind("<Configure>",lambda e:self.render())
        self.bind("<Map>",lambda e:self.focus_set())
        self.bind("<FocusOut>",lambda e:self.keys.clear())
        self.bind("<KeyPress>",self.press)
        self.bind("<KeyRelease>",lambda e:self.keys.discard(movement_key(e)))
        self.bind("<Button-1>",self.click)
        self.pack(fill="both",expand=True)
        self.after(16,self.tick)

    def nearby(self):
        if not self.gate_open and abs(self.x-.035)<.13:return 3
        return next((i for i,stop in enumerate(self.stops)
                     if (i!=3 or self.gate_open) and abs(self.x-stop[0])<.145),None)

    def press(self,e):
        if e.keysym in ("Return","KP_Enter","space") or e.keycode==69:
            i=self.nearby()
            if i is not None:self.actions[i]()
            return "break"
        self.keys.add(movement_key(e))
        self.goal=None
        return "break"

    def click(self,e):
        self.focus_set()
        tags=self.gettags("current")
        if "guide" in tags:return
        stop=next((int(t[4:]) for t in tags if t.startswith("stop")),None)
        self.enter_on_arrival=stop is not None
        target=self.stops[stop][0] if stop is not None else self.camera+e.x/max(1,self.winfo_width())
        self.goal=(self.limit_x(target),.88 if stop is not None else max(.74,min(.95,e.y/max(1,self.winfo_height()))))

    def limit_x(self,value):
        return max(-.75 if self.gate_open else .035,min(1.95,value))

    def blocked(self,x,y):
        if not self.size:
            return False
        w,h=self.size
        px,feet=x*w,y*h
        radius=max(2,h*.012)
        gate="gate" if self.gate_open else "gate-closed"
        bounds=[(gate,.035*w-self.images[gate].width(),.953*h)]
        if not self.gate_open:
            bounds.append(("sign",.035*w+.02*h,.745*h))
        for pos,_,_,name in self.stops:
            if name=="duels":
                for offset in (-.052,.052):
                    if abs(px-(pos+offset)*w)<11+radius and feet<=.83*h+radius:
                        return True
            elif name!="palace" or self.gate_open:
                bounds.append((name,pos*w-self.images[name].width()/2,.83*h))
        for name,left,bottom in bounds:
            depths=self.depths[name]
            for sample in (px-radius,px,px+radius):
                col=math.floor(sample-left)
                if not 0<=col<len(depths) or depths[col]==0:
                    continue
                base=bottom-self.images[name].height()+depths[col]
                if name==gate:
                    # Only the stone piers touch the road. The lintel spans the passage.
                    u=col/len(depths)
                    if .55<u<.745:
                        continue
                    if base-.045*h<=feet<=base+radius:
                        return True
                elif feet<=base+radius:
                    return True
        return False

    def move(self,x,y):
        if not self.blocked(x,self.y):
            self.x=x
        if not self.blocked(self.x,y):
            self.y=y

    def tick(self):
        now=time.monotonic()
        dt=min(.05,now-self.previous)
        self.previous=now
        old,old_y=self.x,self.y
        if self.goal is not None:
            dx,dy=self.goal[0]-self.x,self.goal[1]-self.y
            fraction=min(1.,dt/max(.001,math.hypot(dx/.31,dy/.25)))
            self.move(self.x+dx*fraction,self.y+dy*fraction)
            reached=math.hypot(self.x-self.goal[0],self.y-self.goal[1])<1e-6
            if not reached and (self.x,self.y)==(old,old_y):
                self.goal=None
                self.enter_on_arrival=False
            if reached:
                self.goal=None
                near=self.nearby()
                if self.enter_on_arrival and near is not None:
                    self.remember(self.x)
                    self.enter_on_arrival=False
                    self.actions[near]()
                    if self.winfo_exists():self.after(16,self.tick)
                    return
        else:
            dx=int(bool(self.keys & {"right","d"}))-int(bool(self.keys & {"left","a"}))
            dy=int(bool(self.keys & {"down","s"}))-int(bool(self.keys & {"up","w"}))
            step=dt/max(1,math.hypot(dx,dy))
            self.move(self.limit_x(self.x+dx*.31*step),max(.74,min(.95,self.y+dy*.25*step)))
        camera=self.camera
        target=max(self.west_camera_limit,min(self.east_camera_limit,self.x-.5))
        self.camera+=(target-self.camera)*min(1,dt*10)
        if abs(self.camera-target)<.0003:self.camera=target
        was_walking=self.walking
        self.walking=(self.x,self.y)!=(old,old_y)
        previous_pose=self.pose
        if self.y<old_y:
            self.pose="back"
        elif self.x!=old:
            self.pose="right" if self.x>old else "left"
        elif self.y>old_y:
            self.pose="front"
        if self.x!=old:
            self.remember(self.x)
            self.distance+=abs(self.x-old)
        self.distance+=abs(self.y-old_y)
        if self.x!=old or self.y!=old_y or self.camera!=camera or previous_pose!=self.pose or was_walking!=self.walking:self.render()
        self.after(16,self.tick)

    def prepare(self,w,h):
        folder=Path(__file__).with_name("courtyard")
        self.images={}
        self.depths={}
        def store(name,src,size):
            scaled=src.resize(tuple(max(1,round(v)) for v in size),Image.Resampling.LANCZOS)
            self.images[name]=ImageTk.PhotoImage(scaled,master=self)
            if name=="horizon":
                self.images["horizon-mirrored"]=ImageTk.PhotoImage(ImageOps.mirror(scaled),master=self)
            if name not in ("horizon","terrace"):
                mask=scaled.convert("RGBA").getchannel("A").point(lambda a:255 if a>110 else 0)
                self.depths[name]=[(mask.crop((x,0,x+1,mask.height)).getbbox() or (0,0,0,0))[3]
                                   for x in range(mask.width)]
            if name.startswith("gate"):
                # Keep the near pier and the overhead arch in front of the traveller.
                front=scaled.convert("RGBA")
                from PIL import ImageDraw
                draw=ImageDraw.Draw(front)
                draw.polygon([(front.width*.75,front.height*.26),(front.width,front.height*.13),
                              (front.width,front.height),(front.width*.75,front.height)],fill=(0,0,0,0))
                self.images["gate-front"]=ImageTk.PhotoImage(front,master=self)
        gate_name="gate" if self.gate_open else "gate-closed"
        for name,width,height in (("horizon",1.62*w,.79*h),("terrace",w,.34*h),
                                  (gate_name,w,.51*h),
                                  ("sign",.15*w,.22*h),("board",.62*w,.55*h),("camp",.43*w,.53*h),("palace",.66*w,.68*h)):
            with Image.open(folder/(name+".png")) as art:
                if name=="horizon":
                    ratio=max(1.6*w/art.width,.80*h/art.height)
                elif name=="terrace":
                    ratio=.43*h/art.height
                else:
                    ratio=min(width/art.width,height/art.height)
                width,height=art.width*ratio,art.height*ratio
                store(name,art,(width,height))
        self.prepare_hero(folder,h)
        self.size=(w,h)

    def prepare_hero(self,folder,h):
        for pose,asset in (("front","hero-front"),("back","hero-back"),("left","hero-left"),("right","hero-left")):
            with Image.open(folder/(asset+".png")) as art:
                height=max(1,round(h*.14))
                width=max(1,round(height*art.width/art.height))
                sprite=ImageOps.mirror(art) if pose=="right" else art
                base=sprite.convert("RGBA").resize((width,height),Image.Resampling.NEAREST)
                self.images[pose]=ImageTk.PhotoImage(base,master=self)
                hip=round(height*.73)
                for frame in range(8):
                    step=math.sin(frame*math.tau/8)
                    walk=Image.new("RGBA",(width+8,height+6))
                    for leg,(l,r) in enumerate(((0,width//2),(width//2,width))):
                        swing=step if leg else -step
                        foot=base.crop((l,hip,r,height))
                        lift=round(max(0,swing)*height*.045)
                        shift=round(swing*height*.045) if pose in ("left","right") else 0
                        foot=foot.resize((r-l,max(1,height-hip-lift)),Image.Resampling.NEAREST)
                        walk.alpha_composite(foot,(4+l+shift,hip+5))
                    walk.alpha_composite(base.crop((0,0,width,hip)),(4,5))
                    self.images[pose,frame]=ImageTk.PhotoImage(walk,master=self)


    def render(self):
        w,h=self.winfo_width(),self.winfo_height()
        if min(w,h)<40:return
        if self.size!=(w,h):self.prepare(w,h)
        self.delete("all")
        sky=self.images["horizon"].width()
        first_tile,sky_offset=divmod(round(self.camera*w),sky)
        for k in range(math.ceil(w/sky)+1):
            name="horizon-mirrored" if (first_tile+k)%2 else "horizon"
            self.create_image(k*sky-sky_offset,0,image=self.images[name],anchor="nw")
        tile=self.images["terrace"].width()
        offset=(self.camera*w)%tile
        for k in range(math.ceil(w/tile)+1):
            self.create_image(k*tile-offset,h*.57,image=self.images["terrace"],anchor="nw")
        gate_right=(.035-self.camera)*w
        gate_name="gate" if self.gate_open else "gate-closed"
        tags=("palace_gate",) if self.gate_open else ("palace_gate","stop3")
        self.create_image(gate_right,h*.953,image=self.images[gate_name],anchor="se",tags=tags)
        if not self.gate_open:
            sign=self.images["sign"]
            self.create_image(gate_right+.02*h,h*.745,image=sign,anchor="sw",tags=("stop3","gate_sign"))
        for i,(pos,title,action,name) in enumerate(self.stops):
            if name=="palace" and not self.gate_open:continue
            x=(pos-self.camera)*w
            if x<-.4*w or x>1.4*w:continue
            tag=("stop"+str(i),)
            y=h*.83
            if name=="duels":
                # Stone gateway with a hanging, crossed-swords standard.
                for dx in (-.052,.052):
                    a=x+w*dx
                    self.create_rectangle(a-10,y-h*.29,a+10,y,fill="#686273",outline="#322f39",width=3,tags=tag)
                self.create_rectangle(x-.07*w,y-.33*h,x+.07*w,y-.28*h,fill="#aaa3ac",outline="#403b48",width=3,tags=tag)
                self.create_polygon(x-26,y-h*.28,x+26,y-h*.28,x+26,y-h*.13,x,y-h*.10,x-26,y-h*.13,fill="#383342",outline="#cec6be",tags=tag)
                self.create_text(x,y-h*.21,text="⚔",fill="#e5ded5",font=("Segoe UI Symbol",26),tags=tag)
            else:self.create_image(x,y,image=self.images[name],anchor="s",tags=tag)
            caption=title
            text=self.create_text(x,h*.875,text=caption,fill="#faf4ec",font=("Segoe UI",11,"bold"),tags=tag)
            l,t,r,b=self.bbox(text)
            plate=self.create_rectangle(l-10,t-3,r+10,b+3,fill="#292436",outline="#847b8d",tags=tag)
            self.tag_lower(plate,text)
        self.draw_hero(w,h)
        if self.y<.944 and self.gate_open:
            self.create_image(gate_right,h*.953,image=self.images["gate-front"],anchor="se",tags=tags)
        near=self.nearby()
        prompt="Стрелки / WASD   ·   идти" if near is None else "Enter / E   ·   "+self.stops[near][2]
        self.create_text(w/2,h-9,text=prompt,fill="white",font=("Segoe UI",10,"bold"),anchor="s")

    def draw_hero(self,w,h):
        px=(self.x-self.camera)*w
        frame=int(self.distance*110)%8
        feet=h*self.y
        self.create_oval(px-17,feet-4,px+17,feet+3,fill="#494350",outline="")
        bob=abs(math.sin(frame*math.tau/8))*1.5 if self.walking else 0
        self.create_image(px,feet-bob,image=self.images[(self.pose,frame) if self.walking else self.pose],anchor="s")
