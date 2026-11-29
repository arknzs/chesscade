"""Player markers shared by all Chesscade arenas."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageTk


@lru_cache(maxsize=2)
def king_sprite(white):
    with Image.open(Path(__file__).with_name("player-kings.png")) as sheet:
        left=0 if white else sheet.width//2
        return sheet.crop((left,0,left+sheet.width//2,sheet.height))


def draw_king(canvas,x,y,height,white):
    height=max(12,round(height))
    key=(height,bool(white))
    cache=getattr(canvas,"king_markers",None)
    if cache is None:
        cache=canvas.king_markers={}
    if key not in cache:
        if len(cache)>=8:
            cache.clear()
        sprite=king_sprite(bool(white))
        size=(round(height*sprite.width/sprite.height),height)
        cache[key]=ImageTk.PhotoImage(sprite.resize(size,Image.Resampling.LANCZOS),master=canvas)
    canvas.create_image(x,y,image=cache[key],tags=("player_king",))
