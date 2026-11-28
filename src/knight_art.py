from PIL import Image, ImageDraw


def knight(frame):
    image = Image.new("RGBA", (46, 40))
    p = ImageDraw.Draw(image)
    steel, bright, dark = "#8899ba", "#d8eaff", "#414664"
    # Cloak, overlapping pauldrons, breastplate and gilded gorget.
    p.polygon([(11,25),(31,23),(38,39),(5,39)],fill="#892b58")
    p.polygon([(13,23),(29,23),(33,31),(27,38),(16,38),(10,30)],fill=steel)
    p.polygon([(21,26),(29,24),(30,31),(22,37)],fill=dark)
    p.line([(12,26),(21,29),(30,25)],fill="#ffcc8b",width=2)
    p.polygon([(6,25),(13,23),(16,26),(14,31),(4,32)],fill=bright)
    p.polygon([(29,22),(36,23),(39,28),(32,30),(27,26)],fill=steel)
    # The plume trails the arm through the wind-up and release.
    p.polygon([(19,11),(16,6),(10,4),(4,6+frame),(7,2+frame),(13,1),(20,3),(23,10)],fill="#d95080")
    p.polygon([(12,13),(16,8),(24,7),(29,11),(30,20),(23,26),(15,23)],fill=steel)
    p.line([(13,14),(17,10),(22,9)],fill=bright,width=2)
    p.polygon([(13,15),(29,13),(29,16),(16,19)],fill="#28283e")
    p.line([(16,16),(26,14)],fill="#6feae6")
    for x in (20,23,26):
        p.line((x,19,x,21),fill=dark)
    hand=[(34,24),(35,18),(36,13),(39,28)][frame]
    p.line([(32,26),hand],fill=dark,width=5)
    p.rectangle((hand[0]-2,hand[1]-2,hand[0]+2,hand[1]+2),fill=bright)
    if frame!=3:
        x,y=hand
        p.polygon([(x,y-3),(x+1,y-12),(x+3,y-14),(x+3,y-4)],fill=bright)
        p.line((x-2,y-4,x+5,y-3),fill="#ffcc8b")
    return image


def sword():
    image=Image.new("RGBA",(27,27))
    p=ImageDraw.Draw(image)
    p.polygon([(8,11),(20,11),(26,13),(20,15),(8,15)],fill="#7486a8")
    p.line([(9,11),(20,11),(24,13)],fill="#e9f8ff")
    p.line((9,13,24,13),fill="#bde6f3")
    p.rectangle((2,12,7,14),fill="#ba795d")
    p.line((4,12,4,14),fill="#63394e")
    p.line([(6,8),(8,9),(8,17),(6,18)],fill="#ffd08a",width=2)
    p.rectangle((7,12,9,14),fill="#70ebe4")
    p.rectangle((0,12,2,14),fill="#ffcf91")
    return image
