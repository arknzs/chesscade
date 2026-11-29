"""Single-player Russian draughts. Captured pieces block until the turn ends."""
import tkinter as tk
import math
import time
from threading import Thread
from queue import Queue
from pathlib import Path
from PIL import Image,ImageTk
from draughts_ai import king_move

DIAGONALS=((-1,-1),(1,-1),(-1,1),(1,1))


class Draughts:
    def __init__(self):
        self.board={(x,y):1 if y>=5 else -1 for x in range(8) for y in range(8)
                    if (x+y)%2 and (y<=2 or y>=5)}
        self.turn=1
        self.chain=None
        self.captured=set()
        self.result=""
        self.seen={self.position():1}

    def position(self):
        return self.turn,tuple(sorted(self.board.items()))

    def options(self,origin,captures):
        x,y=origin
        piece=self.board[origin]
        king=abs(piece)==2
        result={}
        for dx,dy in DIAGONALS:
            victim=None
            a,b=x+dx,y+dy
            while 0<=a<8 and 0<=b<8:
                other=self.board.get((a,b),0)
                if other:
                    if not captures or victim or other*self.turn>0 or (a,b) in self.captured:
                        break
                    victim=(a,b)
                else:
                    if captures and victim:
                        result[a,b]=victim
                    elif not captures and (king or dy==-self.turn):
                        result[a,b]=None
                    if not king:break
                a+=dx;b+=dy
        return result

    def legal(self):
        pieces=[self.chain] if self.chain else [p for p,v in self.board.items() if v*self.turn>0]
        for captures in (True,False):
            moves={p:m for p in pieces if (m:=self.options(p,captures))}
            if moves or self.chain:return moves
        return {}

    def move(self,origin,dest):
        choices=self.legal().get(origin,{})
        if self.result or dest not in choices:return False
        piece=self.board.pop(origin)
        self.board[dest]=2*self.turn if dest[1]==(0 if self.turn==1 else 7) else piece
        victim=choices[dest]
        if victim:
            self.captured.add(victim)
            if self.options(dest,True):
                self.chain=dest
                return True
        for square in self.captured:del self.board[square]
        self.captured.clear()
        self.chain=None
        self.turn=-self.turn
        key=self.position()
        self.seen[key]=self.seen.get(key,0)+1
        if not self.legal():self.result="Победа белых" if self.turn<0 else "Победа чёрных"
        elif self.seen[key]>=3:self.result="Ничья · повтор позиции"
        return True


class DraughtsBoard(tk.Canvas):
    def __init__(self,parent,status):
        super().__init__(parent,bg="#19162a",highlightthickness=0)
        self.game=Draughts()
        with Image.open(Path(__file__).with_name("draughts-king.png")) as sprite:
            self.avatar=ImageTk.PhotoImage(sprite.resize((88,88),Image.Resampling.NEAREST),master=self)
        self.reacted=0.
        self.mood=""

        self.selected=None
        self.status=status
        self.bind("<Configure>",lambda _:self.paint())
        self.bind("<Button-1>",self.click)

    def layout(self):
        w,h=self.winfo_width(),self.winfo_height()
        cell=max(1,min(w-200,h)//8)
        return (w-cell*8)//2,(h-cell*8)//2,cell

    def play(self,src,dst):
        side=self.game.turn
        captured=self.game.legal().get(src,{}).get(dst)
        if not self.game.move(src,dst):return False
        self.selected=self.game.chain if self.game.turn==1 else None
        if captured:
            self.reacted=time.monotonic()
            self.mood="Ха-ха!" if side==-1 else "Ой-ой!"
            self.animate(self.reacted)
        self.paint()
        if self.game.turn==-1 and not self.game.result:self.after(280,self.bot)
        return True

    def animate(self,start):
        if self.reacted!=start:return
        if time.monotonic()-start>1.2:self.mood=""
        self.paint()
        if self.mood:self.after(32,lambda:self.animate(start))

    def bot(self):
        result=Queue()
        Thread(target=lambda:result.put(king_move(self.game)),daemon=True).start()
        def poll():
            if result.empty():self.after(30,poll)
            else:self.play(*result.get_nowait())
        self.after(30,poll)

    def click(self,event):
        if self.game.turn!=1 or self.game.result:return
        ox,oy,c=self.layout()
        pos=((event.x-ox)//c,(event.y-oy)//c)
        if self.play(self.selected,pos):return
        if not self.game.chain:
            self.selected=pos if pos in self.game.legal() else None
        self.paint()

    def paint(self):
        self.delete("all")
        g=self.game
        moves=g.legal()
        self.status.set(g.result or ("Белые" if g.turn==1 else "Чёрные")+
                        (" · продолжите взятие" if g.chain else " · обязательное взятие" if any(v for m in moves.values() for v in m.values()) else " · ваш ход"))
        ox,oy,c=self.layout()
        if g.turn==-1 and not g.result:self.status.set("Шашечный король обдумывает ход…")
        age=time.monotonic()-self.reacted
        bounce=-6*abs(math.sin(age*13)) if self.mood=="Ха-ха!" else 0
        shake=5*math.sin(age*23) if self.mood=="Ой-ой!" else 0
        x,y=ox/2,self.winfo_height()-50
        self.create_image(x+shake,y+bounce,image=self.avatar)
        if self.mood:self.create_text(x,y-57+bounce,text=self.mood,fill="#80e8df",font=("Segoe UI",12,"bold"))
        for x in range(8):
            for y in range(8):
                pos=(x,y);a,b=ox+x*c,oy+y*c
                color="#50888c" if pos==self.selected else ("#49405d" if (x+y)%2 else "#c9c3d5")
                self.create_rectangle(a,b,a+c,b+c,fill=color,outline="")
                v=g.board.get(pos)
                if v:
                    fill="#eeeaf4" if v>0 else "#252133"
                    rim="#5b536a" if v>0 else "#b9adc7"
                    if pos in g.captured:fill="#766e80"
                    for inset in (.12,.21):
                        self.create_oval(a+c*inset,b+c*inset,a+c*(1-inset),b+c*(1-inset),fill=fill,outline=rim,width=2)
                    if abs(v)==2:self.create_text(a+c/2,b+c/2,text="♛",fill=rim,font=("Segoe UI Symbol",max(8,c//3)))
                elif pos in moves.get(self.selected,{}):
                    self.create_oval(a+.4*c,b+.4*c,a+.6*c,b+.6*c,fill="#76eee5",outline="")
