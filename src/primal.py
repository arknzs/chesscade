import math

from PIL import Image, ImageDraw

JUMP_WARNING=.85
JUMP_DURATION=JUMP_WARNING/1.5
HELMET_WINDUP=.32
HELMET_FLIGHT=2.6


SLASH_END = .78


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
        if self.slash and now>=self.slash[2]+SLASH_END:self.slash=None
        if self.flight and now>=self.flight[0]+HELMET_FLIGHT+.16:self.flight=None
        self.spears=[(x,y+dt*105) for x,y in self.spears if y<214]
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
                impact=now+JUMP_WARNING
                self.jump=(x,y,impact)
                m.zones.append((impact,[(x,y),(x+40,y),(x+40,y+40),(x,y+40)]))
                m.reservations.append((impact+.85,block))
                break
        elif m.piece=="b":
            self.flight=(now+HELMET_WINDUP,m.rng.choice((-1,1)),m.rng.uniform(68,80))
        elif m.piece=="r":
            horizontal=m.rng.choice((False,True))
            cross=m.y if horizontal else m.x
            lanes=[i*20 for i in range(1,9) if not i*20-15<cross<i*20+35]
            lane=m.rng.choice(lanes)
            bounds=(0,lane,200,lane+20) if horizontal else (lane,0,lane+20,200)
            self.wall=(*bounds,now+2)
        elif m.piece=="q":
            self.slash=(m.rng.randrange(4),m.rng.randrange(9)*20,now+.6)

    def helmet(self,now):
        if not self.flight:return None
        start,sign,radius=self.flight
        if not start<=now<start+HELMET_FLIGHT:return None
        phase=(now-start)/(HELMET_FLIGHT/2)
        u=min(1,max(0,phase if phase<1 else 2-phase))
        progress=u*u*(3-2*u)
        angle=math.pi*progress
        return 100-sign*radius*math.cos(angle),24+radius*math.sin(angle)

    def block(self,x,y):
        if not self.wall:return False
        a,b,c,d,_=self.wall
        return a-4<x<c+4 and b-4<y<d+4

    def slash_hits(self,m):
        if not self.slash:
            return False
        edge,lane,impact=self.slash
        cross=m.x if edge%2==0 else m.y
        return impact<=m.time<impact+.5 and lane-4<cross<lane+44

    def damage(self,m):
        pos=self.helmet(m.time)
        return (pos is not None and math.dist(pos,(m.x,m.y))<7) or any(abs(m.x-x)<6 and abs(m.y-y)<13 for x,y in self.spears)


def officer_helmet(white):
    image=Image.new("RGBA",(22,28))
    p=ImageDraw.Draw(image)
    light,steel,shade=("#fff1ce","#bbb9c5","#656782") if white else ("#b6bdde","#62617e","#34314e")
    p.polygon([(0,16),(4,10),(11,0),(16,8),(20,16),(21,21),(17,25),(11,27),(5,24),(2,20)],fill=steel,outline=shade)
    p.polygon([(1,16),(4,10),(11,0),(10,10),(6,15)],fill=light)
    p.line([(11,3),(12,12),(20,16)],fill=light,width=2)
    p.line([(3,17),(10,19),(19,16)],fill=shade,width=2)
    p.line([(11,20),(11,25)],fill=light)
    return image


def primal_portrait(base,piece,white,phase):
    image=Image.new("RGBA",(62,50))
    if piece=="b":
        base=base.copy()
        ImageDraw.Draw(base).rectangle((12,0,32,24),fill=(0,0,0,0))
    image.alpha_composite(base,(6,7))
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
    elif piece=="b":
        p.polygon([(22,23),(31,20),(36,25),(33,32),(26,34),(23,29)],fill="#dba88e",outline="#6c4f60")
        p.line([(25,24),(29,22),(34,24)],fill="#443544",width=2)
        if phase==0:
            image.alpha_composite(officer_helmet(white),(18,5))
        elif phase==1:
            p.line([(37,34),(42,26),(39,18)],fill="#9297b0",width=4)
            image.alpha_composite(officer_helmet(white),(30,1))
        else:
            hand=((48,25),(44,30),(42,17))[phase-2]
            p.line([(36,34),(41,31),hand],fill="#9297b0",width=4)
            p.rectangle((hand[0]-1,hand[1]-1,hand[0]+2,hand[1]+2),fill=pale)
    elif piece=="r":
        for x in (8,42):
            p.ellipse((x,31,x+11,44),fill="#ae776a",outline="#57445a")
            p.line((x+2,39,x+7,36),fill="#e1ae88",width=2)
            p.rectangle((x,29,x+10,34),fill="#8b8ea7",outline=dark)
    return image
