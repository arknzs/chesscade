from courtyard_menu import Courtyard
from training_hall import TrainingHall
from draughts_arena import DraughtsArena
from draughts_board import DraughtsBoard
from capture_art import portrait
from knight_art import knight
from menu_art import chibi_queen
from pirates import captain
from primal import primal_portrait
import math
import json
from soundtrack import Soundtrack
from capture_battle import CaptureArena, NAMES as CAPTURE_NAMES
from circuit import Circuit
from pirates import KnightRaid, KNIGHT_TITLE, PirateRaid, TITLE as PIRATE_TITLE
from neon import NeonCheck, VolumeSlider, hearts
from pieces import PieceSet
import os
import queue
import random
import shutil
import socket
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import chess
import chess.engine
from PIL import Image, ImageTk, ImageDraw
from queen_scene import QueenScene, play_laugh
import subprocess
from concurrent.futures import ThreadPoolExecutor

LEVELS = {"Новичок": (0, .08), "Клубный": (7, .25), "Эксперт": (15, .65), "Мастер": (20, 1.5)}

BOT_LOSS_LIMITS = {"Новичок": 3, "Клубный": 2, "Эксперт": 2, "Мастер": 1}

from sunfish_player import SUNFISH_DEPTHS, sunfish_move

ENGINES=("Stockfish","Sunfish")

def computer_move(board, level, algorithm="Stockfish"):
    if algorithm=="Sunfish":
        return sunfish_move(board, SUNFISH_DEPTHS[level])
    skill, seconds = LEVELS[level]
    binary = Path(__file__).resolve().parent/"engine/stockfish.exe"
    with chess.engine.SimpleEngine.popen_uci(str(binary), creationflags=subprocess.CREATE_NO_WINDOW) as engine:
        engine.configure({"Skill Level":skill})
        return engine.play(board,chess.engine.Limit(time=seconds)).move.uci()
from arena import Arena, frame_delay, GOLD, INK, MINT, PAPER
from encounter import launch
from link import Link, PORT
from survival import Survival, DuelView
from match import Match, MAX_ENERGY

CARD, MUTED, LINE = "#1b1930", "#b8b1d2", "#39334f"
WAVE_NAMES=("Вертикальный поток","Маятник","Горизонтальный поток","Дрейф","Войти в круг","Покинуть круг")
PIRATE_PATTERN=len(WAVE_NAMES)
KNIGHT_PATTERN=PIRATE_PATTERN+1
RAIDS={PIRATE_PATTERN:("pirates",PirateRaid),KNIGHT_PATTERN:("knight",KnightRaid)}
TRIAL_NAMES=(*WAVE_NAMES,PIRATE_TITLE,KNIGHT_TITLE)
GUEST_DUELS=[("Toriel","toriel"),("Papyrus","papyrus"),("Sans","sans"),
                 ("Asgore","asgore"),("Undyne","undyne"),("Undyne the Undying","undying"),
                 ("Muffet","muffet"),("Mettaton EX","ex"),("Mettaton NEO","neo"),("Asriel","asriel")]
MODES = ["С компьютером", "Вдвоём за доской", "Создать LAN-стол", "Войти по IP"]
RATES={"Очень редко":(52,68),"Редко":(42,58),"Обычно":(32,48),"Часто":(22,38),"Очень часто":(12,28),"Выкл.":(0,0)}


def label(parent, text, size=11, color=PAPER, bold=False):
    return tk.Label(parent, text=text, fg=color, bg=parent.cget("bg"), anchor="center",
                    justify="center", font=("Segoe UI",size,"bold" if bold else "normal"))


class HomeButton(tk.Label):
    def __init__(self,parent,title,command):
        super().__init__(parent,text=title,bg="#493660",fg=PAPER,bd=0,
                         padx=12,pady=8,font=("Segoe UI",10,"bold"),
                         cursor="hand2",takefocus=True)
        self.command=command
        self.bind("<Button-1>",lambda _:self.invoke())
        self.bind("<space>",lambda _:self.invoke())
        self.bind("<FocusIn>",lambda _:self.configure(bg=MINT,fg=INK))
        self.bind("<FocusOut>",lambda _:self.configure(bg="#493660",fg=PAPER))

    def invoke(self):
        self.command()


def menu_focus(control):
    colors={key:control.cget(key) for key in ("bg","fg","activebackground","activeforeground")}
    if isinstance(control,tk.Radiobutton):colors["selectcolor"]=control.cget("selectcolor")
    focused="#a0fff2" if colors["bg"]==MINT else MINT
    def focus_in(_):
        control.configure(bg=focused,fg=INK,activebackground=focused,activeforeground=INK)
        if "selectcolor" in colors:control.configure(selectcolor=focused)
    control.bind("<FocusIn>",focus_in,add="+")
    control.bind("<FocusOut>",lambda _:control.configure(**colors),add="+")
    control.configure(highlightthickness=0)
    return control


def button(parent, text, command, primary=False):
    return menu_focus(tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                     bg=MINT if primary else "#493660", fg=INK if primary else PAPER,
                     activebackground=GOLD, activeforeground=INK, cursor="hand2",
                     highlightthickness=2,highlightbackground=parent.cget("bg"),highlightcolor=MINT,
                     padx=12, pady=7, font=("Segoe UI",10,"bold")))


def text_block(parent,text,size=11,color=PAPER,width=650):
    return tk.Label(parent,text=text,font=("Segoe UI",size),bg="#26213b",fg=color,
                    justify="center",wraplength=width,padx=14,pady=8)


def option_picker(parent, value, options, columns, titles=None):
    panel=tk.Frame(parent,bg=CARD)
    for index,name in enumerate(options):
        row,col=divmod(index,columns)
        panel.columnconfigure(col,weight=1,uniform="options")
        item=tk.Radiobutton(panel,text=titles[name] if titles else name,variable=value,value=name,indicatoron=False,
                            relief="flat",offrelief="flat",overrelief="flat",bd=0,
                            bg=LINE,fg=PAPER,selectcolor="#68316e",
                            activebackground="#4f4167",activeforeground=MINT,
                            highlightthickness=1,highlightbackground=CARD,highlightcolor=MINT,
                            font=("Segoe UI",9),cursor="hand2",padx=4,pady=4)
        menu_focus(item)
        item.grid(row=row,column=col,sticky="ew",padx=1,pady=1)
    return panel


class PartyMenu:
    def __init__(self, parent):
        self.popup=tk.Menu(parent,tearoff=False,bg=CARD,fg=PAPER,
                           activebackground="#68316e",activeforeground=PAPER,
                           disabledforeground=MUTED,relief="flat",bd=0,
                           font=("Segoe UI",10))
        self.trigger=button(parent,"Партия  ▾",self.open)

    def screen(self,title):
        self.popup.delete(0,"end")
        if title is None:
            self.trigger.pack_forget()
        else:
            self.trigger.configure(text=title+"  ▾")
            self.trigger.pack(side="right",padx=14)

    def open(self):
        try:
            self.popup.tk_popup(self.trigger.winfo_rootx(),
                                self.trigger.winfo_rooty()+self.trigger.winfo_height())
        finally:
            self.popup.grab_release()

    def __getattr__(self,name):
        return getattr(self.popup,name)


