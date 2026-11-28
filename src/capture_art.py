from PIL import Image, ImageDraw


def portrait(piece, white, frame):
    """Draw the heraldic bust on a small pixel grid before nearest-neighbour scaling."""
    image = Image.new("RGBA", (48, 42))
    p = ImageDraw.Draw(image)
    light, steel, shade, cloth = (("#fff1ce","#bbb9c5","#656782","#368c93") if white else
                                  ("#b6bdde","#62617e","#34314e","#b54870"))
    gold, leather, face = "#edba75","#734457","#dda185"
    def plate(points, color=steel):
        p.polygon(points, fill=color, outline=shade)
    if piece=="n":
        plate([(8,39),(12,31),(20,24),(17,20),(9,26),(4,24),(4,20),(14,11),
               (16,3),(20,8),(25,3),(27,10),(32,12),(36,19),(42,36),(39,40)])
        p.polygon([(27,9),(34,12),(39,18),(36,18),(43,26),(39,25),(44,34),(37,32)],fill=cloth)
        plate([(6,19),(16,11),(25,10),(23,17),(18,18),(12,23)],light)
        p.rectangle((16,14,19,15),fill=shade)
        p.point((17,14),fill=gold)
        p.line([(7,20),(10,24),(21,22),(29,13)],fill=leather,width=2)
        for i in range(3):
            p.line([(16-i*2,28+i*4),(24,30+i*4),(32+i,22+i*4)],fill=light)
        p.rectangle((7,38,41,40),fill=shade)
    else:
        p.polygon([(12,25),(31,23),(40,38),(42,41),(4,41)],fill=cloth)
        plate([(10,28),(17,24),(29,24),(35,28),(33,38),(24,41),(12,38)],
              leather if piece=="p" else steel)
        p.line([(12,28),(23,33),(32,27)],fill=gold,width=2)
        plate([(9,27),(14,24),(17,25),(16,31),(7,33)],light)
        plate([(30,24),(36,26),(39,31),(31,30)])
        p.polygon([(15,14),(30,14),(29,23),(24,27),(18,24)],fill=face)
        p.line((17,19,20,19),fill=shade)
        p.line((25,19,28,19),fill=shade)
        if piece=="p":
            # A kettle hat, sling and a pouch of pebbles.
            plate([(12,15),(16,13),(18,8),(25,7),(29,10),(30,13),(35,15),(34,17),(11,17)],light)
            p.line((16,14,31,14),fill=steel,width=2)
            p.line([(14,29),(27,38),(31,38)],fill="#ce9371",width=2)
            y=25-frame%3
            p.line([(34,29),(38,y),(42,y-4),(40,y+2),(36,29)],fill=gold)
            p.rectangle((39,y-5,42,y-3),fill=light)
        elif piece=="b":
            plate([(13,17),(16,11),(23,1),(28,9),(32,17)],light)
            p.line([(23,3),(22,12),(16,16)],fill=steel,width=2)
            plate([(13,17),(31,16),(29,23),(23,27),(17,23)])
            p.line([(16,18),(22,19),(28,17)],fill=shade,width=2)
            p.line([(34,38),(39,10)],fill=gold,width=2)
            p.polygon([(37,11),(40,4),(42,10),(39,14)],fill=light)
        elif piece=="r":
            plate([(12,8),(16,8),(16,12),(20,12),(20,7),(25,7),(25,12),
                   (29,12),(29,8),(33,8),(32,17),(29,24),(23,27),(15,23)],light)
            p.rectangle((16,17,29,20),fill=shade)
            p.rectangle((22,16,24,22),fill=steel)
            plate([(27,27),(39,26),(41,35),(33,41),(27,37)],cloth)
            p.line((29,31,38,30),fill=gold,width=2)
        else:
            p.polygon([(15,12),(29,12),(32,18),(31,28),(27,25),(28,17),(17,17),(17,26),(13,28)],fill=leather)
            plate([(13,8),(18,12),(22,4),(26,12),(32,7),(30,16),(15,16)],gold)
            p.rectangle((21,12,24,15),fill=cloth)
            plate([(16,29),(23,32),(30,28),(28,37),(23,40),(17,36)],light)
            x=39-frame%2
            plate([(x-2,28),(x,7),(x+3,3),(x+2,24),(x,29)],light)
            p.line((x-5,27,x+4,28),fill=gold,width=2)
            p.line((x-1,29,x-2,35),fill=leather,width=2)
    return image
