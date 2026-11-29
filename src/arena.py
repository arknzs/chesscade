from player_marker import draw_king
import math
import random
import time
import tkinter as tk

INK = "#101020"
PAPER = "#f4edda"
MINT = "#6feae6"
GOLD = "#ffbd70"


def frame_delay(start):
    """Target 60 Hz including the time spent simulating and drawing."""
    return max(1, round(1000 * (1/60 - (time.monotonic() - start))))


def draw_danger_edges(canvas, x, y, scale, color=GOLD, inset=5):
    width,height=320*scale,192*scale
    edge=inset*scale
    for x0,y0,x1,y1 in [(x,y,x+width,y+edge),(x,y+height-edge,x+width,y+height),
                       (x,y+edge,x+edge,y+height-edge),(x+width-edge,y+edge,x+width,y+height-edge)]:
        canvas.create_rectangle(x0,y0,x1,y1,fill=color,outline="",stipple="gray50")
    canvas.create_rectangle(x,y,x+width,y+height,outline=color,width=2)


def wave_parts(vertical,pos,gap,reverse,half_gap):
    limit=192 if vertical else 320
    start=limit-pos-9 if reverse else pos
    if vertical:
        return [(0,start,gap-half_gap,start+9),(gap+half_gap,start,320,start+9)]
    return [(start,0,start+9,gap-half_gap),(start,gap+half_gap,start+9,192)]


def movement_key(event):
    # Tk on Windows reports virtual key codes even with a Cyrillic layout.
    return {65:"a",68:"d",83:"s",87:"w"}.get(event.keycode,event.keysym.lower())