class App:
    def __init__(self, root):
        self.root = root
        root.title("Chesscade")
        root.iconbitmap(str(Path(__file__).with_name("chesscade.ico")))
        logo_dir=Path(__file__).resolve().parent/"logo"
        if not logo_dir.is_dir():
            logo_dir=logo_dir.parent.parent/"logo"
        self.brand_images=[]
        self.banner_images=[]
        for name, menu_size, banner_size in (
            ("emblem",(108,108),(34,34)),
            ("wordmark",(250,67),(112,34)),
        ):
            with Image.open(logo_dir/f"chesscade_{name}_grayscale.png") as asset:
                image=asset.crop(asset.getchannel("A").getbbox())
                for size, images in ((menu_size,self.brand_images),(banner_size,self.banner_images)):
                    preview=image.copy()
                    preview.thumbnail(size,Image.Resampling.LANCZOS)
                    images.append(ImageTk.PhotoImage(preview,master=root))
        root.geometry("1050x735")
        root.minsize(825,650)
        root.configure(bg=INK)
        self.role = None
        self.level=tk.StringVar(value="Клубный")
        self.algorithm=tk.StringVar(value="Stockfish")
        self.worker=ThreadPoolExecutor(max_workers=1)
        self.search=None
        self.mode = tk.StringVar(value=MODES[0])
        self.rate = tk.StringVar(value="Обычно")
        self.qte = tk.BooleanVar(value=True)
        self.sprint=tk.BooleanVar(value=True)
        self.variants=[tk.BooleanVar(value=True) for _ in TRIAL_NAMES]
        self.circuit=tk.BooleanVar(value=False)
        self.motion=tk.BooleanVar(value=True)
        self.undertale=tk.BooleanVar(value=True)
        local_data=Path(os.environ["LOCALAPPDATA"])
        profile=local_data/"Chesscade"
        legacy_profile=local_data/"Gambit67"
        for name in ("preferences.json","music.json"):
            previous=legacy_profile/name
            destination=profile/name
            if previous.is_file() and not destination.exists():
                try:
                    profile.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(previous,destination)
                except OSError:
                    pass
        self.config_path=profile/"preferences.json"
        self.checkers_presses=0
        self.encounter_path=local_data/"ChesscadeEncounters"
        legacy_encounters=local_data/"Gambit67Encounters"
        main_class="build/classes/java/main/Main.class"
        if not (self.encounter_path/main_class).is_file() and (legacy_encounters/main_class).is_file():
            self.encounter_path=legacy_encounters
        self.music=Soundtrack(self.config_path.with_name("music.json"))
        self.music_enabled=tk.BooleanVar(value=self.music.enabled)
        self.music_volume=tk.IntVar(value=self.music.volume)
        try:
            prefs=json.loads(self.config_path.read_text(encoding="utf8"))
            self.algorithm.set(prefs["algorithm"] if prefs.get("algorithm") in ENGINES else "Sunfish" if "algorithm" in prefs else "Stockfish")
            if prefs.get("rate") in RATES:self.rate.set(prefs["rate"])
            for key,var in [("maze",self.circuit),("motion",self.motion),("capture",self.qte),("sprint",self.sprint),("undertale",self.undertale)]:
                if type(prefs.get(key)) is bool:var.set(prefs[key])
            selected=prefs.get("variants")
            if isinstance(selected,list) and any(i in selected for i in range(len(TRIAL_NAMES))):
                for i,var in enumerate(self.variants):var.set(i in selected)
        except (OSError,ValueError,AttributeError): pass
        self.external_path = None
        self.link = self.game = self.state = self.arena = self.proc = None
        self.encounter_dir = None
        self.move_log=None
        self.active_event = self.selected = None
        self.board = chess.Board()
        self.deadline = self.bot_at = float("inf")
        self.banner = tk.Frame(root,bg=INK)
        self.banner.pack(fill="x",padx=26,pady=(17,12))
        emblem,wordmark=self.banner_images
        tk.Label(self.banner,image=emblem,bg=INK,bd=0).pack(side="left",padx=(0,8))
        tk.Label(self.banner,image=wordmark,bg=INK,bd=0).pack(side="left")
        label(self.banner,"ШАХМАТЫ   /   АРКАДА",9,MUTED,True).pack(side="right")
        self.menu_page = None
        self.duel=None
        self.maze_active=False
        self.raid_music=None
        self.training = False
        self.retry=tk.BooleanVar(value=False)
        self.drill_job=None
        self.body = body = tk.Frame(root,bg=INK)
        body.pack(fill="both",expand=True,padx=24,pady=(0,20))
        self.side = tk.Frame(body,bg=CARD,width=265,padx=17,pady=14)
        self.side.pack(side="right",fill="y",padx=(14,0))
        self.side.pack_propagate(False)
        self.play = tk.Frame(body,bg=INK)
        self.play.pack(side="left",fill="both",expand=True)
        self.upper = label(self.play,"●   Чёрные",12,MUTED,True)
        self.upper.pack(anchor="center",pady=(1,4))
        self.surface = tk.Frame(self.play,bg=INK)
        self.surface.pack(fill="both",expand=True)
        self.canvas = tk.Canvas(self.surface,bg=INK,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.pieces=PieceSet(self.canvas)
        self.canvas.bind("<Configure>",lambda _: self.draw())
        self.premove=None
        self.canvas.bind("<Button-1>",self.click)
        self.canvas.bind("<Button-3>",self.cancel_premove)
        root.bind("<Escape>",self.cancel_premove)
        for key in ("Up","Down","Left","Right","Return","KP_Enter"):
            root.bind_all(f"<{key}>",self.navigate_menu,add="+")
        self.lower = label(self.play,"○   Белые",12,PAPER,True)
        self.lower.pack(anchor="center",pady=(4,0))
        self.nav=PartyMenu(self.banner)
        self.home()
        root.protocol("WM_DELETE_WINDOW",self.close)
        root.after(50,self.poll)

    def navigate_menu(self,event):
        widget=event.widget
        if isinstance(widget,(tk.Entry,tk.Text,tk.Menu)):
            return
        if isinstance(widget,tk.Canvas) and not isinstance(widget,(NeonCheck,VolumeSlider)) and widget is not self.canvas:
            return
        if isinstance(widget,VolumeSlider) and event.keysym in ("Left","Right"):
            return
        if isinstance(widget,NeonCheck) and event.keysym=="Return":
            return

        def controls(parent):
            for child in parent.winfo_children():
                if isinstance(child,tk.Toplevel) or not child.winfo_viewable():
                    continue
                if isinstance(child,(tk.Button,tk.Radiobutton,HomeButton,NeonCheck,VolumeSlider)):
                    if str(child.cget("state"))!="disabled":
                        yield child
                else:
                    yield from controls(child)

        scope=widget.grab_current() or widget.winfo_toplevel()
        if self.menu_page and scope is self.root:
            items=list(controls(self.menu_page))+list(controls(self.banner))
        else:
            items=list(controls(scope))
        if not items:
            return
        if event.keysym in ("Return","KP_Enter"):
            if scope is not self.root and scope is not self.arena and event.keysym=="Return":
                return
            if widget not in items:
                items[0].focus_set()
            elif isinstance(widget,NeonCheck):
                widget.toggle(event)
            elif isinstance(widget,(tk.Button,tk.Radiobutton,HomeButton)):
                widget.invoke()
            return "break"
        if widget not in items:
            items[0].focus_set()
            return "break"

        horizontal=event.keysym in ("Left","Right")
        sign=1 if event.keysym in ("Down","Right") else -1
        def center(control):
            x=control.winfo_rootx()+control.winfo_width()/2
            y=control.winfo_rooty()+control.winfo_height()/2
            return (x,y) if horizontal else (y,x)
        origin,cross=center(widget)
        candidates=[]
        for item in items:
            if item is widget:
                continue
            axis,lateral=center(item)
            distance=sign*(axis-origin)
            if distance>2:
                candidates.append((distance+2*abs(lateral-cross),item))
        if candidates:
            min(candidates,key=lambda candidate:candidate[0])[1].focus_set()
        elif len(items)>1:
            items[(items.index(widget)+sign)%len(items)].focus_set()
        return "break"

    def alert(self,title,text):
        previous=self.root.focus_get()
        card=tk.Frame(self.root,bg=CARD,padx=26,pady=19,highlightthickness=1,
                      highlightbackground="#615375")
        card.place(relx=.5,rely=.5,anchor="center")
        card.lift()
        label(card,title,17,MINT,True).pack()
        message=label(card,text,11,PAPER)
        message.configure(wraplength=max(220,min(420,self.root.winfo_width()-90)))
        message.pack(pady=(10,16))
        okay=button(card,"OK",card.destroy,True)
        okay.pack()
        def dismiss(event):
            card.destroy()
            return "break"
        for key in ("Return","KP_Enter","Escape"):
            okay.bind(f"<{key}>",dismiss)
        card.grab_set()
        okay.focus_set()
        self.root.wait_window(card)
        if previous is not None and self.root.winfo_exists() and previous.winfo_exists():
            previous.focus_set()

    def ask(self,title,text):
        return self.dialog(title,text,"Подтвердить",cancel=True)

    def prompt(self,title,text,initialvalue="",parent=None):
        return self.dialog(title,text,"OK",cancel=True,initial=initialvalue)

    def dialog(self,title,text,accept,*,cancel=False,initial=None):
        win=tk.Toplevel(self.root,bg=CARD,padx=22,pady=18)
        win.title(title)
        win.transient(self.root)
        win.resizable(False,False)
        label(win,title,16,MINT,True).pack(anchor="center",pady=(0,8))
        label(win,text).pack(anchor="center",fill="x")
        win.winfo_children()[-1].configure(wraplength=380)
        result=None
        entry=None
        if initial is not None:
            entry=tk.Entry(win,bg=LINE,fg=PAPER,insertbackground=PAPER,relief="flat",font=("Segoe UI",11))
            entry.pack(fill="x",pady=10,ipady=5)
            entry.insert(0,initial)
            entry.select_range(0,"end")
        def confirm():
            nonlocal result
            result=entry.get() if entry is not None else True
            win.destroy()
        actions=tk.Frame(win,bg=CARD)
        actions.pack(fill="x",pady=(12,0))
        okay=button(actions,accept,confirm,True)
        okay.grid(row=0,column=2 if cancel else 1,padx=4)
        actions.columnconfigure(0,weight=1)
        actions.columnconfigure(3 if cancel else 2,weight=1)
        if cancel:
            button(actions,"Отмена",win.destroy).grid(row=0,column=1,padx=4)
        win.bind("<Return>",lambda e: e.widget.invoke() if isinstance(e.widget,tk.Button) else confirm())
        win.bind("<Escape>",lambda _:win.destroy())
        win.update_idletasks()
        win.geometry("+%d+%d"%(self.root.winfo_rootx()+40,self.root.winfo_rooty()+65))
        win.grab_set()
        (entry or okay).focus_set()
        self.root.wait_window(win)
        return result

    def transition(self,page=None):
        if getattr(self,"transition_job",None) is not None:
            self.root.after_cancel(self.transition_job)
        self.transition_job=None
        if page is None or not self.motion.get():
            return
        started=time.monotonic()
        def animate():
            self.transition_job=None
            if not page.winfo_exists():
                return
            t=min(1,(time.monotonic()-started)/.25)
            remaining=1-t*t*(3-2*t)
            page.place_configure(y=round(6*remaining))
            if t<1:
                self.transition_job=self.root.after(15,animate)
        animate()

    def page(self,title):
        self.raid_music=None
        if self.drill_job is not None:
            self.root.after_cancel(self.drill_job)
            self.drill_job=None
        self.nav.screen(title)
        if self.menu_page:
            self.menu_page.destroy()
        self.menu_page=tk.Frame(self.body,bg=CARD,padx=22,pady=18)
        self.menu_page.place(relwidth=1,relheight=1)
        self.transition(self.menu_page)
        return self.menu_page

    def menu_backdrop(self,page):
        page.configure(padx=0,pady=0,bg=INK)
        glow=tk.Canvas(page,bg=INK,highlightthickness=0)
        glow.place(relwidth=1,relheight=1)

        def paint(offset):
            glow.delete("all")
            w,h=glow.winfo_width(),glow.winfo_height()
            for x in range(-h-180,w+180,180):
                for j,color in [(0,"#251b3d"),(8,"#392049"),(18,"#173639")]:
                    start=x+offset+j
                    glow.create_line(start,h,start+h,0,fill=color,width=2)

        job=None
        def animate():
            nonlocal job
            paint(int(time.monotonic()*38)%180)
            job=glow.after(40,animate)

        def cancel(_):
            if job is not None:
                glow.after_cancel(job)

        if self.motion.get():
            job=glow.after_idle(animate)
            glow.bind("<Destroy>",cancel)
        else:
            glow.bind("<Configure>",lambda _:paint(0))

    def palace_open(self):
        folder=self.config_path.parent/"practice-wins"
        bosses=[*RAIDS,*CAPTURE_NAMES,*(("primal",p) for p in CAPTURE_NAMES)]
        return self.config_path.with_name("draughts-unlocked").is_file() or all((folder/self.boss_stamp(k)).is_file() for k in bosses)

    def home(self):
        page=self.page(None)
        page.configure(padx=0,pady=0)
        self.courtyard=Courtyard(page,(self.setup,self.catalog,self.drills,self.checkers),
                                 getattr(self,"courtyard_position",.5),
                                 lambda x:setattr(self,"courtyard_position",x),self.palace_open)
        gear=button(page,"⚙",self.settings)
        gear.configure(font=("Segoe UI Symbol",20),padx=9,pady=1)
        gear.place(x=16,y=16)
        audio=tk.Frame(page,bg=CARD,padx=12,pady=9,highlightbackground="#493660",highlightthickness=1)
        audio.place(relx=1,x=-16,y=16,anchor="ne")
        def update_audio(*_):
            self.music.configure(self.music_enabled.get(),self.music_volume.get())
            toggle.configure(text="Музыка  ·  Вкл." if self.music_enabled.get() else "Музыка  ·  Выкл.",
                             fg=MINT if self.music_enabled.get() else MUTED)
            slider.set_muted(not self.music_enabled.get())
        def toggle_audio():
            self.music_enabled.set(not self.music_enabled.get())
            update_audio()
        toggle=button(audio,"Музыка  ·  Вкл." if self.music_enabled.get() else "Музыка  ·  Выкл.",toggle_audio)
        toggle.configure(fg=MINT if self.music_enabled.get() else MUTED)
        toggle.pack(fill="x")
        slider=VolumeSlider(audio,self.music_volume,update_audio,muted=not self.music_enabled.get())
        slider.pack(fill="x",pady=(6,0))

    def settings(self):
        page=self.page("Настройки")
        self.nav.add_command(label="Главное меню",command=self.home)
        self.menu_backdrop(page)
        card=tk.Frame(page,bg=CARD,padx=22,pady=16,highlightbackground="#493660",highlightthickness=1)
        card.place(relx=.5,rely=.5,relwidth=.89,anchor="center")

        label(card,"Настройки",25,PAPER,True).pack(pady=(0,9))
        section_color="#231e33"
        timing=tk.Frame(card,bg=section_color,padx=11,pady=9)
        timing.pack(fill="x")
        label(timing,"Частота случайных испытаний",11,MINT,True).pack(anchor="w",pady=(0,5))
        option_picker(timing,self.rate,RATES,6).pack(fill="x")
        label(timing,"Шахматный соперник",10,MINT,True).pack(anchor="w")
        option_picker(timing,self.algorithm,ENGINES,2).pack(fill="x")

        options=tk.Frame(card,bg=CARD)
        options.pack(fill="x",pady=(10,8))
        for col,title,rows in [
            (0,"Игра и интерфейс",[
                ("QTE при взятии",self.qte),
                ("«Лабиринт» в случайных QTE",self.circuit),
                ("Ускорение с Shift",self.sprint),
                ("Анимация фона меню",self.motion),
                ("Боссы Undertale в партии",self.undertale),
            ]),
            (1,"Варианты совместных QTE",list(zip(TRIAL_NAMES,self.variants))),
        ]:
            options.columnconfigure(col,weight=1,uniform="settings")
            group=tk.Frame(options,bg=section_color,padx=9,pady=8)
            group.grid(row=0,column=col,sticky="nsew",padx=(0,5) if col==0 else (5,0))
            label(group,title,11,MINT,True).pack(anchor="w",pady=(0,5))
            for text,var in rows:
                NeonCheck(group,text,var).pack(fill="x",pady=1)

        notes=tk.Frame(card,bg=section_color,padx=10,pady=7)
        notes.pack(fill="x")
        for hint in (
            "Ускорение с инерцией. Вдвоём: белые — WASD и левый Shift, чёрные — стрелки и правый Shift.",
            "Край арены отнимает сердце. Победа в лабиринте даёт два сердца, максимум — пять.",
        ):
            label(notes,hint,9,MUTED).pack(anchor="w")
        button(card,"Сохранить и вернуться",self.save_settings,True).pack(pady=(10,0))

    def save_settings(self):
        if not any(v.get() for v in self.variants):
            self.alert("Варианты QTE","Выберите хотя бы одно испытание.")
            return
        self.config_path.parent.mkdir(parents=True,exist_ok=True)
        self.config_path.write_text(json.dumps(dict(algorithm=self.algorithm.get(),rate=self.rate.get(),capture=self.qte.get(),maze=self.circuit.get(),motion=self.motion.get(),sprint=self.sprint.get(),undertale=self.undertale.get(),variants=[i for i,v in enumerate(self.variants) if v.get()])),encoding="utf8")
        self.home()

    def retry_toggle(self,page,command=None):
        NeonCheck(page,"Авторетрай после поражения",self.retry,command=command).pack(pady=8)

    def trial_avatar(self,key):
        if key=="draughts":
            with Image.open(Path(__file__).with_name("draughts-king.png")) as portrait_image:
                return portrait_image.copy()
        if key==PIRATE_PATTERN:
            return captain(0)
        if key==KNIGHT_PATTERN:
            return knight(0)
        primal=isinstance(key,tuple)
        piece=key[1] if primal else key
        if piece=="q":
            return chibi_queen(primal)
        if piece in CAPTURE_NAMES:
            base=portrait(piece,not primal,0)
            return primal_portrait(base,piece,False,0) if primal else base
        return None

    def fight_tiles(self,page,items,select,*,avatars=False):
        grid=tk.Frame(page,bg=CARD)
        grid.pack(fill="x",pady=5)
        columns=5
        for col in range(columns):
            grid.columnconfigure(col,weight=1,uniform="fight")
        for i,(key,name) in enumerate(items):
            tile=button(grid,name,lambda k=key,n=name:select(k,n))
            tile.configure(anchor="center",wraplength=125,padx=5,pady=5)
            if avatars:
                image=self.trial_avatar(key)
                if image is None:
                    emblem=self.banner_images[0]
                else:
                    image.thumbnail((48,48),Image.Resampling.LANCZOS)
                    emblem=ImageTk.PhotoImage(image,master=tile)
                tile.portrait=emblem
                tile.configure(image=emblem,compound="top",height=69)
            else:
                tile.configure(height=3)
            tile.grid(row=i//columns,column=i%columns,sticky="nsew",padx=4,pady=4)

    def boss_stamp(self,key):
        if key in RAIDS:
            return RAIDS[key][0]
        if key in CAPTURE_NAMES:
            return key
        if isinstance(key,tuple) and key[0]=="primal" and key[1] in CAPTURE_NAMES:
            return "primal-"+key[1]

    def unlock_draughts(self):
        marker=self.config_path.with_name("draughts-unlocked")
        marker.parent.mkdir(parents=True,exist_ok=True)
        marker.touch()

    def draughts_table(self):
        page=self.page("Шашки")
        self.nav.add_command(label="Главное меню",command=self.home)
        status=tk.StringVar(master=page)
        label(page,"Русские шашки",20,PAPER,True).pack()
        tk.Label(page,textvariable=status,bg=CARD,fg=MINT).pack()
        actions=tk.Frame(page,bg=CARD)
        actions.pack(side="bottom",pady=6)
        button(actions,"Новая партия",self.draughts_table).pack(side="left",padx=4)
        button(actions,"← Главное меню",self.home).pack(side="left",padx=4)
        DraughtsBoard(page,status).pack(fill="both",expand=True)

    def checkers(self):
        if self.config_path.with_name("draughts-unlocked").is_file():
            self.draughts_table()
            return
        if not self.palace_open():
            if self.checkers_presses>=13:
                self.checkers_queen()
                return
            self.checkers_presses+=1
            clues={11:"возможно королева что-то знает про шашки....",
                   12:"королева наверняка знает куда делись шашки",
                   13:"королева ТОЧНО знает где шашки"}
            self.alert("Шашки",clues.get(self.checkers_presses,"В игре нет шашек"))
            return
        page=self.page("Шашечный король")
        self.nav.add_command(label="Главное меню",command=self.home)
        label(page,"Шашечный король",20,PAPER,True).pack()
        field=tk.Frame(page,bg=INK)
        field.pack(fill="both",expand=True)
        button(page,"← Главное меню",self.home).pack()
        def finish(ok):
            if not ok:
                self.defeat_screen("Шашечный король",self.checkers,king=True)
                return
            self.unlock_draughts()
            result=self.page("Результат")
            label(result,"Шашечный король",24,PAPER,True).pack(pady=16)
            label(result,"Победа" if ok else "Поражение",18,MINT if ok else GOLD).pack()
            button(result,"Играть в шашки" if ok else "Играть снова",self.checkers,True).pack(pady=8)
            button(result,"← Главное меню",self.home).pack()
        DraughtsArena(field,finish,self.sprint.get())

    def capture_arena(self,parent,event,done):
        if event["piece"]!="q":
            return CaptureArena(parent,event,done)
        self.raid_music="queen"
        def finish(success):
            self.raid_music=None
            done(success)
        return CaptureArena(parent,event,finish)

    def checkers_queen(self):
        page=self.page("Праймал ферзь")
        self.nav.add_command(label="Главное меню",command=self.home)
        field=tk.Frame(page,bg=INK)
        field.pack(fill="both",expand=True)
        button(page,"← Главное меню",self.home).pack(pady=6)

        def finish(won):
            if not won:
                self.defeat_screen("Праймал ферзь",self.checkers_queen)
                return
            result=self.page("Праймал ферзь")
            self.nav.add_command(label="Главное меню",command=self.home)
            card=tk.Frame(result,bg=CARD,padx=22,pady=16)
            card.place(relx=.5,rely=.5,anchor="center")
            pose=arena.queen.poses[0]
            avatar=ImageTk.PhotoImage(pose.resize((224,224),Image.Resampling.NEAREST),master=card)
            portrait=tk.Label(card,image=avatar,bg=CARD)
            portrait.image=avatar
            portrait.pack()
            label(card,"Праймал ферзь",18,MINT,True).pack()
            text_block(card,"ты найдешь шашки на горе тел, ВСЕХ тел",14,PAPER).pack(pady=12)
            button(card,"← Главное меню",self.home).pack()
        arena=self.capture_arena(field,dict(piece="q",primal=True,white=False,checkers_queen=True,
                                      seed=random.randrange(1000000),sprint=self.sprint.get()),finish)

    def drills(self):
        page=self.page("Тренировочный зал")
        page.configure(padx=0,pady=0)
        self.nav.add_command(label="Главное меню",command=self.home)
        pieces=list(CAPTURE_NAMES.items())
        opponents=[(k,k,n) for k,n in pieces]
        opponents.extend(("primal-"+k,("primal",k),"Праймал "+n.lower()) for k,n in pieces)
        opponents.extend([("pirate",PIRATE_PATTERN,PIRATE_TITLE),("knight",KNIGHT_PATTERN,KNIGHT_TITLE)])
        controls=tk.Frame(page,bg=CARD)
        controls.pack(side="bottom",fill="x")
        button(controls,"← Во двор",self.home).pack(side="left")
        button(controls,"Испытания QTE",self.trial_list).pack(side="right")
        label(controls,"WASD / стрелки · ходить     E / Enter · взаимодействовать",10,MUTED).pack(pady=7)
        TrainingHall(page,opponents,self.run_drill,self.home,
                     getattr(self,"hall_x",.14),lambda x:setattr(self,"hall_x",x))

    def trial_list(self):
        page=self.page("Практика")
        self.nav.add_command(label="Главное меню",command=self.home)
        label(page,"Практика QTE",24,PAPER,True).pack(anchor="center")
        text_block(page,"Стрелки или WASD · Shift для ускорения",11,MINT).pack(anchor="center",pady=8)
        trials=[*enumerate(WAVE_NAMES),("maze","Лабиринт")]
        self.fight_tiles(page,trials,self.run_drill,avatars=True)
        self.retry_toggle(page)
        button(page,"← Главное меню",self.home).pack(anchor="center",pady=14)

    def run_drill(self,key,name,from_catalog=False):
        back=self.catalog if from_catalog else self.drills
        page=self.page("Бой" if from_catalog else "Практика")
        self.nav.add_command(label="Выбор боя" if from_catalog else "Практика",command=back)
        primal=isinstance(key,tuple) and key[0]=="primal"
        if not primal and key not in CAPTURE_NAMES and key not in (4,5,PIRATE_PATTERN,KNIGHT_PATTERN):
            label(page,name,20,PAPER,True).pack(anchor="center")
        field=tk.Frame(page,bg=INK)
        field.pack(fill="both",expand=True,pady=8)
        button(page,"← К выбору боя" if from_catalog else "← К списку испытаний",back).pack(anchor="center")
        if key=="draughts":
            DraughtsArena(field,lambda ok:self.drill_result(key,name,ok),self.sprint.get())
            return
        if primal or key in CAPTURE_NAMES:
            self.capture_arena(field,dict(piece=key[1] if primal else key,primal=primal,white=random.choice((False,True)),seed=random.randrange(1000000),
                                    sprint=self.sprint.get()),lambda ok:self.drill_result(key,name,ok))
            return
        if key in (0,1):
            Arena(field,dict(kind="arena",boss=key,sprint=self.sprint.get(),seed=random.randrange(1000000)),
                  lambda ok:self.drill_result(key,name,ok))
            return
        view=DuelView(field,"practice")
        view.sprint=self.sprint.get()
        view.buffer_turns=key=="maze"
        if key in RAIDS:
            self.raid_music,raid_type=RAIDS[key]
            model=raid_type(random.randrange(1000000),practice=True)
        elif key=="maze":
            model=Circuit(versus_bot=True)
        else:
            model=Survival(random.randrange(1000000),True,practice=True)
            model.pattern=key
        previous=time.monotonic()
        def tick():
            nonlocal previous
            self.drill_job=None
            now=time.monotonic()
            dt=now-previous
            directions=((0,0),view.direction(True))
            outcome=(model.step(min(.055,dt),directions,clock_dt=dt) if isinstance(model,Survival)
                     else model.step(min(.055,dt),directions))
            previous=now
            if key=="maze" and outcome:
                self.drill_result(key,name,model.scores[1]>model.scores[0],scores=model.scores)
            elif key!="maze" and (1 in outcome or model.complete or (key<4 and model.elapsed>=15)):
                self.drill_result(key,name,1 not in outcome,from_catalog)
            else:
                view.paint(model.snapshot())
                self.drill_job=self.root.after(frame_delay(now),tick)
        self.drill_job=self.root.after(16,tick)

    def defeat_screen(self,name,restart,*,king=False,practice=False,back=None,scores=None):
        page=self.page("Результат")
        self.nav.add_command(label="Главное меню",command=self.home)
        card=tk.Frame(page,bg=CARD)
        card.place(relx=.5,rely=.5,anchor="center")
        label(card,name,15,MUTED,True).pack()
        filename="defeat-king.png" if king else "defeat-chess.png"
        with Image.open(Path(__file__).with_name(filename)) as image:
            image.thumbnail((460,185),Image.Resampling.LANCZOS)
            emblem=ImageTk.PhotoImage(image,master=card)
        art=tk.Label(card,image=emblem,bg=CARD,bd=0)
        art.image=emblem
        art.pack(pady=(6,16))
        if scores is not None:
            label(card,f"Белые  {scores[1]}  ·  {scores[0]}  Чёрные",14,PAPER,True).pack()
        again=button(card,"Играть снова",restart,True)
        again.configure(font=("Segoe UI",16,"bold"),padx=42,pady=11)
        again.pack()
        if practice:
            def toggle():
                if self.drill_job is not None:
                    self.root.after_cancel(self.drill_job)
                    self.drill_job=None
                if self.retry.get():
                    self.drill_job=self.root.after(1000,restart)
            self.retry_toggle(card,toggle)
            toggle()
        if back:
            button(card,"← К списку",back).pack(pady=4)
        button(page,"← Главное меню",self.home).place(relx=0,rely=1,anchor="sw")
        again.focus_set()

    def drill_result(self,key,name,success,from_catalog=False,scores=None):
        if success and key=="draughts":self.unlock_draughts()
        if success and not from_catalog and (stamp:=self.boss_stamp(key)):
            folder=self.config_path.parent/"practice-wins"
            folder.mkdir(parents=True,exist_ok=True)
            (folder/stamp).touch()
        back=self.catalog if from_catalog else self.drills
        if not success and (scores is None or scores[0]!=scores[1]):
            self.defeat_screen(name,lambda:self.run_drill(key,name,from_catalog),
                               king=key=="draughts",practice=True,back=back,scores=scores)
            return
        page=self.page("Результат")
        self.nav.add_command(label="Выбор боя" if from_catalog else "Практика",command=back)
        card=tk.Frame(page,bg="#26213b",padx=36,pady=28,highlightthickness=1,
                      highlightbackground="#493660")
        card.place(relx=.5,rely=.5,anchor="center")
        label(card,name,28,PAPER,True).pack(pady=(0,8))
        if scores is not None:
            label(card,f"Белые  {scores[1]}  ·  {scores[0]}  Чёрные",14,PAPER,True).pack()
        status=text_block(card,"Победа" if success else "Поражение",14,MINT if success else GOLD)
        status.pack(anchor="center",pady=10)
        restart=lambda:self.run_drill(key,name,from_catalog)
        button(card,"Играть снова",restart,True).pack(fill="x",pady=(4,8))
        def toggle():
            if self.drill_job is not None:
                self.root.after_cancel(self.drill_job)
                self.drill_job=None
            tied=scores is not None and scores[0]==scores[1]
            automatic=not success and not tied and self.retry.get()
            status.configure(text="Ничья" if tied else "Победа" if success else "Поражение · повтор через секунду" if automatic else "Поражение")
            if automatic:
                self.drill_job=self.root.after(1000,restart)
        self.retry_toggle(card,toggle)
        button(card,"← К выбору боя" if from_catalog else "← К списку испытаний",back).pack(fill="x")
        toggle()

    def catalog(self, note=""):
        page=self.page("Выбор боя")
        self.nav.add_command(label="Главное меню",command=self.home)
        self.nav.add_command(label="Новая партия",command=self.setup)
        self.nav.add_command(label="Сменить сборку Undertale…" if self.external_path else
                             "Подключить Undertale Boss Fight…",command=self.pick_external)
        label(page,"Выбрать бой",24,PAPER,True).pack(anchor="center")
        if note:
            text_block(page,note,12,GOLD).pack(anchor="center")
        groups=[("Undertale Boss Fight",GUEST_DUELS)]
        for heading,items in groups:
            label(page,heading,12,MINT,True).pack(anchor="center",pady=(6,3))
            self.fight_tiles(page,[(key,name) for name,key in items],self.practice)
        button(page,"← Главное меню",self.home).pack(anchor="center",pady=14)

    def practice(self,key,name):
        if key in RAIDS:
            self.run_drill(key,name,from_catalog=True)
            return
        self.catalog_trial=(key,name)
        page=self.page("Бой")
        self.nav.add_command(label="Выбор боя",command=self.leave_catalog_fight)
        if isinstance(key,int):
            self.arena=Arena(page,dict(kind="arena",boss=key,sprint=self.sprint.get(),seed=random.randrange(1000000)),self.practice_done)
            return
        project=self.external_path or self.encounter_path
        try:
            if not (project/"build/classes/java/main/Main.class").is_file():
                raise OSError("Сначала подключите сборку Undertale Boss Fight в настройках партии.")
            self.proc,self.encounter_dir=launch(self.java(),project,0,key)
            self.training=True
            label(page,name,24,PAPER,True).pack(anchor="center")
            label(page,"Бой открыт в отдельном окне.",12,MINT).pack(anchor="center")
        except OSError as exc:
            self.catalog(str(exc))

    def leave_catalog_fight(self):
        self.stop_encounter()
        self.proc=None
        self.training=False
        self.clear_event()
        self.catalog()

    def practice_done(self,success):
        self.training=False
        self.clear_event()
        if success:self.catalog("Победа")
        else:
            key,name=self.catalog_trial
            self.defeat_screen(name,lambda:self.practice(key,name),back=self.catalog)

    def clean(self):
        for child in self.side.winfo_children():
            child.destroy()

    def section(self,text):
        label(self.side,text,9,MUTED,True).pack(anchor="center",pady=(6,3))

    def setup(self):
        self.nav.screen("Новая партия")
        self.nav.add_command(label="Главное меню",command=self.home)
        if self.menu_page:
            self.menu_page.destroy()
            self.menu_page=None
            self.transition()
        self.clean()
        button(self.side,"← Главное меню",self.home).pack(side="bottom",fill="x",pady=2)
        label(self.side,"Новая партия",20,PAPER,True).pack(anchor="center")
        self.section("РЕЖИМ ИГРЫ")
        for name in MODES:
            menu_focus(tk.Radiobutton(self.side,text=name,variable=self.mode,value=name,command=self.setup,indicatoron=False,
                           bg=LINE,fg=PAPER,selectcolor="#68316e",activebackground="#4f4167",
                           activeforeground=PAPER,relief="flat",bd=0,anchor="center",padx=10,pady=2,
                           cursor="hand2",font=("Segoe UI",10),highlightthickness=2,
                           highlightbackground=CARD,highlightcolor=MINT)).pack(fill="x",pady=1)
        if self.mode.get()==MODES[0]:
            sunfish=self.algorithm.get()=="Sunfish"
            self.section("СЛОЖНОСТЬ · SUNFISH" if sunfish else "СЛОЖНОСТЬ · STOCKFISH 19")
            option_picker(self.side,self.level,LEVELS,2, {name:f"{name} · {depth}" for name,depth in SUNFISH_DEPTHS.items()} if sunfish else None).pack(fill="x")
        self.section("ЧАСТОТА БОЁВ")
        option_picker(self.side,self.rate,RATES,3).pack(fill="x")
        NeonCheck(self.side,"QTE при взятии",self.qte).pack(fill="x",pady=(6,3))
        button(self.side,"Начать партию   →",self.start,True).pack(side="bottom",fill="x")
        self.draw()

    def pick_external(self):
        if self.external_path and self.ask("Арены","Переключиться на встроенные арены?"):
            self.external_path = None
        else:
            folder = filedialog.askdirectory(title="Папка собранного undertale-boss-fight (gradlew classes)")
            if not folder: return
            path = Path(folder)
            if not (path/"build/classes/java/main/Main.class").is_file() or not self.java():
                self.alert("Undertale Boss Fight","Нужны Java в PATH и папка проекта после gradlew.bat classes. Подробности в README.")
                return
            self.external_path = path
        self.catalog()

    @staticmethod
    def java():
        home = Path(os.environ.get("JAVA_HOME","."))/"bin/javaw.exe"
        return str(home) if home.is_file() else shutil.which("javaw") or shutil.which("java") or str(Path(os.environ["APPDATA"])/"PrismLauncher/java/java-runtime-delta/bin/javaw.exe")

    def start(self):
        self.nav.screen("Подключение")
        self.role = ["bot","local","host","guest"][MODES.index(self.mode.get())]
        if self.role in ("host","guest"):
            address = None
            if self.role == "guest":
                address = self.prompt("Вход по LAN","IPv4-адрес создателя стола:",parent=self.root)
                if not address or not address.strip():
                    self.role = None
                    self.setup()
                    return
                address = address.strip()
            self.link = Link()
            self.link.start(address)
            self.clean()
            label(self.side,"Сетевой стол",19,PAPER,True).pack(anchor="center")
            self.info = label(self.side,"Подключение…",11,MINT)
            self.info.configure(wraplength=225)
            self.info.pack(anchor="center",pady=12)
            button(self.side,"Отмена",self.reset).pack(side="bottom",fill="x")
        else:
            self.begin(bool(self.external_path))

    def begin(self,external,peer_undertale=True):
        limit=BOT_LOSS_LIMITS[self.level.get()] if self.role=="bot" else None
        self.game = Match(RATES[self.rate.get()],self.qte.get(),external,bot_loss_limit=limit,undertale=self.undertale.get() and peer_undertale)
        self.schedule()
        self.publish()

    def schedule(self):
        lo,hi = self.game.interval
        self.deadline = time.monotonic()+random.uniform(lo,hi) if hi else float("inf")

    def mine(self):
        return self.role == "local" or self.board.turn == (self.role != "guest")

    def publish(self):
        if self.game.event:
            event=self.game.event
            event["sprint"]=self.sprint.get()
            if event["kind"] in ("duel","arena") and "pattern" not in event:
                event["pattern"]=random.Random(event["seed"]).choice([i for i,v in enumerate(self.variants) if v.get()] or [0])
        state = self.game.state()
        if self.role == "host":
            self.link.outbox.put(dict(type="state",data=state))
        self.show(state)

    def show_history(self,history,top_line):
        frame=tk.Frame(self.side,bg="#26213b",padx=6,pady=5)
        frame.pack(fill="x")
        if not history:
            label(frame,"Пока ходов нет",10,MUTED).pack()
            self.move_log=None
            return
        font=("Consolas",9)
        columns="{:>4}  {:<8} {}"
        tk.Label(frame,text=columns.format("№","Белые","Чёрные"),bg="#26213b",
                 fg=MUTED,font=font,anchor="w",padx=3).pack(fill="x")
        rows=[]
        for i in range(0,len(history),2):
            white=history[i].split(".",1)[-1]
            black=history[i+1] if i+1<len(history) else ""
            rows.append(columns.format(i//2+1,white,black))
        visible=min(4,len(rows))
        log=tk.Text(frame,height=visible,width=24,wrap="none",font=font,fg=PAPER,
                    bg="#26213b",borderwidth=0,highlightthickness=0,padx=3,pady=0)
        if len(rows)>visible:
            scroll=tk.Scrollbar(frame,orient="vertical",command=log.yview)
            scroll.pack(side="right",fill="y")
            log.configure(yscrollcommand=scroll.set)
        log.pack(side="left",fill="both",expand=True)
        log.insert("1.0","\n".join(rows))
        log.configure(state="disabled")
        if top_line is None:
            log.see("end-1c")
        else:
            log.yview(top_line)
        self.move_log=log

    def show(self,state):
        if self.state and (self.state.get("event") or {}).get("kind")=="maze" and not state["event"]:
            toast=label(self.body,state["notice"],15,MINT,True)
            toast.configure(bg=CARD,padx=22,pady=14)
            toast.place(relx=.5,rely=.13,anchor="center")
            toast.after(3200,toast.destroy)
        if not self.state or self.state.get("event")!=state.get("event"):
            self.transition()
        top_line=None
        if self.state and self.move_log is not None and self.move_log.winfo_exists():
            if self.move_log.yview()[1]<.999:
                top_line=self.move_log.index("@0,0")
        old_hp = self.state["hp"] if self.state else None
        self.state = state
        self.board = chess.Board(state["fen"])
        self.nav.screen("Партия")
        sender=self.board.turn if self.role=="local" else self.role!="guest"
        for kind,title in [("energy","Предложить бой за энергию"),("undo","Попросить вернуть свой ход"),("draw","Предложить ничью"),("resign","Сдаться")]:
            enabled=not state["result"] and not state["event"]
            if kind=="undo":
                enabled=enabled and len(state["history"]) >= (2 if self.board.turn==sender else 1)
            self.nav.add_command(label=title,state="normal" if enabled else "disabled",
                                 command=lambda k=kind:self.table_action(k))
        self.nav.add_separator()
        self.nav.add_command(label="Главное меню",command=self.leave)
        self.selected = None
        self.clean()
        label(self.side,self.mode.get(),10,MINT,True).pack(anchor="center")
        title = state["result"] or ("Ход белых" if self.board.turn else "Ход чёрных")
        label(self.side,title,19,PAPER,True).pack(anchor="center")
        if state["notice"]:
            text_block(self.side,state["notice"],9,MINT,width=195).pack(anchor="center")
        if self.board.is_check(): label(self.side,"Шах",12,GOLD,True).pack(anchor="center")
        self.section("СЕРДЦА")
        for side,name in [(1,"Белые"),(0,"Чёрные")]:
            hp = state["hp"][side]
            hearts(self.side,name,hp)
        self.section("ИСТОРИЯ ХОДОВ")
        self.show_history(state["history"],top_line)
        self.section("ПАРАМЕТРЫ СТОЛА")
        lo,hi = state["interval"]
        label(self.side,("Бой каждые %s–%s с" % (lo,hi)) if hi else "Бои выключены",10,MUTED).pack(anchor="center")
        label(self.side,"QTE "+("включены" if state["qte"] else "выключены"),10,MUTED).pack(anchor="center")
        if hi:
            label(self.side,"Арены: "+("Undertale" if state["external"] else "встроенные"),10,MUTED).pack(anchor="center")
        sender = not self.board.turn if self.role=="local" else self.role!="guest"
        if not state["result"] and not state["event"] and sender!=self.board.turn and state["charges"][sender]:
            ready=time.monotonic()+state["delay"][sender]
            def challenge():
                if time.monotonic()<ready:
                    self.alert("Перерыв",f"До вызова: {int(ready-time.monotonic())+1} с")
                elif self.role=="guest":
                    self.link.outbox.put(dict(type="throw",fen=state["fen"]))
                elif self.game.throw(sender):
                    self.publish()
            button(self.side,"Бросить QTE · %d/3"%state["charges"][sender],challenge).pack(fill="x")
        if state["claim"] and self.mine():
            button(self.side,"Потребовать ничью",self.claim).pack(fill="x",pady=4)
        if old_hp and any(after < before for before,after in zip(old_hp,state["hp"])):
            label(self.side,"Промах · −1 энергия",11,GOLD,True).pack(anchor="center",pady=8)
        button(self.side,"Вернуться в меню",self.leave).pack(side="bottom",fill="x")
        self.upper.configure(text="○   Белые" if self.role=="guest" else "●   Чёрные")
        self.lower.configure(text="●   Чёрные" if self.role=="guest" else "○   Белые")
        self.draw()
        event = state["event"]
        if not event or state["result"]:
            self.clear_event()
        elif self.active_event != event["id"]:
            self.clear_event()
            self.active_event = event["id"]
            if event["kind"] in ("surrender_prompt","recovery","queen_laugh"):
                self.show_recovery(event)
            elif event["kind"]=="offer":
                frame=tk.Frame(self.surface,bg=CARD,padx=16,pady=15)
                self.arena=frame
                frame.place(relx=.5,rely=.5,anchor="center")
                who="Белые" if event["sender"] else "Чёрные"
                text=" предлагают ничью" if event["action"]=="draw" else " просят вернуть свой ход"
                if event["action"]=="energy": text=" предлагают бой за энергию"
                label(frame,who+text,14,MINT,True).pack()
                if self.role=="local" or (self.role=="host" and not event["sender"]) or (self.role=="guest" and event["sender"]):
                    for ok,title in [(True,"Принять"),(False,"Отклонить")]:
                        button(frame,title,lambda v=ok:self.answer_offer(v),ok).pack(side="left",padx=4,pady=8)
                else:
                    label(frame,"Ожидание ответа соперника",11).pack()
            elif event["kind"] in ("survival","duel","arena","maze"):
                self.arena=DuelView(self.surface,self.role)
                self.maze_active=event["kind"]=="maze"
                self.arena.buffer_turns=self.maze_active
                self.remote_turn=None
                if event.get("pattern") in RAIDS:
                    self.raid_music,raid_type=RAIDS[event["pattern"]]
                    self.duel=raid_type(event["seed"])
                elif self.maze_active:
                    self.duel=Circuit(versus_bot=self.role=="bot")
                else:
                    self.duel=Survival(event["seed"],event["kind"]!="survival")
                    if "pattern" in event:self.duel.pattern=event["pattern"]
                self.remote_dir=(0,0,0)
                self.arena.sprint=event.get("sprint",True)
                self.duel_ready=self.role!="host"
                self.duel_time=time.monotonic()
                self.last_dir=None
                if self.role=="guest":
                    self.link.outbox.put(dict(type="duel_ready",id=event["id"]))
                self.arena.paint(self.duel.snapshot())
            elif self.mine() or (self.role=="bot" and event["kind"]=="mate"):
                if event.get("primal"):
                    self.arena=self.capture_arena(self.surface,event,self.finish)
                elif event["kind"] in ("external","mate"):
                    self.launch_external()
                elif event["kind"]=="capture_boss":
                    self.arena=self.capture_arena(self.surface,event,self.finish)
                else:
                    self.arena = Arena(self.surface,event,self.finish)
            else:
                self.wait_overlay("Соперник проходит испытание за взятие" if event["kind"]=="qte" else "Соперник проходит испытание")
        self.bot_at = time.monotonic()+.85
        if self.premove:
            move,ply=self.premove
            current=self.board.ply()
            if state["result"] or current not in (ply,ply+1):
                self.cancel_premove()
            elif self.mine() and not state["event"]:
                self.cancel_premove()
                if current==ply+1 and self.board.is_legal(move):
                    self.send_move(move)

    def cancel_premove(self,event=None):
        self.premove=None
        self.selected=None
        self.draw()

    def show_recovery(self,event):
        side=event["side"]
        ident=event["id"]
        def respond(ok):
            if self.active_event!=ident:return
            if self.role=="guest":
                self.link.outbox.put(dict(type="recovery",id=ident,ok=ok))
            elif self.game.recovery(side,ident,ok):
                self.schedule()
                self.publish()
        if event["kind"]=="queen_laugh":
            view=self.arena=tk.Canvas(self.surface,bg=INK,highlightthickness=0)
            view.place(relwidth=1,relheight=1)
            play_laugh(view,QueenScene(not side),lambda:respond(True) if self.role!="guest" else None)
            return
        if self.role!="local" and side!=(self.role!="guest"):
            self.wait_overlay("Соперник решает судьбу партии")
            return
        if event["kind"]=="surrender_prompt":
            panel=self.arena=tk.Toplevel(self.root,bg=CARD,padx=24,pady=18)
            panel.withdraw()
            panel.transient(self.root)
            panel.title("Последнее сердце")
            panel.resizable(False,False)
            label(panel,"УЖЕ СДАЕШЬСЯ?!",20,PAPER,True).pack()
            label(panel,"Белые" if side else "Чёрные",11,MINT).pack()
            actions=tk.Frame(panel,bg=CARD)
            actions.pack(pady=(12,0))
            def choose(surrender):
                yes.configure(state="disabled")
                no.configure(state="disabled")
                respond(surrender)
            yes=button(actions,"Да",lambda:choose(True))
            no=button(actions,"Нет",lambda:choose(False),True)
            yes.pack(side="left",padx=8)
            no.pack(side="left",padx=8)
            panel.protocol("WM_DELETE_WINDOW",lambda:no.invoke())
            panel.update_idletasks()
            x=self.root.winfo_rootx()+(self.root.winfo_width()-panel.winfo_reqwidth())//2
            y=self.root.winfo_rooty()+(self.root.winfo_height()-panel.winfo_reqheight())//2
            panel.geometry(f"{x:+d}{y:+d}")
            panel.deiconify()
            panel.lift()
            panel.grab_set()
            no.focus_set()
            return
        trial=event["trials"][event["index"]]
        model=(RAIDS[trial][1](event["seed"],practice=True) if trial in RAIDS else Survival(event["seed"],True,practice=True))
        if isinstance(model,Survival):model.pattern=trial
        if trial in RAIDS:self.raid_music=RAIDS[trial][0]
        view=self.arena=DuelView(self.surface,"practice")
        view.sprint=event.get("sprint",True)
        previous=time.monotonic()
        def tick():
            nonlocal previous
            if self.active_event!=ident:return
            now=time.monotonic()
            dt=min(.055,now-previous)
            previous=now
            dead=model.step(dt,((0,0),view.direction(True)))
            if 1 in dead or model.complete or (trial<4 and model.elapsed>=15):
                respond(1 not in dead)
                return
            view.paint(model.snapshot())
            view.create_text(10,10,anchor="nw",text=f"Возвращение · {event['index']+1}/3",fill=MINT)
            view.after(frame_delay(now),tick)
        view.after(16,tick)

    def send_move(self,move):
        if self.role=="guest":
            self.link.outbox.put(dict(type="move",uci=move.uci(),fen=self.state["fen"]))
        elif self.game.move(move.uci()):
            self.publish()

    def table_action(self,kind):
        state=self.state
        if not state or state["result"] or state["event"]: return
        sender=self.board.turn if self.role=="local" else self.role!="guest"
        if kind=="resign" and not self.ask("Сдаться?","Засчитать победу сопернику?"): return
        if self.state is not state: return
        if self.role=="guest":
            self.link.outbox.put(dict(type="action",kind=kind,fen=state["fen"]))
        elif self.game.action(sender,kind):
            self.search=None
            self.publish()

    def answer_offer(self,accepted):
        event=self.state["event"]
        if self.role=="guest":
            self.link.outbox.put(dict(type="reply",id=event["id"],ok=accepted))
        elif self.game.reply(not event["sender"],event["id"],accepted):
            self.search=None
            self.schedule()
            self.publish()

    def wait_overlay(self,text):
        self.arena = tk.Label(self.surface,text=text,font=("Segoe UI",15,"bold"),bg=CARD,fg=MINT,pady=22)
        self.arena.place(relx=.5,rely=.5,relwidth=1,anchor="center")

    def launch_external(self):
        try:
            self.proc,self.encounter_dir = launch(self.java(),self.external_path or self.encounter_path,self.state["event"]["seed"])
            self.wait_overlay("Идёт бой в отдельном окне")
        except (OSError,TypeError) as exc:
            self.alert("Запуск боя",str(exc))
            self.root.after_idle(lambda: self.finish(self.state["event"]["kind"]!="mate") if self.active_event else None)

    def clear_event(self):
        self.duel=None
        self.maze_active=False
        self.raid_music=None
        if self.arena:
            self.arena.destroy()
            self.arena = None
        self.active_event = None

    def claim(self):
        if self.role == "guest":
            self.link.outbox.put(dict(type="claim",fen=self.state["fen"]))
        elif self.game.claim():
            self.publish()

    def finish(self,success):
        ident = self.active_event
        if ident is None: return
        self.clear_event()
        if self.role=="guest":
            self.link.outbox.put(dict(type="finish",id=ident,ok=success))
        elif self.game.finish(ident,success):
            self.schedule()
            self.publish()

    def square(self,col,row):
        if self.role=="guest":
            return chess.square(7-col,row)
        return chess.square(col,7-row)

    def highlighted_moves(self):
        if self.selected is None:
            return set()
        board=self.board
        if not self.mine():
            board=board.copy(stack=False)
            board.turn=self.role!="guest"
            board.ep_square=None
        return {move.to_square for move in board.generate_legal_moves(
            from_mask=chess.BB_SQUARES[self.selected])}

    def draw(self):
        c = self.canvas
        w,h = c.winfo_width(),c.winfo_height()
        cell = max(1,min((w-30)//8,(h-25)//8))
        x0,y0 = (w-cell*8)//2+5,(h-cell*8)//2-5
        self.geometry = x0,y0,cell
        c.delete("all")
        last = self.state["last"] if self.state else ""
        legal = self.highlighted_moves()
        for row in range(8):
            for col in range(8):
                sq = self.square(col,row)
                x,y = x0+col*cell,y0+row*cell
                light = (row+col)%2==0
                color = "#b4abc9" if light else "#62577f"
                if last and chess.square_name(sq) in (last[:2],last[2:4]):
                    color = "#d9d89d" if light else "#a4b982"
                if self.premove and sq in (self.premove[0].from_square,self.premove[0].to_square):color="#aa65c7"
                if sq==self.selected: color=GOLD
                c.create_rectangle(x,y,x+cell,y+cell,fill=color,outline="")
                p = self.board.piece_at(sq)
                if p:
                    self.pieces.draw(x,y,cell,p)
                if sq in legal:
                    radius = cell*(.43 if p else .095)
                    cx,cy=x+cell/2,y+cell/2
                    c.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,outline="#315b4b",width=3,fill="" if p else "#315b4b")
                if row==7: c.create_text(x+cell/2,y+cell+10,text=chess.FILE_NAMES[chess.square_file(sq)],fill=MUTED)
                if col==0: c.create_text(x-10,y+cell/2,text=chess.square_rank(sq)+1,fill=MUTED)

    def click(self,e):
        if not self.state or self.state["result"] or self.state["event"] : return
        x,y,cell = self.geometry
        col,row=(e.x-x)//cell,(e.y-y)//cell
        if not (0<=col<8 and 0<=row<8): return
        sq = self.square(col,row)
        if not self.mine():
            own=self.role!="guest"
            target=self.board.piece_at(sq)
            if self.selected is None or sq==self.selected:
                self.selected=sq if target and target.color==own and sq!=self.selected else None
            else:
                source=self.board.piece_at(self.selected)
                promote=None
                if source and source.piece_type==chess.PAWN and chess.square_rank(sq) in (0,7):
                    position=self.state
                    choice=self.prompt("Превращение","Выбери q, r, b или n",initialvalue="q")
                    if position is not self.state or not choice or choice.lower() not in ("q","r","b","n"):return
                    promote=chess.PIECE_SYMBOLS.index(choice.lower())
                self.premove=(chess.Move(self.selected,sq,promotion=promote),self.board.ply())
                self.selected=None
            self.draw()
            return
        moves = [m for m in self.board.legal_moves if m.from_square==self.selected and m.to_square==sq]
        if moves:
            move=moves[0]
            if move.promotion:
                choice=self.prompt("Превращение","Ферзь (q), ладья (r), слон (b) или конь (n):",initialvalue="q")
                move=next((m for m in moves if chess.piece_symbol(m.promotion)==(choice or "").strip().lower()),None)
                if not move or self.state["event"]: return
            self.send_move(move)
        else:
            piece=self.board.piece_at(sq)
            self.selected=sq if piece and piece.color==self.board.turn and sq!=self.selected else None
            self.draw()

    def network(self,kind,data):
        if kind=="listening":
            ips=socket.gethostbyname_ex(socket.gethostname())[2]
            self.info.configure(text="Ожидание друга\n\nIPv4: "+", ".join(ips)+"\nTCP "+str(PORT))
        elif kind=="connected" and self.role=="guest":
            self.link.outbox.put(dict(type="ready",external=bool(self.external_path),undertale=self.undertale.get()))
        elif kind=="message":
            typ=data.get("type")
            if self.duel and data.get("id")==self.active_event:
                if self.role=="host" and typ=="duel_ready":
                    self.duel_ready=True
                    self.duel_time=time.monotonic()
                elif self.role=="host" and typ=="direction":
                    pair=data.get("xy")
                    if isinstance(pair,list) and len(pair)==3 and all(type(x) is int and abs(x)<=1 for x in pair):
                        self.remote_dir=pair
                        if self.maze_active and any(pair[:2]):
                            self.remote_turn=pair
                elif self.role=="guest" and typ=="frame":
                    self.arena.paint(data["frame"])
            if self.role=="host":
                if typ=="recovery" and self.game and self.game.event and self.game.event["kind"]!="queen_laugh" and type(data.get("ok")) is bool and self.game.recovery(False,data.get("id"),data["ok"]):
                    self.schedule()
                    self.publish()
                elif typ=="ready" and not self.game:
                    self.begin(bool(self.external_path and data.get("external") is True),data.get("undertale") is True)
                elif typ=="action" and self.game and data.get("fen")==self.game.board.fen() and self.game.action(False,data.get("kind")):
                    self.publish()
                elif typ=="reply" and self.game and type(data.get("ok")) is bool and self.game.reply(False,data.get("id"),data["ok"]):
                    self.schedule()
                    self.publish()
                elif typ=="throw" and self.game and data.get("fen")==self.game.board.fen() and self.game.throw(False):
                    self.publish()
                elif self.game and not self.game.board.turn:
                    if typ=="move" and data.get("fen")==self.game.board.fen() and self.game.move(data.get("uci")):
                        self.publish()
                    elif typ=="claim" and data.get("fen")==self.game.board.fen() and self.game.claim():
                        self.publish()
                    elif typ=="finish" and type(data.get("ok")) is bool and self.game.finish(data.get("id"),data["ok"]):
                        self.schedule()
                        self.publish()
            elif typ=="state": self.show(data["data"])
        elif kind=="error":
            self.reset()
            self.alert("Сетевой стол",data)

    def poll(self):
        frame_start=time.monotonic()
        try:
            self.music.tick(external=self.proc is not None,raid=self.raid_music)
            while self.link:
                try: kind,data=self.link.events.get_nowait()
                except queue.Empty: break
                self.network(kind,data)
            now=time.monotonic()
            if self.proc and self.proc.poll() is not None:
                code=self.proc.returncode
                self.proc=None
                self.encounter_dir.cleanup()
                self.encounter_dir=None
                if code not in (0,10,11):
                    self.alert("Undertale Boss Fight","Процесс завершился с кодом %d. Проверьте сборку и ресурсы. Энергия сохранена." % code)
                if self.training:
                    self.practice_done(code==10)
                    return
                self.finish(code==10 if self.state["event"]["kind"]=="mate" else code not in (0,11))
            if self.role=="guest" and self.duel:
                direction=self.arena.direction(False)
                if direction!=self.last_dir:
                    self.link.outbox.put(dict(type="direction",id=self.active_event,xy=direction))
                    self.last_dir=direction
            g=self.game
            if g and not g.result:
                if self.duel:
                    if self.duel_ready:
                        if self.role=="host":
                            black=self.remote_dir
                        elif self.role=="bot":
                            black=(0,0) if self.maze_active else self.duel.bot()
                        else:
                            black=self.arena.direction(False)
                        dt=now-self.duel_time
                        if self.role=="host" and self.maze_active and self.remote_turn:
                            black=self.remote_turn
                            self.remote_turn=None
                        directions=(black,self.arena.direction(True))
                        dead=(self.duel.step(min(.075,dt),directions,clock_dt=dt) if isinstance(self.duel,Survival)
                              else self.duel.step(min(.075,dt),directions))
                        self.duel_time=now
                        timed_complete=(g.event["kind"]!="survival"
                                        and isinstance(self.duel,(Survival,PirateRaid)) and self.duel.complete)
                        if dead or timed_complete:
                            if isinstance(self.duel,Circuit): g.end_circuit(self.duel.scores)
                            else: g.end_survival(dead)
                            self.schedule()
                            self.publish()
                        else:
                            frame=self.duel.snapshot()
                            self.arena.paint(frame)
                            if self.role=="host":
                                self.link.outbox.put(dict(type="frame",id=self.active_event,frame=frame))
                elif g.event and g.event["kind"]=="offer":
                    if self.role=="bot" and now>=self.bot_at:
                        self.answer_offer(True)
                elif not g.event and now>=self.deadline:
                    g.challenge("maze" if self.circuit.get() and random.randrange(3)==0 else "external" if g.external and random.randrange(2)==0 else "arena")
                    self.publish()
                elif self.role=="bot" and not g.board.turn and now>=self.bot_at and (not g.event or g.event["kind"] in ("qte","capture_boss","external")):
                    if g.event: self.finish(random.random()<.82)
                    else:
                        if self.search is None:
                            self.search=self.worker.submit(computer_move,g.board.copy(),self.level.get(),self.algorithm.get())
                        elif self.search.done():
                            move=self.search.result()
                            self.search=None
                            if g.move(move):
                                self.publish()
        except (chess.engine.EngineError,TimeoutError,KeyError,ValueError,TypeError,IndexError,AttributeError,OSError) as exc:
            self.reset()
            self.alert("Ошибка партии",str(exc))
        finally:
            self.root.after(frame_delay(frame_start) if self.duel else 50,self.poll)

    def leave(self):
        if self.state["result"] or self.ask("Завершить партию?","Вернуться к настройкам и закрыть текущую партию?"):
            self.reset()

    def reset(self):
        self.premove=None
        self.search=None
        if self.link: self.link.close()
        self.stop_encounter()
        self.link=self.proc=self.game=self.state=self.selected=self.role=None
        self.clear_event()
        self.board=chess.Board()
        self.upper.configure(text="●   Чёрные")
        self.lower.configure(text="○   Белые")
        self.draw()
        self.home()

    def stop_encounter(self):
        if self.proc and self.proc.poll() is None: self.proc.terminate()
        if self.proc: self.proc.wait()
        if self.encounter_dir:
            self.encounter_dir.cleanup()
            self.encounter_dir=None

    def close(self):
        self.music.close()
        self.worker.shutdown(wait=False,cancel_futures=True)
        if self.link: self.link.close()
        self.stop_encounter()
        self.root.destroy()


if __name__=="__main__":
    App(tk.Tk()).root.mainloop()
