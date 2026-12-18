"""Dev-only: regenerates the starter emoji pack (needs Pillow). Not used on the server."""
import math, pathlib
from PIL import Image, ImageDraw, ImageFont

S, OUT = 512, 128
DIR = pathlib.Path(__file__).resolve().parent.parent / "emoji_pack"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W = (255, 255, 255, 255)

def canvas():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)

def circle(d, col):
    d.ellipse((16, 16, S - 16, S - 16), fill=col)

def thick(d, pts, w, col=W):
    d.line(pts, fill=col, width=w, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)

def text(d, s, size, col=W):
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox((0, 0), s, font=f)
    d.text(((S - (b[2] - b[0])) / 2 - b[0], (S - (b[3] - b[1])) / 2 - b[1]), s, font=f, fill=col)

def save(name, im):
    im.resize((OUT, OUT), Image.LANCZOS).save(DIR / f"{name}.png", optimize=True)

def yes():
    im, d = canvas(); circle(d, (46, 160, 67, 255)); thick(d, [(135, 270), (220, 355), (385, 165)], 52); return im
def no():
    im, d = canvas(); circle(d, (218, 54, 51, 255))
    thick(d, [(160, 160), (352, 352)], 52); thick(d, [(352, 160), (160, 352)], 52); return im
def star():
    im, d = canvas(); c, R, r = S / 2, 230, 95; pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rad = R if i % 2 == 0 else r
        pts.append((c + rad * math.cos(a), c + 20 + rad * math.sin(a)))
    d.polygon(pts, fill=(255, 193, 7, 255)); return im
def question():
    im, d = canvas(); circle(d, (47, 128, 237, 255)); text(d, "?", 360); return im
def idea():
    im, d = canvas(); d.ellipse((120, 40, 392, 312), fill=(255, 214, 10, 255))
    d.polygon([(190, 280), (322, 280), (300, 380), (212, 380)], fill=(255, 214, 10, 255))
    d.rounded_rectangle((198, 385, 314, 420), 14, fill=(120, 120, 130, 255))
    d.rounded_rectangle((218, 425, 294, 458), 14, fill=(120, 120, 130, 255)); return im
def book():
    im, d = canvas(); d.rounded_rectangle((80, 60, 432, 452), 30, fill=(47, 128, 237, 255))
    d.rounded_rectangle((120, 60, 432, 452), 30, fill=(30, 90, 190, 255))
    d.rectangle((150, 130, 392, 175), fill=W); d.rectangle((150, 215, 392, 245), fill=W)
    d.rectangle((150, 280, 330, 310), fill=W); return im
def clock():
    im, d = canvas(); d.ellipse((16, 16, S - 16, S - 16), fill=(60, 64, 80, 255))
    d.ellipse((50, 50, S - 50, S - 50), fill=W)
    thick(d, [(256, 256), (256, 130)], 28, (60, 64, 80, 255)); thick(d, [(256, 256), (350, 300)], 28, (218, 54, 51, 255)); return im
def flask():
    im, d = canvas(); d.rectangle((200, 50, 312, 220), fill=(200, 210, 225, 255))
    d.polygon([(200, 210), (312, 210), (450, 440), (62, 440)], fill=(200, 210, 225, 255))
    d.polygon([(165, 330), (347, 330), (415, 430), (97, 430)], fill=(46, 190, 110, 255))
    d.rounded_rectangle((170, 36, 342, 74), 16, fill=(120, 130, 150, 255)); return im
def op(kind):
    def f():
        im, d = canvas(); circle(d, (136, 84, 208, 255))
        if kind in ("plus", "minus"): thick(d, [(140, 256), (372, 256)], 50)
        if kind == "plus": thick(d, [(256, 140), (256, 372)], 50)
        if kind == "times":
            thick(d, [(165, 165), (347, 347)], 50); thick(d, [(347, 165), (165, 347)], 50)
        if kind == "divide":
            thick(d, [(140, 256), (372, 256)], 46)
            for y in (150, 362): d.ellipse((256 - 32, y - 32, 256 + 32, y + 32), fill=W)
        return im
    return f

ICONS = {"as_yes": yes, "as_no": no, "as_star": star, "as_question": question, "as_idea": idea,
         "as_book": book, "as_clock": clock, "as_flask": flask, "as_plus": op("plus"),
         "as_minus": op("minus"), "as_times": op("times"), "as_divide": op("divide")}

if __name__ == "__main__":
    DIR.mkdir(exist_ok=True)
    for n, f in ICONS.items():
        save(n, f())
    print("made", len(ICONS))