class Arena(tk.Canvas):
    def __init__(self, parent, event, done):
        super().__init__(parent, bg=INK, highlightthickness=0, takefocus=True)
        self.event, self.done = event, done
        self.rng = random.Random(event["seed"])
        self.keys = set()
        self.x, self.y = 160., 96.
        self.velocity=[0.,0.]
        self.waves = []
        self.boss = event.get("boss",self.rng.randrange(2))
        self.target = self.rng.uniform(.28, .73)
        self.phase = self.rng.uniform(0, 2)
        self.start = self.previous = time.monotonic()
        self.timer = None
        self.resolved=False
        self.window=self.winfo_toplevel()
        self.space_binding=None
        if event["kind"] in ("qte","duel"):
            self.space_binding=self.window.bind("<KeyPress-space>",self.space_strike,add="+")
            self.bind("<KeyPress-space>",self.space_strike)
        self.bind("<KeyPress>", self.key)
        self.bind("<KeyRelease>", lambda e: self.keys.discard(movement_key(e)))
        self.bind("<FocusOut>", lambda _: self.keys.clear())
        self.bind("<Button-1>", lambda _: self.strike())
        self.bind("<Destroy>", self.cancel)
        self.bind("<Map>",lambda _: self.after_idle(self.focus_set))
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.focus_set()
        self.tick()

    def space_strike(self,event):
        if self.winfo_viewable() and self.grab_current() is None:
            self.strike()
            return "break"

    def cancel(self, _):
        if self.space_binding:
            self.window.unbind("<KeyPress-space>",self.space_binding)
            self.space_binding=None
        if self.timer:
            self.after_cancel(self.timer)
            self.timer = None

    def key(self, e):
        self.keys.add(movement_key(e))

    def marker(self, elapsed):
        return .5 + .5 * math.sin(3.3 * elapsed + self.phase)

    def strike(self):
        self.focus_set()
        t = time.monotonic() - self.start
        if self.event["kind"] in ("qte","duel") and not self.resolved and t > .3:
            self.resolved=True
            self.done(abs(self.marker(t) - self.target) <= .15 and t < 5)

    def tick(self):
        self.timer = None
        now = time.monotonic()
        elapsed, dt = now - self.start, min(.05, now - self.previous)
        self.previous = now
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        def label(y, s, size, color=PAPER, weight="normal"):
            self.create_text(w/2, y, text=s, font=("Segoe UI", size, weight), fill=color)
        if self.event["kind"] in ("qte","duel"):
            card_width=min(460,w*.88)
            tile=54
            drift=int(elapsed*10)%(2*tile)
            for row,y0 in enumerate(range(-tile,h+tile,tile)):
                for col,x0 in enumerate(range(-2*tile,w+tile,tile)):
                    if (row+col)%2==0:
                        x=x0+drift
                        self.create_rectangle(x,y0,x+tile,y0+tile,fill="#18162a",outline="")
                        self.create_text(x+27,y0+27,text="♞" if row%2 else "♜",fill="#29243e",font=("Segoe UI Symbol",20))
            left, right=(w-card_width)/2,(w+card_width)/2
            top, bottom=h*.23,h*.77
            self.create_rectangle(left,top,right,bottom,fill="#1b1930",outline="#493660")
            label(h*.31,"ВЗЯТИЕ · ТАЙМИНГ",10,MINT,"bold")
            label(h*.40,"Поймай момент",24,"#f4efff","bold")

            rail_start=left+24
            rail_end=right-24
            span=max(0,rail_end-rail_start)
            y=h*.52
            self.create_line(rail_start,y,rail_end,y,fill="#493660",width=9,capstyle="round")
            zone_start=rail_start+(self.target-.15)*span
            zone_end=rail_start+(self.target+.15)*span
            self.create_line(zone_start,y,zone_end,y,fill="#28565e",width=17,capstyle="round")
            self.create_line(zone_start,y,zone_end,y,fill=MINT,width=7)
            for edge in (zone_start,zone_end):
                self.create_line(edge,y-10,edge,y+10,fill=MINT,width=2)
            position=self.marker(elapsed)
            marker=rail_start+position*span
            bright=MINT if abs(position-self.target)<=.15 else "#c7a6f5"
            self.create_polygon(marker,y-10,marker+8,y,marker,y+10,marker-8,y,
                                fill="#f4efff",outline=bright,width=2)

            label(h*.62,"Пробел или щелчок в бирюзовой зоне",10,"#c2b9da")
            self.create_rectangle(w/2-32,h*.66,w/2+32,h*.73,fill="#332842",outline="")
            label(h*.695,f"{max(0,5-elapsed):.1f} с",11,GOLD if elapsed>=4 else MINT,"bold")
            if elapsed >= 5:
                self.done(False)
                return
        else:
            label(h*.13, ["Вертикальный поток","Маятник"][self.boss], 24, weight="bold")
            label(h*.22, "Уклоняйся стрелками или WASD", 12, MINT)
            scale = min(w*.87/320, h*.48/192)
            ox, oy = (w-320*scale)/2, h*.31
            def box(x,y,a,b,color):
                self.create_rectangle(ox+x*scale,oy+y*scale,ox+a*scale,oy+b*scale,fill=color,outline="")
            box(0,0,320,192,"#1d302d")
            dx = int(bool(self.keys & {"right","d"}))-int(bool(self.keys & {"left","a"}))
            dy = int(bool(self.keys & {"down","s"}))-int(bool(self.keys & {"up","w"}))
            fast=self.event.get("sprint",True) and bool(self.keys & {"shift_l","shift_r"})
            for i,d in enumerate((dx,dy)):
                target=d*(285 if fast else 154)/max(1,math.hypot(dx,dy))
                self.velocity[i]+=(target-self.velocity[i])*min(1,dt*(5.5 if fast else 24))
            self.x+=self.velocity[0]*dt
            self.y+=self.velocity[1]*dt
            if not(6<self.x<314 and 6<self.y<186):
                self.done(False)
                return
            age = elapsed - 1.3
            if age >= 0:
                while len(self.waves) <= int(age/1.48):
                    vertical = self.boss == 0 or bool(self.rng.randrange(2))
                    reverse = self.boss != 0 and bool(self.rng.randrange(2))
                    self.waves.append((vertical,self.rng.uniform(49, (320 if vertical else 192)-49),reverse))
                for i,(vertical,gap,reverse) in enumerate(self.waves):
                    pos = (age-i*1.48)*132-12
                    limit = 192 if vertical else 320
                    if pos > limit: continue
                    for x,y,a,b in wave_parts(vertical,pos,gap,reverse,39):
                        box(x,y,a,b,GOLD)
                        if x-5 < self.x < a+5 and y-5 < self.y < b+5:
                            self.done(False)
                            return
            draw_danger_edges(self,ox,oy,scale,inset=6)
            cx,cy,r = ox+self.x*scale,oy+self.y*scale,6*scale
            draw_king(self,cx,cy,2.4*r,True)
            label(h*.88,"До конца волны   %.1f с" % max(0,9-elapsed),12,GOLD)
            if elapsed >= 9:
                self.done(True)
                return
        self.timer = self.after(frame_delay(now),self.tick)
