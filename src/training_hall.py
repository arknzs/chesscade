"""Walkable training hall inside the courtyard camp."""
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageOps, ImageTk
from courtyard_menu import Courtyard

ART = Path(__file__).with_name("courtyard")


class TrainingHall(Courtyard):
    def __init__(self,parent,opponents,start,leave,position,remember):
        self.residents=[*opponents,("sign",None,"Временно отсутствует")]
        self.stations=[.32+i*.275 for i in range(len(self.residents))]
        self.east_camera_limit=self.stations[-1]-.65
        actions=[lambda key=k,name=n:start(key,name) for _,k,n in opponents]
        actions.append(lambda:None)
        super().__init__(parent,actions,position,remember,lambda:True)
        self.west_camera_limit=0
        self.camera=max(0,min(self.east_camera_limit,self.x-.5))
        self.bind("<Escape>",lambda _:leave())

    def limit_x(self,value):
        return max(.035,min(self.east_camera_limit+.96,value))

    def nearby(self):
        if self.y>.89:
            return None
        return next((i for i,x in enumerate(self.stations) if abs(self.x-x)<.096),None)

    def blocked(self,x,y):
        return y<.786 and any(abs(x-pos)<.032 for pos in self.stations)

    def click(self,event):
        self.focus_set()
        station=next((int(tag[4:]) for tag in self.gettags("current") if tag.startswith("slot")),None)
        self.enter_on_arrival=station is not None
        if station is not None:
            self.goal=(self.stations[station],.84)
        else:
            self.goal=(self.limit_x(self.camera+event.x/self.winfo_width()),max(.74,min(.95,event.y/self.winfo_height())))

    def prepare(self,w,h):
        self.images={}
        with Image.open(ART/"hall"/"interior.png") as art:
            wall=ImageOps.fit(art,(w,h))
            for i,frame in enumerate((wall,ImageOps.mirror(wall))):
                self.images["wall",i]=ImageTk.PhotoImage(frame,master=self)
        for asset,_,_ in self.residents[:-1]:
            with Image.open(ART/"hall"/(asset+".png")) as art:
                height=max(1,round(h*(.18 if asset.startswith("primal") else .15)))
                sprite=art.resize((max(1,round(height*art.width/art.height)),height),Image.Resampling.NEAREST)
                self.images[asset]=ImageTk.PhotoImage(sprite,master=self)
        self.prepare_hero(ART,h)
        self.size=w,h

    def render(self):
        w,h=self.winfo_width(),self.winfo_height()
        if min(w,h)<40:return
        if self.size!=(w,h):self.prepare(w,h)
        self.delete("all")
        tile,offset=divmod(round(self.camera*w),w)
        for i in range(2):
            self.create_image(i*w-offset,0,anchor="nw",image=self.images["wall",(tile+i)%2])
        if self.y<.775:self.draw_hero(w,h)
        near=self.nearby()
        for i,(pos,(asset,_,name)) in enumerate(zip(self.stations,self.residents)):
            x=(pos-self.camera)*w
            if x<-.16*w or x>1.16*w:continue
            y=.775*h
            tag="slot"+str(i)
            if asset=="sign":
                self.create_rectangle(x-5,y-45,x+5,y,fill="#726659",outline="#262330",tags=tag)
                self.create_rectangle(x-87,y-63,x+87,y-30,fill="#393340",outline="#ada398",width=2,tags=tag)
                self.create_text(x,y-47,text=name,fill="#fff5df",font=("Segoe UI",10,"bold"),tags=tag)
            else:
                sprite=self.images[asset]
                self.create_oval(x-h*.035,y-3,x+h*.035,y+3,fill="#484250",outline="",tags=tag)
                self.create_image(x,y,image=sprite,anchor="s",tags=tag)
                if i==near:
                    self.create_text(x,y-sprite.height()-13,text=name,fill="white",font=("Segoe UI",12,"bold"),tags=tag)
        if self.y>=.775:self.draw_hero(w,h)
        if near is not None and self.residents[near][1] is not None:
            self.create_text(w/2,h-17,text="E / Enter   ·   Начать бой",fill="white",font=("Segoe UI",11,"bold"))
