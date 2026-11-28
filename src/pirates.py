import math
import random

from PIL import Image, ImageDraw, ImageTk

from arena import GOLD, MINT, PAPER
from knight_art import knight, sword


TITLE = "Пиратский залп"
SIZE = 200
MUZZLES = ((100, 3), (197, 100), (100, 197), (3, 100))
DURATION = 40 / 3
KNIGHT_TITLE = "Стальной рыцарь"
VOLLEY_INTERVAL = 2.05 / 3
WARNING = .48
RADIUS = 4


class PirateRaid:
    duration = DURATION
    muzzles = MUZZLES
    def __init__(self, seed, practice=False):
        self.rng = random.Random(seed)
        self.sides = (1,) if practice else (0, 1)
        self.players = [[86., 100.], [100. if practice else 114., 100.]]
        self.velocity = [[0., 0.], [0., 0.]]
        self.elapsed = 0.
        self.next_warning = .55
        self.fire_at = 0.
        self.loaded = False
        self.aim = []
        self.shots = []
        self.volleys = 0

    @property
    def complete(self):
        return self.elapsed >= self.duration

    def prepare(self):
        maximum = min(3, 1 + self.volleys // 2)
        count = self.rng.randint(max(1, maximum - 1), maximum)
        self.aim = []
        for gun in self.rng.sample(range(4), count):
            x, y = MUZZLES[gun]
            px, py = self.players[self.rng.choice(self.sides)]
            # Lock the aim before the warning. Keep the trajectory inside the arena.
            dx = max(25, min(175, px + self.rng.uniform(-12, 12))) - x
            dy = max(25, min(175, py + self.rng.uniform(-12, 12))) - y
            length = math.hypot(dx, dy)
            self.aim.append((gun, dx / length, dy / length, self.rng.choice(("hat", "coin"))))
        self.fire_at = self.next_warning + WARNING
        self.loaded = True
        self.next_warning += VOLLEY_INTERVAL
        self.volleys += 1

    def step(self, dt, directions):
        self.elapsed += dt
        if self.elapsed >= self.next_warning:
            self.prepare()
        if self.loaded and self.fire_at <= self.elapsed:
            self.loaded = False
            speed = min(144, 103 + 5 * self.volleys)
            for gun, dx, dy, shape in self.aim:
                x, y = self.muzzles[gun]
                self.shots.append([x, y, dx * speed, dy * speed, shape])
        dead = []
        for side in self.sides:
            position = self.players[side]
            old_x, old_y = position
            dx, dy, *shift = directions[side]
            fast = any(shift)
            speed = (198 if fast else 112) / max(1, math.hypot(dx, dy))
            for axis, direction in enumerate((dx, dy)):
                velocity = self.velocity[side]
                velocity[axis] += (direction * speed - velocity[axis]) * min(1, dt * (8 if fast else 24))
                position[axis] += velocity[axis] * dt
            if any(v <= RADIUS + 1 or v >= SIZE - RADIUS - 1 for v in position):
                dead.append(side)
                continue
            for x, y, vx, vy, shape in self.shots:
                # Sweep relative motion so a fast shot cannot skip over the player.
                rx, ry = x - old_x, y - old_y
                sx = vx * dt - (position[0] - old_x)
                sy = vy * dt - (position[1] - old_y)
                offsets = (-10,-5,0,5,10) if shape in ("sword","seeker") else (0,)
                speed = math.hypot(vx,vy)
                def hits(offset):
                    x0,y0=rx+offset*vx/speed,ry+offset*vy/speed
                    fraction=max(0,min(1,-(x0*sx+y0*sy)/max(.000001,sx*sx+sy*sy)))
                    return math.hypot(x0+fraction*sx,y0+fraction*sy)<=RADIUS+(4 if shape=="hat" else 3)
                if any(hits(offset) for offset in offsets):
                    dead.append(side)
                    break
        for shot in self.shots:
            shot[0] += shot[2] * dt
            shot[1] += shot[3] * dt
        self.shots = [s for s in self.shots if -5 < s[0] < SIZE+5 and -5 < s[1] < SIZE+5]
        return dead

    def bot(self):
        px, py = self.players[0]
        hazards = [(x, y, vx, vy, 0) for x, y, vx, vy, _ in self.shots]
        delay = self.fire_at - self.elapsed
        if delay > 0:
            speed = min(144, 103 + 5*self.volleys)
            hazards.extend((*self.muzzles[gun], dx*speed, dy*speed, delay) for gun, dx, dy, _ in self.aim)
        def clearance(direction):
            dx, dy = direction
            speed = 112 / max(1, math.hypot(dx, dy))
            margin = SIZE
            for t in (.1, .2, .35, .5, .65):
                x, y = px + dx*speed*t, py + dy*speed*t
                margin = min(margin, x, SIZE-x, y, SIZE-y)
                for hx, hy, vx, vy, delay in hazards:
                    if t >= delay:
                        margin = min(margin, math.hypot(x-hx-vx*(t-delay), y-hy-vy*(t-delay)))
            return margin
        return max(((0,0), (1,0), (-1,0), (0,1), (0,-1), (1,1), (-1,1), (1,-1), (-1,-1)), key=clearance)

    def snapshot(self):
        return dict(pirates=True, players=[p[:] for p in self.players], elapsed=self.elapsed,
                    fire_at=self.fire_at, aim=self.aim[:], shots=[(x,y,shape) for x,y,_,_,shape in self.shots])


class KnightRaid(PirateRaid):
    duration = 12

    def step(self,dt,directions):
        for shot in self.shots:
            x,y,vx,vy,shape=shot
            if shape!="seeker":continue
            px,py=min((self.players[s] for s in self.sides),key=lambda p:math.dist((x,y),p))
            error=math.atan2(vx*(py-y)-vy*(px-x),vx*(px-x)+vy*(py-y))
            if abs(error)<math.pi/2:
                angle=math.atan2(vy,vx)+max(-.42*dt,min(.42*dt,error))
                speed=math.hypot(vx,vy)
                shot[2:4]=[speed*math.cos(angle),speed*math.sin(angle)]
        return super().step(dt,directions)

    def prepare(self):
        self.fire_at=self.next_warning+.6
        second=self.fire_at>=6
        self.muzzles=[(100,1)]*(3 if second else 2)
        if second:
            # Spawn in open space with enough room to react after the warning.
            for _ in range(2):
                candidates=[(self.rng.uniform(12,188),self.rng.uniform(12,188)) for _ in range(24)]
                def clearance(point):
                    return min(math.dist(point,p) for p in [*self.players,*self.muzzles])
                self.muzzles.append(max(candidates,key=clearance))
        else:
            along=self.rng.uniform(12,188)
            self.muzzles.append(self.rng.choice([(along,1),(along,199),(1,along),(199,along)]))
        self.aim=[]
        px,py=self.players[self.rng.choice(self.sides)]
        for i,(x,y) in enumerate(self.muzzles):
            angle=math.atan2(py-y,px-x)
            if (x,y)==(100,1):
                angle+=(i-(1 if second else .5))*.27
            self.aim.append((i,math.cos(angle),math.sin(angle),"seeker" if second and i==1 else "sword"))
        self.loaded=True
        self.next_warning+=1.35
        self.volleys+=1

    def snapshot(self):
        frame=super().snapshot()
        frame.update(knight=True,origins=self.muzzles,blades=[(x,y,math.degrees(math.atan2(vy,vx))) for x,y,vx,vy,_ in self.shots])
        frame["shots"]=[]
        return frame


def captain(frame):
    image = Image.new("RGBA", (42, 37))
    p = ImageDraw.Draw(image)
    shadow, leather, skin, light = "#30203c", "#824456", "#e69979", "#ffd2a5"
    # Bicorn with a broken gold braid and a skull over the bandanna.
    p.polygon([(1,8),(6,10),(11,7),(14,2),(25,1),(29,5),(31,8),(40,6),
               (39,12),(34,16),(7,16),(2,13)], fill=shadow)
    p.line([(2,8),(6,10),(11,7),(14,2),(24,1),(29,5),(32,8),(39,6)],fill=GOLD,width=2)
    p.rectangle((18,5,23,8),fill=PAPER)
    p.rectangle((19,9,22,10),fill=PAPER)
    p.point([(19,7),(22,7)], fill=shadow)
    p.rectangle((10,13,32,16),fill="#e45683")
    p.polygon([(31,15),(38,15),(36,19),(40,21),(34,22),(31,18)],fill="#a23563")
    p.polygon([(10,17),(31,17),(31,22),(28,30),(21,34),(13,30),(10,24)],fill=leather)
    p.polygon([(12,17),(30,17),(29,24),(25,29),(16,27),(12,23)],fill=skin)
    p.rectangle((8,19,12,23),fill=skin)
    p.rectangle((9,23,11,25),outline=GOLD)
    p.line([(12,16),(27,20),(31,16)],fill=shadow,width=2)
    p.rectangle((23,18,28,21),fill=shadow)
    p.line([(14,20),(16,19),(18,20 if frame%2 else 19)],fill=shadow,width=1)
    p.rectangle((19,21,21,23),fill=light)
    jaw = (0,2,4,2)[frame]
    p.polygon([(12,23),(16,25),(20,24),(24,25),(29,23),(27,29+jaw),
               (23,32+jaw),(16,31+jaw),(13,28+jaw)],fill=shadow)
    p.polygon([(15,25),(20,26),(26,25),(24,28+jaw),(18,28+jaw)],fill="#641f42")
    p.line([(15,25),(19,26),(24,26),(26,25)],fill=PAPER,width=2)
    if jaw:
        p.rectangle((19,27+jaw,23,27+jaw),fill="#f27593")
    return image


COIN = ("  ###  "," ## ## ","##   ##","## # ##","##   ##"," ## ## ","  ###  ")
HAT = ("   ###   ","  #####  ","# ##### #","#########"," ####### ")


class PiratePainter:
    def __init__(self):
        self.size = None
        self.portraits = []
        self.blades = {}

    def paint(self, canvas, frame, role):
        w, h = canvas.winfo_width(), canvas.winfo_height()
        scale = min(w/237, h/283)
        if scale < .2:
            return
        ox, oy = (w-SIZE*scale)/2, (h-283*scale)/2+60*scale
        def point(x,y):
            return ox+x*scale, oy+y*scale
        def rect(x,y,x1,y1,color):
            canvas.create_rectangle(*point(x,y),*point(x1,y1),outline="",fill=color)
        def line(x,y,x1,y1,color,width=1,**kw):
            canvas.create_line(*point(x,y),*point(x1,y1),fill=color,width=width*scale,**kw)
        elapsed = frame["elapsed"]
        armored = frame.get("knight",False)
        frame_id = int(elapsed*6)%4
        size = (max(1,round(46*scale)),max(1,round(40*scale)))
        if self.size != (size,armored):
            self.size = size,armored
            self.blades.clear()
            portrait=knight if armored else captain
            self.portraits = [ImageTk.PhotoImage(portrait(i).resize(size, Image.Resampling.NEAREST),master=canvas) for i in range(4)]
        if armored:
            until=frame["fire_at"]-elapsed
            frame_id=1 if until>.3 else 2 if until>0 else 3 if -.22<until<=0 else 0
        canvas.create_image(*point(100,-37+(0,1,0,-1)[frame_id]),image=self.portraits[frame_id])
        canvas.create_text(*point(77,-19),anchor="se",text=KNIGHT_TITLE if armored else TITLE,fill=PAPER,font=("Segoe UI",max(7,int(7*scale)),"bold"))
        duration=KnightRaid.duration if armored else DURATION
        canvas.create_text(*point(199,-19),anchor="se",text=f"{max(0,math.ceil(duration-elapsed)):02d} с",
                           fill=MINT,font=("Consolas",max(7,int(9*scale)),"bold"))
        rect(-2,-2,202,202,"#7f4663")
        rect(0,0,200,200,"#211d34")
        for x in range(20,200,20):
            for y in range(20,200,20):
                rect(x,y,x+.8,y+.8,"#42354e")
        for i in range(0,200,10):
            for a,b,c,d in [(i,2,i+2,0),(i,200,i+2,198),(0,i+2,2,i),(198,i+2,200,i)]:
                line(a,b,c,d,"#f07890")
        active = {gun:(dx,dy) for gun,dx,dy,_ in frame["aim"]}
        delay = frame["fire_at"]-elapsed
        if armored and delay>0:
            for gun,dx,dy,_ in frame["aim"]:
                x,y=frame["origins"][gun]
                rect(x-2,y-2,x+2,y+2,GOLD)
                line(x,y,x+dx*31,y+dy*31,MINT,dash=(3,4))
        for gun,(x,y) in enumerate(() if armored else MUZZLES):
            dx,dy = active.get(gun, ((100-x)/97,(100-y)/97))
            armed = gun in active and delay>0
            if armed:
                span = min((SIZE-x)/dx if dx>0 else -x/dx if dx<0 else math.inf,
                           (SIZE-y)/dy if dy>0 else -y/dy if dy<0 else math.inf)
                line(x,y,x+span*dx,y+span*dy,"#b58079" if delay<.35 else "#745367",dash=(3,6))
            recoil = max(0, 1+delay/.18) if gun in active and -.18<delay<=0 else 0
            bx, by = x-dx*(5+4*recoil), y-dy*(5+4*recoil)
            def barrel(back,front,half,color):
                points=[]
                for along,across in [(back,-half),(front,-half),(front,half),(back,half)]:
                    points.extend(point(bx+dx*along-dy*across,by+dy*along+dx*across))
                canvas.create_polygon(points,fill=color,outline="")
            rect(x-5,y-5,x+5,y+5,"#90536b")
            barrel(-6,6,4,"#725c83")
            barrel(-5,-3,4.5,GOLD)
            barrel(3,7,5,GOLD if armed else "#beb0c6")
            barrel(6,8,3,"#372638")
            if recoil>.4:
                barrel(8,12+3*recoil,2.5,PAPER)
        for x,y,angle in frame.get("blades",()):
            key=round(angle/5)*5
            if key not in self.blades:
                sprite=sword().rotate(-key,Image.Resampling.NEAREST)
                extent=max(1,round(27*scale))
                self.blades[key]=ImageTk.PhotoImage(sprite.resize((extent,extent),Image.Resampling.NEAREST),master=canvas)
            canvas.create_image(*point(x,y),image=self.blades[key])
        for x,y,shape in frame["shots"]:
            sprite = HAT if shape=="hat" else COIN
            pixel_x = 1 if shape=="hat" else (.6 if frame_id==1 else 1)
            for row,mask in enumerate(sprite):
                for col,cell in enumerate(mask):
                    if cell=="#":
                        a = x+(col-len(mask)/2)*pixel_x
                        b = y+row-len(sprite)/2
                        rect(a,b,a+pixel_x,b+1,"#ffffff")
        for side,(x,y) in enumerate(frame["players"]):
            if role=="practice" and side==0:
                continue
            canvas.create_oval(*point(x-RADIUS,y-RADIUS),*point(x+RADIUS,y+RADIUS),
                               fill=PAPER if side else "#151225",outline=MINT,width=max(1,scale))
        hint = "Белые — WASD   ·   Чёрные — стрелки" if role=="local" else "Стрелки или WASD   ·   Уклоняйтесь от залпов"
        canvas.create_text(*point(100,217),text=hint,fill=MINT,font=("Segoe UI",max(7,int(6.5*scale))))
