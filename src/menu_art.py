from PIL import Image, ImageDraw


def chibi_queen(primal):
    """Draw the two queens on a 48-pixel grid for the arena cards."""
    image = Image.new("RGBA", (48, 48))
    pen = ImageDraw.Draw(image)
    ink, silver, hair = "#191625", "#d3d1de", "#f1eef6"
    accent = "#f5f2f5" if primal else "#79dedb"
    pen.polygon([(12,17),(16,12),(32,12),(38,20),(42,36),(33,33),
                 (30,40),(17,40),(15,33),(8,38)], fill=silver, outline=ink, width=2)
    pen.polygon([(14,44),(17,35),(23,32),(30,33),(36,38),(37,44)],
                fill="#3d394e", outline=ink, width=2)
    pen.line([(17,39),(24,44),(32,38)], fill=accent, width=2)
    pen.rounded_rectangle((15,17,34,34), radius=7, fill="#f8e6e1", outline=ink)
    pen.polygon([(12,24),(14,17),(22,13),(32,15),(36,24),(31,22),(28,18),
                 (22,23),(16,26)], fill=hair, outline=ink)
    for x in (20,29):
        pen.rectangle((x,25,x+2,28), fill=ink)
        pen.point((x,25), fill="white")
    pen.line((24,30,26,30), fill="#95596f")
    pen.polygon([(14,16),(12,7),(19,11),(24,4),(29,11),(36,7),
                 (34,16)], fill="#393546", outline=ink, width=2)
    pen.line((15,14,33,14), fill=accent, width=2)
    pen.point((24,10), fill=accent)
    if primal:
        pen.line((36,42,44,23), fill=ink, width=5)
        pen.line((36,40,44,22), fill=hair, width=2)
        pen.line((34,36,40,39), fill=silver, width=2)
    return image
