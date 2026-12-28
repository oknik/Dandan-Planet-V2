import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw


def _star_pts(
    cx: float, cy: float, r_out: float, r_in: float, n: int = 5, rot: float = -math.pi / 2
) -> List[Tuple[float, float]]:
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def render_cartoon_card(entag: str, out_dir: Path, *, bundled: bool = False) -> Path:
    """Render a crisp, colorful 360x360 cartoon illustration card for all 100 categories."""
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_tag = entag.replace(" ", "_")
    out_path = out_dir / (safe_tag + (".jpg" if bundled else ".png"))
    if out_path.exists():
        return out_path

    S = 600
    img = Image.new("RGBA", (S, S), (245, 250, 255, 255))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([16, 16, S - 16, S - 16], radius=48, fill=(255, 252, 240, 255), outline=(186, 224, 230, 255), width=10)
    d.ellipse([90, 90, S - 90, S - 90], fill=(235, 248, 252, 255))

    O = (62, 52, 46, 255)
    OW = 8

    if entag == "fish":
        d.ellipse([70, 70, S - 70, S - 70], fill=(214, 243, 255, 255))
        d.polygon([(390, 300), (510, 200), (490, 300), (510, 400)], fill=(255, 132, 62, 255), outline=O, width=OW)
        d.polygon([(250, 210), (310, 145), (345, 215)], fill=(255, 132, 62, 255), outline=O, width=OW)
        d.ellipse([110, 195, 415, 405], fill=(255, 168, 52, 255), outline=O, width=OW)
        d.arc([195, 202, 255, 398], 275, 85, fill=(255, 242, 210, 255), width=18)
        d.arc([285, 212, 335, 388], 275, 85, fill=(255, 242, 210, 255), width=14)
        d.ellipse([155, 255, 205, 305], fill=(255, 255, 255, 255), outline=O, width=6)
        d.ellipse([168, 268, 190, 290], fill=O)
        d.arc([135, 305, 185, 345], 10, 150, fill=O, width=6)
    elif entag == "sun":
        for i in range(12):
            a = i * 2 * math.pi / 12
            p1 = (300 + 225 * math.cos(a), 300 + 225 * math.sin(a))
            p2 = (300 + 150 * math.cos(a - 0.16), 300 + 150 * math.sin(a - 0.16))
            p3 = (300 + 150 * math.cos(a + 0.16), 300 + 150 * math.sin(a + 0.16))
            d.polygon([p1, p2, p3], fill=(255, 180, 40, 255), outline=O, width=6)
        d.ellipse([165, 165, 435, 435], fill=(255, 220, 65, 255), outline=O, width=OW)
        d.ellipse([235, 255, 260, 285], fill=O)
        d.ellipse([340, 255, 365, 285], fill=O)
        d.arc([255, 285, 345, 355], 15, 165, fill=O, width=7)
    elif entag == "star":
        d.polygon(_star_pts(300, 305, 210, 95), fill=(255, 218, 58, 255), outline=O, width=OW)
        d.ellipse([250, 275, 272, 300], fill=O)
        d.ellipse([328, 275, 350, 300], fill=O)
        d.arc([270, 300, 330, 345], 15, 165, fill=O, width=6)
    elif entag == "heart":
        pts = [
            (
                300 + 16 * (math.sin(math.radians(deg)) ** 3) * 11.5,
                285 - (13 * math.cos(math.radians(deg)) - 5 * math.cos(math.radians(2 * deg)) - 2 * math.cos(math.radians(3 * deg)) - math.cos(math.radians(4 * deg))) * 11.5,
            )
            for deg in range(0, 361, 3)
        ]
        d.polygon(pts, fill=(255, 96, 118, 255), outline=O, width=OW)
        d.ellipse([195, 195, 240, 235], fill=(255, 175, 188, 220))
    elif entag == "apple":
        d.line([(300, 170), (318, 95)], fill=(120, 75, 42, 255), width=16)
        d.polygon([(312, 125), (395, 95), (370, 155)], fill=(102, 204, 88, 255), outline=O, width=6)
        d.ellipse([135, 165, 335, 465], fill=(245, 72, 66, 255), outline=O, width=OW)
        d.ellipse([265, 165, 465, 465], fill=(245, 72, 66, 255), outline=O, width=OW)
        d.ellipse([155, 180, 445, 455], fill=(245, 72, 66, 255))
        d.ellipse([180, 215, 220, 280], fill=(255, 155, 150, 220))
    elif entag == "flower":
        d.line([(300, 280), (300, 500)], fill=(86, 186, 78, 255), width=18)
        d.ellipse([205, 380, 300, 430], fill=(106, 206, 92, 255), outline=O, width=6)
        d.ellipse([300, 355, 395, 405], fill=(106, 206, 92, 255), outline=O, width=6)
        for i in range(6):
            a = i * 2 * math.pi / 6
            px, py = 300 + 88 * math.cos(a), 220 + 88 * math.sin(a)
            d.ellipse([px - 58, py - 58, px + 58, py + 58], fill=(255, 138, 178, 255), outline=O, width=6)
        d.ellipse([242, 162, 358, 278], fill=(255, 220, 68, 255), outline=O, width=OW)
    elif entag == "tree":
        d.rounded_rectangle([258, 310, 342, 495], radius=14, fill=(156, 102, 62, 255), outline=O, width=OW)
        for cx, cy, r in [(215, 270, 85), (385, 270, 85), (240, 185, 85), (360, 185, 85), (300, 155, 90), (300, 255, 95)]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(98, 202, 88, 255), outline=O, width=6)
        d.ellipse([195, 145, 405, 315], fill=(112, 214, 100, 255))
    elif entag == "house":
        d.rectangle([155, 265, 445, 485], fill=(255, 236, 185, 255), outline=O, width=OW)
        d.polygon([(300, 110), (115, 268), (485, 268)], fill=(238, 96, 85, 255), outline=O, width=OW)
        d.rounded_rectangle([265, 355, 335, 485], radius=12, fill=(168, 110, 68, 255), outline=O, width=6)
        d.rectangle([185, 310, 240, 365], fill=(165, 228, 255, 255), outline=O, width=6)
        d.rectangle([360, 310, 415, 365], fill=(165, 228, 255, 255), outline=O, width=6)
    elif entag == "car":
        d.polygon([(95, 375), (95, 295), (170, 285), (225, 205), (375, 205), (430, 285), (505, 295), (505, 375)], fill=(255, 102, 92, 255), outline=O, width=OW)
        d.polygon([(235, 222), (292, 222), (292, 282), (195, 282)], fill=(180, 235, 255, 255), outline=O, width=5)
        d.polygon([(308, 222), (366, 222), (408, 282), (308, 282)], fill=(180, 235, 255, 255), outline=O, width=5)
        for wx in (185, 415):
            d.ellipse([wx - 50, 335, wx + 50, 435], fill=(75, 78, 86, 255), outline=O, width=OW)
            d.ellipse([wx - 24, 361, wx + 24, 409], fill=(225, 230, 235, 255), outline=O, width=5)
    elif entag == "bicycle":
        for wx in (175, 425):
            d.ellipse([wx - 82, 290, wx + 82, 454], outline=O, width=12)
        d.line([(175, 372), (285, 372), (375, 260), (235, 260), (175, 372)], fill=(65, 168, 245, 255), width=12)
        d.line([(285, 372), (235, 260), (220, 225)], fill=(65, 168, 245, 255), width=12)
        d.line([(425, 372), (375, 260), (360, 210), (400, 205)], fill=O, width=10)
        d.rounded_rectangle([195, 212, 252, 232], radius=8, fill=O)
    elif entag == "airplane":
        d.polygon([(250, 280), (325, 125), (365, 130), (330, 280)], fill=(92, 182, 250, 255), outline=O, width=OW)
        d.ellipse([95, 255, 505, 345], fill=(255, 255, 255, 255), outline=O, width=OW)
        d.polygon([(435, 265), (485, 185), (510, 190), (485, 275)], fill=(255, 112, 102, 255), outline=O, width=OW)
        d.polygon([(255, 325), (330, 470), (370, 465), (335, 325)], fill=(92, 182, 250, 255), outline=O, width=OW)
        for cx in (185, 245, 305, 365):
            d.ellipse([cx - 12, 285, cx + 12, 309], fill=(155, 222, 255, 255), outline=O, width=4)
    elif entag == "sailboat":
        d.line([(300, 115), (300, 385)], fill=O, width=10)
        d.polygon([(300, 125), (455, 355), (300, 355)], fill=(255, 125, 105, 255), outline=O, width=OW)
        d.polygon([(292, 155), (160, 355), (292, 355)], fill=(255, 218, 82, 255), outline=O, width=OW)
        d.polygon([(115, 380), (485, 380), (425, 465), (175, 465)], fill=(92, 168, 235, 255), outline=O, width=OW)
    elif entag == "umbrella":
        d.line([(300, 110), (300, 445)], fill=O, width=12)
        d.arc([300, 405, 375, 485], 0, 180, fill=(235, 112, 96, 255), width=14)
        d.chord([105, 130, 495, 440], 180, 360, fill=(255, 122, 156, 255), outline=O, width=OW)
    elif entag == "cup":
        d.arc([365, 225, 495, 385], 270, 90, fill=(96, 188, 245, 255), width=22)
        d.rounded_rectangle([155, 175, 405, 455], radius=28, fill=(125, 208, 255, 255), outline=O, width=OW)
        d.ellipse([155, 155, 405, 205], fill=(235, 248, 255, 255), outline=O, width=OW)
    elif entag == "book":
        d.rounded_rectangle([105, 155, 300, 445], radius=12, fill=(255, 252, 242, 255), outline=O, width=OW)
        d.rounded_rectangle([300, 155, 495, 445], radius=12, fill=(255, 246, 228, 255), outline=O, width=OW)
        for ly in (220, 275, 330, 385):
            d.line([(145, ly), (265, ly)], fill=(120, 175, 215, 255), width=8)
            d.line([(335, ly), (455, ly)], fill=(120, 175, 215, 255), width=8)
    elif entag == "glasses":
        d.line([(255, 300), (345, 300)], fill=O, width=12)
        for cx in (175, 425):
            d.ellipse([cx - 88, 212, cx + 88, 388], fill=(175, 232, 255, 220), outline=O, width=12)
    elif entag == "clock":
        d.chord([115, 105, 225, 215], 150, 340, fill=(255, 196, 65, 255), outline=O, width=OW)
        d.chord([375, 105, 485, 215], 200, 30, fill=(255, 196, 65, 255), outline=O, width=OW)
        d.ellipse([135, 145, 465, 475], fill=(255, 106, 106, 255), outline=O, width=OW)
        d.ellipse([168, 178, 432, 442], fill=(255, 255, 255, 255), outline=O, width=6)
        d.line([(300, 310), (300, 215)], fill=O, width=12)
        d.line([(300, 310), (380, 310)], fill=O, width=12)
    elif entag == "moon":
        d.ellipse([140, 120, 460, 480], fill=(255, 224, 82, 255), outline=O, width=OW)
        d.ellipse([235, 130, 505, 470], fill=(235, 248, 252, 255))
        d.arc([140, 120, 460, 480], 70, 290, fill=O, width=OW)
    elif entag == "cloud":
        for cx, cy, r in [(190, 335, 78), (275, 255, 95), (385, 285, 84), (425, 345, 68), (300, 345, 82)]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255), outline=(92, 178, 235, 255), width=10)
        d.rounded_rectangle([175, 275, 435, 395], radius=40, fill=(255, 255, 255, 255))
    elif entag == "butterfly":
        for sx in (-1, 1):
            d.ellipse([300 + sx * 155 - 85, 145, 300 + sx * 155 + 85, 305], fill=(255, 148, 192, 255), outline=O, width=OW)
            d.ellipse([300 + sx * 130 - 70, 295, 300 + sx * 130 + 70, 445], fill=(142, 212, 255, 255), outline=O, width=OW)
        d.rounded_rectangle([278, 175, 322, 435], radius=22, fill=(102, 76, 68, 255), outline=O, width=6)
        d.line([(290, 175), (245, 110)], fill=O, width=7)
        d.line([(310, 175), (355, 110)], fill=O, width=7)
    elif entag == "bird":
        d.polygon([(415, 310), (505, 265), (485, 345)], fill=(96, 186, 248, 255), outline=O, width=OW)
        d.ellipse([185, 240, 435, 405], fill=(116, 202, 255, 255), outline=O, width=OW)
        d.ellipse([135, 170, 265, 295], fill=(116, 202, 255, 255), outline=O, width=OW)
        d.polygon([(135, 222), (82, 238), (135, 256)], fill=(255, 182, 52, 255), outline=O, width=6)
        d.ellipse([178, 212, 200, 234], fill=O)
        d.line([(275, 405), (265, 475)], fill=(255, 162, 46, 255), width=10)
        d.line([(335, 405), (345, 475)], fill=(255, 162, 46, 255), width=10)
    elif entag == "cat":
        d.polygon([(155, 245), (138, 110), (255, 185)], fill=(255, 198, 112, 255), outline=O, width=OW)
        d.polygon([(445, 245), (462, 110), (345, 185)], fill=(255, 198, 112, 255), outline=O, width=OW)
        d.ellipse([140, 175, 460, 455], fill=(255, 212, 132, 255), outline=O, width=OW)
        d.ellipse([222, 275, 252, 305], fill=O)
        d.ellipse([348, 275, 378, 305], fill=O)
        d.polygon([(284, 328), (316, 328), (300, 348)], fill=(255, 128, 146, 255), outline=O, width=4)
        for wy in (325, 355):
            d.line([(105, wy), (200, 338)], fill=O, width=6)
            d.line([(400, 338), (495, wy)], fill=O, width=6)
    elif entag == "rabbit":
        for ex in (235, 365):
            d.ellipse([ex - 42, 75, ex + 42, 295], fill=(255, 255, 255, 255), outline=O, width=OW)
            d.ellipse([ex - 22, 105, ex + 22, 265], fill=(255, 186, 202, 255))
        d.ellipse([155, 235, 445, 485], fill=(255, 255, 255, 255), outline=O, width=OW)
        d.ellipse([232, 325, 258, 352], fill=(235, 86, 112, 255))
        d.ellipse([342, 325, 368, 352], fill=(235, 86, 112, 255))
        d.polygon([(286, 372), (314, 372), (300, 390)], fill=(255, 142, 165, 255))
    elif entag == "snowman":
        d.line([(170, 340), (92, 275)], fill=(138, 92, 56, 255), width=12)
        d.line([(430, 340), (508, 275)], fill=(138, 92, 56, 255), width=12)
        d.ellipse([160, 255, 440, 505], fill=(255, 255, 255, 255), outline=O, width=OW)
        d.ellipse([205, 105, 395, 285], fill=(255, 255, 255, 255), outline=O, width=OW)
        d.rounded_rectangle([205, 252, 395, 288], radius=14, fill=(242, 92, 92, 255), outline=O, width=5)
        d.ellipse([258, 170, 278, 190], fill=O)
        d.ellipse([322, 170, 342, 190], fill=O)
        d.polygon([(300, 192), (362, 206), (300, 218)], fill=(255, 148, 48, 255), outline=O, width=4)
    elif entag == "ice cream":
        d.polygon([(195, 275), (405, 275), (300, 505)], fill=(238, 186, 112, 255), outline=O, width=OW)
        d.ellipse([180, 115, 420, 325], fill=(255, 158, 192, 255), outline=O, width=OW)
        d.ellipse([278, 82, 322, 126], fill=(238, 66, 76, 255), outline=O, width=5)
    elif entag == "mushroom":
        d.rounded_rectangle([238, 295, 362, 490], radius=26, fill=(255, 245, 222, 255), outline=O, width=OW)
        d.chord([105, 115, 495, 485], 180, 360, fill=(242, 82, 78, 255), outline=O, width=OW)
        for cx, cy, r in [(215, 225, 30), (315, 180, 34), (395, 240, 26)]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 252, 245, 255))
    elif entag == "balloon":
        d.line([(300, 375), (275, 435), (322, 485), (292, 535)], fill=O, width=7)
        d.polygon([(300, 355), (278, 382), (322, 382)], fill=(255, 102, 128, 255), outline=O, width=5)
        d.ellipse([175, 95, 425, 365], fill=(255, 102, 128, 255), outline=O, width=OW)
        d.ellipse([215, 145, 255, 215], fill=(255, 188, 202, 220))
    elif entag == "face":
        d.ellipse([125, 125, 475, 475], fill=(255, 224, 92, 255), outline=O, width=OW)
        d.ellipse([220, 235, 252, 272], fill=O)
        d.ellipse([348, 235, 380, 272], fill=O)
        d.arc([215, 265, 385, 395], 15, 165, fill=O, width=10)
    elif entag == "chair":
        d.rounded_rectangle([175, 115, 215, 485], radius=10, fill=(208, 142, 86, 255), outline=O, width=OW)
        d.rounded_rectangle([175, 310, 425, 352], radius=10, fill=(228, 164, 102, 255), outline=O, width=OW)
        d.rounded_rectangle([385, 345, 425, 485], radius=10, fill=(208, 142, 86, 255), outline=O, width=OW)
    elif entag == "table":
        d.rounded_rectangle([140, 240, 180, 475], radius=10, fill=(196, 132, 78, 255), outline=O, width=OW)
        d.rounded_rectangle([420, 240, 460, 475], radius=10, fill=(196, 132, 78, 255), outline=O, width=OW)
        d.rounded_rectangle([95, 195, 505, 250], radius=14, fill=(228, 166, 106, 255), outline=O, width=OW)
    elif entag == "rainbow":
        colors = [(255, 92, 92, 255), (255, 168, 62, 255), (255, 228, 72, 255), (102, 212, 108, 255), (92, 178, 250, 255)]
        for i, col in enumerate(colors):
            p = 95 + i * 24
            d.arc([p, 140 + i * 24, S - p, 580 - i * 24], 180, 360, fill=col, width=24)
        for cx in (145, 455):
            d.ellipse([cx - 65, 335, cx + 65, 425], fill=(255, 255, 255, 255), outline=(140, 195, 230, 255), width=6)
    elif entag == "lightning":
        d.polygon([(335, 85), (175, 315), (295, 315), (235, 515), (425, 265), (305, 265)], fill=(255, 218, 52, 255), outline=O, width=OW)
    elif entag == "mountain":
        d.polygon([(75, 455), (235, 155), (365, 455)], fill=(126, 168, 136, 255), outline=O, width=OW)
        d.polygon([(235, 155), (188, 245), (235, 225), (282, 245)], fill=(255, 255, 255, 255), outline=O, width=5)
        d.polygon([(245, 455), (395, 205), (525, 455)], fill=(96, 148, 116, 255), outline=O, width=OW)
        d.polygon([(395, 205), (355, 280), (395, 265), (435, 280)], fill=(255, 255, 255, 255), outline=O, width=5)
    elif entag == "fire":
        d.polygon([(300, 95), (385, 235), (425, 195), (445, 355), (395, 475), (300, 500), (205, 475), (155, 355), (185, 215), (235, 255)], fill=(255, 122, 48, 255), outline=O, width=OW)
        d.polygon([(300, 255), (362, 375), (300, 475), (238, 375)], fill=(255, 218, 64, 255), outline=O, width=5)
    elif entag == "snowflake":
        d.ellipse([90, 90, S - 90, S - 90], fill=(215, 238, 255, 255))
        col = (82, 168, 242, 255)
        for i in range(6):
            a = i * math.pi / 3
            ca, sa = math.cos(a), math.sin(a)
            d.line([(300, 300), (300 + 195 * ca, 300 + 195 * sa)], fill=col, width=14)
            for dist in (105, 155):
                bx, by = 300 + dist * ca, 300 + dist * sa
                for da in (-0.65, 0.65):
                    d.line([(bx, by), (bx + 46 * math.cos(a + da), by + 46 * math.sin(a + da))], fill=col, width=10)
    elif entag == "banana":
        d.chord([110, 80, 520, 485], 15, 155, fill=(255, 224, 68, 255), outline=O, width=OW)
        d.chord([150, 75, 515, 415], 10, 160, fill=(235, 248, 252, 255), outline=O, width=OW)
        d.rounded_rectangle([142, 185, 178, 232], radius=8, fill=(142, 102, 52, 255), outline=O, width=5)
    elif entag == "strawberry":
        d.polygon([(165, 215), (435, 215), (412, 335), (300, 495), (188, 335)], fill=(248, 76, 92, 255), outline=O, width=OW)
        d.polygon([(205, 215), (255, 162), (300, 205), (345, 162), (395, 215), (300, 248)], fill=(96, 198, 86, 255), outline=O, width=6)
        d.line([(300, 175), (300, 118)], fill=(96, 198, 86, 255), width=14)
        for sx, sy in [(245, 295), (355, 295), (300, 340), (258, 388), (342, 388), (300, 432)]:
            d.ellipse([sx - 7, sy - 10, sx + 7, sy + 10], fill=(255, 232, 142, 255))
    elif entag == "watermelon":
        d.chord([100, 95, 500, 475], 0, 180, fill=(82, 192, 92, 255), outline=O, width=OW)
        d.chord([128, 120, 472, 448], 0, 180, fill=(248, 86, 98, 255), outline=O, width=5)
        for sx, sy in [(235, 335), (300, 355), (365, 335), (268, 392), (332, 392)]:
            d.ellipse([sx - 7, sy - 11, sx + 7, sy + 11], fill=O)
    elif entag == "grapes":
        d.line([(300, 105), (300, 175)], fill=(122, 82, 48, 255), width=14)
        d.ellipse([300, 115, 382, 158], fill=(102, 202, 88, 255), outline=O, width=5)
        for row, cnt in enumerate((4, 3, 2, 1)):
            y = 205 + row * 68
            xs = 300 - (cnt - 1) * 42
            for c in range(cnt):
                cx = xs + c * 84
                d.ellipse([cx - 44, y - 44, cx + 44, y + 44], fill=(162, 102, 225, 255), outline=O, width=6)
    elif entag == "pear":
        d.line([(300, 145), (315, 92)], fill=(122, 82, 48, 255), width=12)
        d.ellipse([175, 255, 425, 495], fill=(208, 228, 82, 255), outline=O, width=OW)
        d.ellipse([222, 145, 378, 315], fill=(208, 228, 82, 255), outline=O, width=OW)
        d.ellipse([190, 255, 410, 475], fill=(208, 228, 82, 255))
    elif entag == "cherry":
        d.line([(205, 335), (322, 125), (398, 345)], fill=(96, 186, 76, 255), width=12)
        d.ellipse([322, 115, 435, 175], fill=(106, 206, 88, 255), outline=O, width=6)
        for cx, cy in [(195, 395), (402, 405)]:
            d.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(238, 58, 72, 255), outline=O, width=OW)
            d.ellipse([cx - 38, cy - 42, cx - 12, cy - 16], fill=(255, 172, 178, 230))
    elif entag == "pineapple":
        d.polygon([(300, 85), (262, 200), (205, 115), (235, 215), (365, 215), (395, 115), (338, 200)], fill=(86, 192, 82, 255), outline=O, width=6)
        d.ellipse([180, 195, 420, 495], fill=(255, 196, 56, 255), outline=O, width=OW)
        for off in (-55, 0, 55):
            d.line([(208, 300 + off), (392, 390 + off)], fill=(208, 136, 32, 255), width=6)
            d.line([(392, 300 + off), (208, 390 + off)], fill=(208, 136, 32, 255), width=6)
    elif entag == "carrot":
        for dx in (-48, 0, 48):
            d.line([(300, 195), (300 + dx, 102)], fill=(88, 196, 82, 255), width=16)
        d.polygon([(215, 195), (385, 195), (300, 505)], fill=(255, 142, 48, 255), outline=O, width=OW)
        d.line([(242, 265), (305, 265)], fill=O, width=6)
        d.line([(295, 340), (348, 340)], fill=O, width=6)
    elif entag == "pine tree":
        d.rectangle([266, 415, 334, 505], fill=(152, 98, 58, 255), outline=O, width=OW)
        for y_top, y_bot, hw in [(310, 425, 175), (205, 325, 140), (105, 225, 102)]:
            d.polygon([(300, y_top), (300 - hw, y_bot), (300 + hw, y_bot)], fill=(68, 178, 86, 255), outline=O, width=OW)
    elif entag == "palm tree":
        d.polygon([(265, 495), (318, 495), (328, 215), (295, 215)], fill=(176, 120, 68, 255), outline=O, width=OW)
        for ex, ey in [(135, 245), (155, 155), (245, 110), (395, 115), (475, 175), (465, 260)]:
            d.polygon([(312, 210), ((312 + ex) // 2, min(210, ey) - 38), (ex, ey)], fill=(86, 192, 82, 255), outline=O, width=6)
    elif entag == "cactus":
        d.polygon([(215, 405), (385, 405), (362, 500), (238, 500)], fill=(218, 126, 78, 255), outline=O, width=OW)
        d.rounded_rectangle([258, 125, 342, 410], radius=40, fill=(88, 192, 96, 255), outline=O, width=OW)
        d.rounded_rectangle([168, 205, 262, 305], radius=24, fill=(88, 192, 96, 255), outline=O, width=OW)
        d.rounded_rectangle([338, 175, 432, 275], radius=24, fill=(88, 192, 96, 255), outline=O, width=OW)
    elif entag == "leaf":
        d.ellipse([135, 165, 465, 435], fill=(102, 204, 88, 255), outline=O, width=OW)
        d.line([(105, 300), (475, 300)], fill=(58, 128, 52, 255), width=10)
        for vx in (225, 300, 375):
            d.line([(vx, 300), (vx + 38, 235)], fill=(58, 128, 52, 255), width=7)
            d.line([(vx, 300), (vx + 38, 365)], fill=(58, 128, 52, 255), width=7)
    elif entag == "kite":
        d.polygon([(300, 95), (445, 245), (300, 395), (155, 245)], fill=(255, 196, 68, 255), outline=O, width=OW)
        d.polygon([(300, 95), (445, 245), (300, 245)], fill=(255, 108, 128, 255), outline=O, width=6)
        d.polygon([(300, 245), (155, 245), (300, 395)], fill=(98, 192, 252, 255), outline=O, width=6)
        d.line([(300, 395), (340, 445), (282, 488), (328, 525)], fill=O, width=7)
    elif entag == "cake":
        d.rounded_rectangle([135, 315, 465, 475], radius=16, fill=(255, 178, 198, 255), outline=O, width=OW)
        d.rounded_rectangle([190, 215, 410, 320], radius=14, fill=(255, 232, 162, 255), outline=O, width=OW)
        for cx in (245, 300, 355):
            d.rectangle([cx - 8, 150, cx + 8, 215], fill=(112, 198, 252, 255), outline=O, width=4)
            d.ellipse([cx - 12, 118, cx + 12, 150], fill=(255, 168, 46, 255), outline=O, width=4)
    elif entag == "lollipop":
        d.line([(300, 335), (300, 510)], fill=(245, 240, 230, 255), width=18)
        d.line([(300, 335), (300, 510)], fill=O, width=6)
        d.ellipse([170, 95, 430, 355], fill=(255, 132, 172, 255), outline=O, width=OW)
        pts = [(300 + (deg / 620.0 * 95) * math.cos(math.radians(deg)), 225 + (deg / 620.0 * 95) * math.sin(math.radians(deg))) for deg in range(0, 625, 12)]
        d.line(pts, fill=(255, 250, 240, 255), width=12)
    elif entag == "candy":
        d.polygon([(195, 300), (95, 210), (95, 390)], fill=(255, 192, 68, 255), outline=O, width=OW)
        d.polygon([(405, 300), (505, 210), (505, 390)], fill=(255, 192, 68, 255), outline=O, width=OW)
        d.ellipse([185, 205, 415, 395], fill=(255, 108, 146, 255), outline=O, width=OW)
    elif entag == "pizza":
        d.polygon([(135, 155), (475, 210), (245, 495)], fill=(255, 218, 88, 255), outline=O, width=OW)
        d.line([(142, 172), (465, 224)], fill=(218, 148, 66, 255), width=26)
        for px, py in [(265, 265), (345, 290), (280, 365)]:
            d.ellipse([px - 24, py - 24, px + 24, py + 24], fill=(232, 68, 68, 255), outline=O, width=5)
    elif entag == "donut":
        d.ellipse([120, 120, 480, 480], fill=(232, 172, 102, 255), outline=O, width=OW)
        d.ellipse([142, 142, 458, 458], fill=(255, 138, 182, 255))
        d.ellipse([232, 232, 368, 368], fill=(235, 248, 252, 255), outline=O, width=OW)
    elif entag == "tv":
        d.line([(300, 195), (215, 105)], fill=O, width=10)
        d.line([(300, 195), (385, 105)], fill=O, width=10)
        d.rounded_rectangle([115, 195, 485, 465], radius=24, fill=(116, 168, 222, 255), outline=O, width=OW)
        d.rounded_rectangle([148, 228, 412, 432], radius=14, fill=(215, 244, 255, 255), outline=O, width=6)
        d.ellipse([435, 265, 460, 290], fill=(255, 208, 68, 255), outline=O, width=4)
        d.ellipse([435, 325, 460, 350], fill=(255, 108, 108, 255), outline=O, width=4)
    elif entag == "shark":
        d.polygon([(85, 325), (195, 255), (280, 255), (320, 145), (362, 260), (455, 295), (520, 215), (485, 325), (520, 425), (455, 350), (330, 380), (280, 440), (245, 380), (165, 375)], fill=(122, 168, 206, 255), outline=O, width=OW)
        d.ellipse([155, 295, 175, 315], fill=O)
    elif entag == "lightbulb":
        d.rounded_rectangle([245, 395, 355, 485], radius=14, fill=(182, 192, 204, 255), outline=O, width=OW)
        d.ellipse([165, 105, 435, 395], fill=(255, 232, 88, 255), outline=O, width=OW)
        d.line([(275, 395), (265, 285), (300, 305), (335, 285), (325, 395)], fill=(235, 132, 38, 255), width=8)
    elif entag == "octopus":
        for tx, dx in [(200, -85), (245, -45), (300, 0), (355, 45), (400, 85)]:
            d.line([(tx, 315), (tx + dx // 2, 415), (tx + dx, 485)], fill=(255, 126, 152, 255), width=28)
        d.ellipse([175, 115, 425, 345], fill=(255, 126, 152, 255), outline=O, width=OW)
        d.ellipse([240, 215, 268, 243], fill=O)
        d.ellipse([332, 215, 360, 243], fill=O)
    elif entag == "crab":
        for ly in (315, 360, 405):
            d.line([(175, ly), (95, ly + 38)], fill=(242, 92, 76, 255), width=14)
            d.line([(425, ly), (505, ly + 38)], fill=(242, 92, 76, 255), width=14)
        d.ellipse([115, 135, 215, 235], fill=(242, 92, 76, 255), outline=O, width=OW)
        d.ellipse([385, 135, 485, 235], fill=(242, 92, 76, 255), outline=O, width=OW)
        d.ellipse([165, 255, 435, 435], fill=(252, 106, 88, 255), outline=O, width=OW)
        d.ellipse([245, 295, 272, 322], fill=O)
        d.ellipse([328, 295, 355, 322], fill=O)
    elif entag == "sea turtle":
        for pts in [[(190, 235), (102, 195), (125, 280)], [(410, 235), (498, 195), (475, 280)], [(195, 398), (125, 462), (178, 480)], [(405, 398), (475, 462), (422, 480)]]:
            d.polygon(pts, fill=(116, 196, 106, 255), outline=O, width=OW)
        d.ellipse([255, 95, 345, 195], fill=(116, 196, 106, 255), outline=O, width=OW)
        d.ellipse([180, 175, 420, 455], fill=(78, 158, 86, 255), outline=O, width=OW)
        d.polygon([(300, 222), (358, 280), (340, 378), (260, 378), (242, 280)], fill=(122, 198, 112, 255), outline=O, width=6)
    elif entag == "duck":
        d.ellipse([155, 265, 485, 455], fill=(255, 222, 72, 255), outline=O, width=OW)
        d.ellipse([135, 135, 268, 265], fill=(255, 222, 72, 255), outline=O, width=OW)
        d.polygon([(135, 185), (72, 202), (135, 225)], fill=(255, 146, 48, 255), outline=O, width=6)
        d.ellipse([182, 178, 204, 200], fill=O)
    elif entag == "dog":
        for lx in (215, 258, 368, 412):
            d.rounded_rectangle([lx - 16, 365, lx + 16, 485], radius=10, fill=(218, 162, 102, 255), outline=O, width=6)
        d.line([(435, 280), (502, 215)], fill=(218, 162, 102, 255), width=16)
        d.rounded_rectangle([185, 260, 440, 382], radius=36, fill=(232, 178, 116, 255), outline=O, width=OW)
        d.ellipse([115, 168, 245, 290], fill=(232, 178, 116, 255), outline=O, width=OW)
        d.rounded_rectangle([78, 215, 136, 262], radius=12, fill=(232, 178, 116, 255), outline=O, width=6)
        d.ellipse([182, 192, 228, 288], fill=(168, 112, 66, 255), outline=O, width=6)
        d.ellipse([146, 202, 166, 222], fill=O)
    elif entag == "pig":
        d.polygon([(165, 215), (135, 120), (235, 165)], fill=(255, 176, 196, 255), outline=O, width=OW)
        d.polygon([(435, 215), (465, 120), (365, 165)], fill=(255, 176, 196, 255), outline=O, width=OW)
        d.ellipse([135, 155, 465, 465], fill=(255, 192, 208, 255), outline=O, width=OW)
        d.ellipse([232, 305, 368, 402], fill=(255, 148, 176, 255), outline=O, width=OW)
        d.ellipse([262, 338, 282, 368], fill=O)
        d.ellipse([318, 338, 338, 368], fill=O)
        d.ellipse([222, 248, 246, 272], fill=O)
        d.ellipse([354, 248, 378, 272], fill=O)
    elif entag == "bear":
        d.ellipse([125, 115, 238, 228], fill=(186, 128, 78, 255), outline=O, width=OW)
        d.ellipse([362, 115, 475, 228], fill=(186, 128, 78, 255), outline=O, width=OW)
        d.ellipse([140, 155, 460, 465], fill=(202, 142, 88, 255), outline=O, width=OW)
        d.ellipse([238, 315, 362, 418], fill=(245, 216, 178, 255), outline=O, width=6)
        d.ellipse([278, 332, 322, 362], fill=O)
        d.ellipse([225, 258, 250, 283], fill=O)
        d.ellipse([350, 258, 375, 283], fill=O)
    elif entag == "elephant":
        d.ellipse([75, 170, 235, 395], fill=(168, 192, 214, 255), outline=O, width=OW)
        d.ellipse([365, 170, 525, 395], fill=(168, 192, 214, 255), outline=O, width=OW)
        d.ellipse([180, 155, 420, 395], fill=(186, 208, 228, 255), outline=O, width=OW)
        d.rounded_rectangle([268, 295, 332, 475], radius=28, fill=(186, 208, 228, 255), outline=O, width=OW)
        d.ellipse([238, 242, 262, 266], fill=O)
        d.ellipse([338, 242, 362, 266], fill=O)
    elif entag == "frog":
        d.ellipse([120, 225, 480, 465], fill=(112, 208, 96, 255), outline=O, width=OW)
        for ex in (220, 380):
            d.ellipse([ex - 56, 135, ex + 56, 245], fill=(112, 208, 96, 255), outline=O, width=OW)
            d.ellipse([ex - 32, 158, ex + 32, 222], fill=(255, 255, 255, 255), outline=O, width=5)
            d.ellipse([ex - 14, 176, ex + 14, 204], fill=O)
        d.arc([185, 280, 415, 415], 10, 170, fill=O, width=9)
    elif entag == "snake":
        pts = [(300 + 135 * math.sin(t * 2.2 * math.pi), 135 + t * 345) for t in [i / 45.0 for i in range(46)]]
        d.line(pts, fill=(106, 198, 92, 255), width=42)
        hx, hy = pts[0]
        d.ellipse([hx - 36, hy - 32, hx + 36, hy + 32], fill=(106, 198, 92, 255), outline=O, width=OW)
        d.line([(hx, hy - 32), (hx, hy - 65)], fill=(238, 72, 72, 255), width=7)
    elif entag == "snail":
        d.rounded_rectangle([95, 382, 485, 448], radius=32, fill=(242, 212, 148, 255), outline=O, width=OW)
        d.line([(130, 382), (102, 295)], fill=O, width=8)
        d.line([(162, 382), (148, 295)], fill=O, width=8)
        d.ellipse([195, 155, 445, 405], fill=(218, 146, 86, 255), outline=O, width=OW)
        pts = [(320 + (deg / 540.0 * 88) * math.cos(math.radians(deg)), 280 + (deg / 540.0 * 88) * math.sin(math.radians(deg))) for deg in range(0, 545, 12)]
        d.line(pts, fill=O, width=7)
    elif entag == "bee":
        d.ellipse([215, 120, 305, 265], fill=(215, 245, 255, 235), outline=O, width=6)
        d.ellipse([295, 120, 385, 265], fill=(215, 245, 255, 235), outline=O, width=6)
        d.ellipse([145, 235, 455, 415], fill=(255, 214, 58, 255), outline=O, width=OW)
        for sx in (255, 315, 375):
            d.line([(sx, 242), (sx, 408)], fill=O, width=22)
        d.polygon([(455, 312), (508, 325), (455, 338)], fill=O)
        d.ellipse([188, 295, 210, 317], fill=O)
    elif entag == "spider":
        for i, ly in enumerate((255, 295, 335, 375)):
            dy = int((i - 1.5) * 65)
            d.line([(220, ly), (130, ly + dy // 2), (85, ly + dy)], fill=O, width=10)
            d.line([(380, ly), (470, ly + dy // 2), (515, ly + dy)], fill=O, width=10)
        d.ellipse([215, 235, 385, 405], fill=(82, 78, 88, 255), outline=O, width=OW)
        d.ellipse([242, 165, 358, 265], fill=(82, 78, 88, 255), outline=O, width=OW)
        d.ellipse([272, 198, 292, 218], fill=(255, 255, 255, 255))
        d.ellipse([308, 198, 328, 218], fill=(255, 255, 255, 255))
    elif entag == "bus":
        d.rounded_rectangle([75, 195, 525, 398], radius=26, fill=(255, 206, 62, 255), outline=O, width=OW)
        for wx in (112, 212, 312, 412):
            d.rounded_rectangle([wx, 232, wx + 74, 305], radius=8, fill=(182, 236, 255, 255), outline=O, width=5)
        for wx in (168, 432):
            d.ellipse([wx - 46, 355, wx + 46, 447], fill=(75, 78, 86, 255), outline=O, width=OW)
    elif entag == "truck":
        d.rounded_rectangle([235, 170, 520, 385], radius=14, fill=(92, 178, 246, 255), outline=O, width=OW)
        d.polygon([(82, 385), (82, 285), (140, 232), (235, 232), (235, 385)], fill=(255, 112, 96, 255), outline=O, width=OW)
        d.polygon([(146, 248), (215, 248), (215, 302), (112, 302)], fill=(188, 238, 255, 255), outline=O, width=5)
        for wx in (155, 415):
            d.ellipse([wx - 46, 345, wx + 46, 437], fill=(75, 78, 86, 255), outline=O, width=OW)
    elif entag == "helicopter":
        d.line([(365, 295), (510, 280)], fill=(96, 182, 248, 255), width=22)
        d.line([(502, 235), (502, 325)], fill=O, width=10)
        d.line([(245, 220), (245, 155)], fill=O, width=12)
        d.line([(85, 155), (415, 155)], fill=O, width=12)
        d.ellipse([115, 215, 372, 392], fill=(96, 182, 248, 255), outline=O, width=OW)
        d.chord([125, 228, 285, 365], 135, 275, fill=(195, 240, 255, 255), outline=O, width=5)
        d.line([(135, 442), (355, 442)], fill=O, width=12)
    elif entag == "rocket":
        d.polygon([(215, 355), (142, 475), (215, 425)], fill=(248, 92, 86, 255), outline=O, width=OW)
        d.polygon([(385, 355), (458, 475), (385, 425)], fill=(248, 92, 86, 255), outline=O, width=OW)
        d.polygon([(300, 82), (385, 205), (385, 425), (215, 425), (215, 205)], fill=(255, 255, 255, 255), outline=O, width=OW)
        d.polygon([(300, 82), (385, 205), (215, 205)], fill=(248, 92, 86, 255), outline=O, width=OW)
        d.ellipse([258, 255, 342, 339], fill=(142, 218, 255, 255), outline=O, width=OW)
    elif entag == "ship":
        d.rectangle([262, 165, 328, 265], fill=(242, 98, 86, 255), outline=O, width=OW)
        d.rounded_rectangle([175, 255, 425, 358], radius=10, fill=(255, 255, 255, 255), outline=O, width=OW)
        d.polygon([(82, 352), (518, 352), (455, 465), (145, 465)], fill=(78, 146, 222, 255), outline=O, width=OW)
    elif entag == "submarine":
        d.line([(295, 200), (295, 125), (250, 125)], fill=O, width=14)
        d.rounded_rectangle([245, 195, 355, 275], radius=14, fill=(255, 206, 62, 255), outline=O, width=OW)
        d.ellipse([92, 262, 495, 412], fill=(255, 214, 68, 255), outline=O, width=OW)
        for px in (195, 285, 375):
            d.ellipse([px - 22, 315, px + 22, 359], fill=(168, 232, 255, 255), outline=O, width=6)
    elif entag == "train":
        d.rectangle([155, 165, 208, 262], fill=(92, 96, 106, 255), outline=O, width=OW)
        d.rounded_rectangle([310, 175, 495, 395], radius=12, fill=(242, 96, 86, 255), outline=O, width=OW)
        d.rounded_rectangle([120, 255, 320, 395], radius=12, fill=(88, 168, 238, 255), outline=O, width=OW)
        d.rectangle([352, 212, 452, 290], fill=(188, 236, 255, 255), outline=O, width=5)
        for wx in (175, 288, 418):
            d.ellipse([wx - 42, 370, wx + 42, 454], fill=(75, 78, 86, 255), outline=O, width=OW)
    elif entag == "hot air balloon":
        d.line([(235, 345), (258, 428)], fill=O, width=7)
        d.line([(365, 345), (342, 428)], fill=O, width=7)
        d.rounded_rectangle([245, 425, 355, 505], radius=12, fill=(186, 128, 76, 255), outline=O, width=OW)
        d.ellipse([155, 85, 445, 365], fill=(255, 118, 118, 255), outline=O, width=OW)
        d.ellipse([228, 85, 372, 365], fill=(255, 216, 78, 255), outline=O, width=6)
    elif entag == "castle":
        d.rectangle([112, 195, 215, 475], fill=(235, 224, 205, 255), outline=O, width=OW)
        d.rectangle([385, 195, 488, 475], fill=(235, 224, 205, 255), outline=O, width=OW)
        d.rectangle([215, 265, 385, 475], fill=(245, 236, 218, 255), outline=O, width=OW)
        d.polygon([(163, 102), (98, 195), (228, 195)], fill=(96, 168, 238, 255), outline=O, width=OW)
        d.polygon([(437, 102), (372, 195), (502, 195)], fill=(96, 168, 238, 255), outline=O, width=OW)
        d.rounded_rectangle([258, 355, 342, 475], radius=38, fill=(156, 102, 62, 255), outline=O, width=6)
    elif entag == "tent":
        d.polygon([(300, 125), (88, 465), (512, 465)], fill=(255, 168, 66, 255), outline=O, width=OW)
        d.polygon([(300, 275), (222, 465), (378, 465)], fill=(122, 82, 58, 255), outline=O, width=OW)
    elif entag == "bridge":
        d.rectangle([75, 245, 525, 425], fill=(214, 178, 138, 255), outline=O, width=OW)
        d.chord([108, 295, 285, 515], 180, 360, fill=(142, 212, 252, 255), outline=O, width=OW)
        d.chord([315, 295, 492, 515], 180, 360, fill=(142, 212, 252, 255), outline=O, width=OW)
    elif entag == "bed":
        d.rounded_rectangle([95, 175, 132, 455], radius=10, fill=(186, 126, 76, 255), outline=O, width=OW)
        d.rounded_rectangle([468, 265, 505, 455], radius=10, fill=(186, 126, 76, 255), outline=O, width=OW)
        d.rounded_rectangle([130, 268, 242, 325], radius=16, fill=(255, 255, 255, 255), outline=O, width=6)
        d.rounded_rectangle([125, 318, 475, 395], radius=14, fill=(126, 198, 252, 255), outline=O, width=OW)
    elif entag == "couch":
        d.rounded_rectangle([138, 185, 462, 355], radius=28, fill=(242, 126, 116, 255), outline=O, width=OW)
        d.rounded_rectangle([88, 262, 165, 425], radius=26, fill=(228, 106, 96, 255), outline=O, width=OW)
        d.rounded_rectangle([435, 262, 512, 425], radius=26, fill=(228, 106, 96, 255), outline=O, width=OW)
        d.rounded_rectangle([155, 330, 445, 425], radius=18, fill=(252, 148, 138, 255), outline=O, width=OW)
    elif entag == "door":
        d.rounded_rectangle([175, 95, 425, 505], radius=12, fill=(198, 136, 82, 255), outline=O, width=OW)
        d.rectangle([215, 140, 385, 268], fill=(218, 158, 102, 255), outline=O, width=6)
        d.rectangle([215, 335, 385, 458], fill=(218, 158, 102, 255), outline=O, width=6)
        d.ellipse([362, 288, 395, 321], fill=(255, 214, 68, 255), outline=O, width=5)
    elif entag == "ladder":
        d.line([(212, 85), (195, 515)], fill=(188, 128, 72, 255), width=22)
        d.line([(388, 85), (405, 515)], fill=(188, 128, 72, 255), width=22)
        for ry in (155, 230, 305, 380, 455):
            d.line([(204, ry), (396, ry)], fill=(212, 152, 92, 255), width=18)
    elif entag == "table lamp":
        d.line([(300, 275), (300, 468)], fill=(186, 148, 88, 255), width=18)
        d.rounded_rectangle([208, 458, 392, 495], radius=14, fill=(186, 148, 88, 255), outline=O, width=OW)
        d.polygon([(205, 115), (395, 115), (455, 282), (145, 282)], fill=(255, 216, 102, 255), outline=O, width=OW)
    elif entag == "vase":
        d.ellipse([178, 255, 422, 488], fill=(108, 192, 238, 255), outline=O, width=OW)
        d.polygon([(225, 125), (375, 125), (348, 280), (252, 280)], fill=(108, 192, 238, 255), outline=O, width=OW)
        d.ellipse([222, 108, 378, 146], fill=(168, 226, 255, 255), outline=O, width=OW)
    elif entag == "wineglass":
        d.line([(300, 315), (300, 478)], fill=O, width=12)
        d.line([(212, 478), (388, 478)], fill=O, width=14)
        d.chord([185, 85, 415, 325], 0, 180, fill=(238, 92, 118, 235), outline=O, width=OW)
        d.rectangle([185, 115, 415, 208], fill=(215, 245, 255, 180), outline=O, width=OW)
    elif entag == "hand":
        pts = [
            (215, 485), (188, 355), (115, 275), (145, 242), (202, 295),
            (188, 142), (232, 138), (248, 268),
            (262, 95), (308, 95), (312, 258),
            (336, 112), (380, 122), (365, 268),
            (408, 168), (445, 188), (412, 335), (392, 485),
        ]
        d.polygon(pts, fill=(255, 214, 176, 255), outline=O, width=OW)
    elif entag == "hat":
        d.ellipse([78, 335, 522, 415], fill=(245, 196, 92, 255), outline=O, width=OW)
        d.chord([165, 165, 435, 495], 180, 360, fill=(245, 196, 92, 255), outline=O, width=OW)
        d.rectangle([172, 308, 428, 338], fill=(238, 96, 96, 255), outline=O, width=5)
    elif entag == "crown":
        d.polygon([(115, 425), (95, 185), (218, 305), (300, 145), (382, 305), (505, 185), (485, 425)], fill=(255, 212, 56, 255), outline=O, width=OW)
        for jx in (215, 300, 385):
            d.ellipse([jx - 16, 352, jx + 16, 384], fill=(242, 78, 98, 255), outline=O, width=4)
    elif entag == "t-shirt":
        d.polygon([(215, 132), (82, 212), (126, 298), (188, 258), (188, 478), (412, 478), (412, 258), (474, 298), (518, 212), (385, 132)], fill=(96, 188, 250, 255), outline=O, width=OW)
        d.chord([238, 96, 362, 186], 0, 180, fill=(235, 248, 252, 255), outline=O, width=OW)
    elif entag == "pants":
        d.polygon([(175, 108), (425, 108), (455, 492), (336, 492), (300, 268), (264, 492), (145, 492)], fill=(86, 142, 216, 255), outline=O, width=OW)
        d.line([(178, 155), (422, 155)], fill=O, width=6)
    elif entag == "shoe":
        d.polygon([(135, 155), (278, 155), (295, 312), (468, 362), (492, 415), (492, 458), (125, 458)], fill=(245, 102, 98, 255), outline=O, width=OW)
        d.rectangle([125, 422, 492, 458], fill=(255, 255, 255, 255), outline=O, width=6)
    elif entag == "guitar":
        d.rectangle([280, 82, 320, 255], fill=(142, 92, 52, 255), outline=O, width=OW)
        d.ellipse([188, 322, 412, 512], fill=(226, 148, 72, 255), outline=O, width=OW)
        d.ellipse([215, 232, 385, 378], fill=(226, 148, 72, 255), outline=O, width=OW)
        d.ellipse([265, 332, 335, 402], fill=(92, 62, 42, 255), outline=O, width=6)
    elif entag == "pencil":
        d.rounded_rectangle([255, 92, 345, 155], radius=12, fill=(255, 152, 168, 255), outline=O, width=OW)
        d.rectangle([255, 145, 345, 395], fill=(255, 212, 66, 255), outline=O, width=OW)
        d.polygon([(255, 395), (345, 395), (300, 512)], fill=(245, 216, 172, 255), outline=O, width=OW)
        d.polygon([(284, 470), (316, 470), (300, 512)], fill=O)
    elif entag == "scissors":
        d.line([(235, 375), (415, 105)], fill=(176, 192, 206, 255), width=20)
        d.line([(365, 375), (185, 105)], fill=(176, 192, 206, 255), width=20)
        for cx in (195, 405):
            d.ellipse([cx - 62, 355, cx + 62, 479], fill=(248, 96, 108, 255), outline=O, width=OW)
            d.ellipse([cx - 32, 385, cx + 32, 449], fill=(235, 248, 252, 255), outline=O, width=5)
    elif entag == "key":
        d.line([(255, 300), (495, 300)], fill=(255, 206, 62, 255), width=24)
        d.line([(420, 300), (420, 372)], fill=(255, 206, 62, 255), width=22)
        d.line([(472, 300), (472, 358)], fill=(255, 206, 62, 255), width=22)
        d.ellipse([95, 212, 271, 388], fill=(255, 206, 62, 255), outline=O, width=OW)
        d.ellipse([148, 265, 218, 335], fill=(235, 248, 252, 255), outline=O, width=6)
    elif entag == "hammer":
        d.rounded_rectangle([268, 200, 326, 505], radius=12, fill=(206, 146, 86, 255), outline=O, width=OW)
        d.polygon([(145, 118), (408, 118), (465, 162), (408, 206), (145, 206)], fill=(146, 158, 172, 255), outline=O, width=OW)
    elif entag == "sword":
        d.polygon([(300, 75), (338, 145), (338, 382), (262, 382), (262, 145)], fill=(208, 224, 238, 255), outline=O, width=OW)
        d.rounded_rectangle([188, 375, 412, 412], radius=10, fill=(255, 204, 62, 255), outline=O, width=OW)
        d.rounded_rectangle([278, 412, 322, 508], radius=8, fill=(156, 98, 58, 255), outline=O, width=OW)
    elif entag == "camera":
        d.rounded_rectangle([135, 158, 195, 195], radius=6, fill=(242, 98, 92, 255), outline=O, width=6)
        d.polygon([(222, 195), (252, 142), (348, 142), (378, 195)], fill=(102, 112, 126, 255), outline=O, width=OW)
        d.rounded_rectangle([95, 192, 505, 458], radius=32, fill=(92, 102, 116, 255), outline=O, width=OW)
        d.ellipse([212, 238, 388, 414], fill=(218, 232, 245, 255), outline=O, width=OW)
        d.ellipse([248, 274, 352, 378], fill=(82, 156, 224, 255), outline=O, width=6)

    final_img = img.resize((360, 360), Image.Resampling.LANCZOS).convert("RGB")
    if bundled:
        final_img.save(out_path, format="JPEG", quality=87, optimize=True)
    else:
        final_img.save(out_path, format="PNG", optimize=True)
    return out_path


if __name__ == "__main__":
    from sketch_templates import CATEGORIES

    folder = Path(__file__).resolve().parents[1] / "miniprogram" / "pages" / "draw" / "cards"
    for tag, _, _ in CATEGORIES:
        render_cartoon_card(tag, folder, bundled=True)
