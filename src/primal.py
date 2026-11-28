import math

from PIL import Image, ImageDraw


class PrimalAttacks:
    def __init__(self):
        self.next_special=3.
        self.wall=None
        self.jump=None
        self.slash=None
        self.flight=None
        self.spears=[]
        self.throw_at=-10.
        self.spear_pending=False

    def update(self,m,dt):
        now=m.time
        if self.wall and now>=self.wall[-1]:self.wall=None
        if self.jump and now>=self.jump[2]+.85:self.jump=None
        if self.slash and now>=self.slash[2]+.5:self.slash=None
        if self.flight and now>=self.flight[0]+2.6:self.flight=None
        self.spears=[(x,y+dt*105) for x,y in self.spears if y<207]
        if self.spear_pending and self.throw_at<=now:
            self.spears.append((self.spear_x,0))
            self.spear_pending=False
        if now<self.next_special:return
        self.next_special+=3.
        if m.piece=="p":
            self.throw_at=now+.45
            self.spear_pending=True
            self.spear_x=max(12,min(188,m.x+m.rng.uniform(-19,19)))
        elif m.piece=="n":
            cells=[(i,j) for i in range(9) for j in range(9)]
            m.rng.shuffle(cells)
            escapes=m.escape_points()
            occupied=set().union(*(c for end,c in m.reservations if end>now))
            for i,j in sorted(cells,key=lambda c:math.dist(((c[0]+1)*20,(c[1]+1)*20),(m.x,m.y))):
                block={(i+a,j+b) for a in (0,1) for b in (0,1)}
                x,y=i*20,j*20
                if block & occupied or not any(px<x-8 or px>x+48 or py<y-8 or py>y+48 for px,py in escapes):continue
                impact=now+.85
                self.jump=(x,y,impact)
                m.zones.append((impact,[(x,y),(x+40,y),(x+40,y+40),(x,y+40)]))
                m.reservations.append((impact+.85,block))
                break
        elif m.piece=="b":
            self.flight=(now,m.rng.choice((-1,1)),m.rng.uniform(68,80))
        elif m.piece=="r":
            for _ in range(40):
                a=m.rng.randint(2,5)
                w,h=m.rng.choice(((a,1),(1,a)))
                x=m.rng.randint(1,9-w)*20
                y=m.rng.randint(1,9-h)*20
                if not (x-15<m.x<x+w*20+15 and y-15<m.y<y+h*20+15):
                    self.wall=(x,y,x+w*20,y+h*20,now+2)
                    break
        elif m.piece=="q":
            self.slash=(m.rng.randrange(4),m.rng.randrange(9)*20,now+.6)

    def helmet(self,now):
        if not self.flight:return None
        start,sign,radius=self.flight
        phase=(now-start)/1.3
        u=min(1,max(0,phase if phase<1 else 2-phase))
        progress=u*u*(3-2*u)
        angle=math.pi*progress
        return 100-sign*radius*math.cos(angle),24+radius*math.sin(angle)

    def block(self,x,y):
        if not self.wall:return False
        a,b,c,d,_=self.wall
        return a-4<x<c+4 and b-4<y<d+4

    def damage(self,m):
        if self.slash:
            edge,lane,impact=self.slash
            cross=m.x if edge%2==0 else m.y
            if impact<=m.time<impact+.5 and lane-4<cross<lane+44:
                m.hp=0
        pos=self.helmet(m.time)
        return (pos is not None and math.dist(pos,(m.x,m.y))<7) or any(abs(m.x-x)<5 and abs(m.y-y)<11 for x,y in self.spears)


def primal_portrait(base,piece,white,phase):
    image=Image.new("RGBA",(62,50))
    if piece!="q":image.alpha_composite(base,(6,7))
    p=ImageDraw.Draw(image)
    pale,ink="#f4eedc","#292538"
    light,dark=(pale,ink) if white else (ink,pale)
    if piece=="p":
        p.line((5,2,5,46),fill="#a97d53",width=2)
        p.rectangle((6,2,20,15),fill=light,outline="#9b8a82")
        p.polygon([(8,13),(11,9),(10,10),(8,9),(11,5),(13,4),(14,6),(16,5),(17,10),(18,13)],fill=dark)
        x=(47,50,54)[phase]
        if phase!=2:
            p.line((44,40,x,11),fill="#c09268",width=2)
            p.polygon([(x-2,12),(x+2,4),(x+2,13)],fill=pale)
        p.line([(40,35),(43,32),(x-1,23+phase*2)],fill="#d6a180",width=3)
    elif piece=="r":
        for x in (8,42):
            p.ellipse((x,31,x+11,44),fill="#ae776a",outline="#57445a")
            p.line((x+2,39,x+7,36),fill="#e1ae88",width=2)
            p.rectangle((x,29,x+10,34),fill="#8b8ea7",outline=dark)
    elif piece=="q":
        # Long silver hair, a cross-tipped crown, layered sleeves and a curved blade.
        p.polygon([(19,18),(24,15),(22,28),(17,34),(11,34),(7,39),(2,39),(9,31),(15,29)],fill="#e2dde0")
        p.line([(9,31),(14,31),(19,25)],fill="#9293a4",width=2)
        p.polygon([(18,37),(34,36),(40,46),(33,48),(29,44),(25,49),(19,45),(13,48),(11,46)],fill=light,outline="#6b6878")
        p.polygon([(22,19),(28,15),(36,20),(39,30),(47,39),(36,37),(31,28),(32,41),(26,33),(15,42),(19,28)],fill="#c4c5d1")
        p.polygon([(22,22),(34,21),(32,30),(26,32),(23,28)],fill="#e2c2ae")
        p.line((25,25,28,25),fill=ink)
        p.polygon([(19,13),(23,17),(27,9),(31,16),(38,12),(35,20),(21,20)],fill=light,outline="#91909e")
        p.line((28,5,28,12),fill=pale,width=2)
        p.line((25,7,31,7),fill=pale,width=2)
        p.polygon([(21,30),(29,33),(34,29),(42,41),(35,45),(25,40),(16,47),(12,41)],fill="#393648",outline="#b4b4c0")
        p.line([(17,42),(26,36),(33,38),(42,32)],fill="#aaa1a5",width=2)
        p.polygon([(25,32),(28,34),(26,37),(23,35)],fill=pale)
        hand=[(30,32),(32,33),(34,34),(37,35),(40,32),(46,27)][phase]
        p.line([(32,32),(34,38),hand],fill="#dad7d9",width=3)
        if phase>=4:p.line([hand,(hand[0]+8,hand[1]-7),(min(61,hand[0]+15),hand[1]-16)],fill=pale,width=2)
        else:p.line([(37,35),(41,32)],fill="#e3cf9d",width=2)
    return image
