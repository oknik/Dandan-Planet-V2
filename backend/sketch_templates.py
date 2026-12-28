import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

# Exactly 100 distinct sketch categories: (english_tag, chinese_tag, asymmetric_flip)
CATEGORIES: List[Tuple[str, str, bool]] = [
    # 1-10: Original core + nature/sky
    ("fish", "鱼", True),
    ("sun", "太阳", False),
    ("star", "星星", False),
    ("heart", "爱心", False),
    ("apple", "苹果", True),
    ("flower", "花", False),
    ("tree", "树", False),
    ("house", "房子", True),
    ("car", "小汽车", True),
    ("bicycle", "自行车", True),
    # 11-20
    ("airplane", "飞机", True),
    ("sailboat", "帆船", True),
    ("umbrella", "雨伞", True),
    ("cup", "杯子", True),
    ("book", "书", False),
    ("glasses", "眼镜", False),
    ("clock", "闹钟", True),
    ("moon", "月亮", True),
    ("cloud", "云朵", True),
    ("butterfly", "蝴蝶", False),
    # 21-30
    ("bird", "小鸟", True),
    ("cat", "小猫", True),
    ("rabbit", "兔子", True),
    ("snowman", "雪人", True),
    ("ice cream", "冰淇淋", False),
    ("mushroom", "蘑菇", False),
    ("balloon", "气球", True),
    ("face", "笑脸", False),
    ("chair", "椅子", True),
    ("table", "桌子", False),
    # 31-40: Nature, weather, fruit
    ("rainbow", "彩虹", False),
    ("lightning", "闪电", True),
    ("mountain", "大山", True),
    ("fire", "火焰", True),
    ("snowflake", "雪花", False),
    ("banana", "香蕉", True),
    ("strawberry", "草莓", False),
    ("watermelon", "西瓜", False),
    ("grapes", "葡萄", False),
    ("pear", "梨", True),
    # 41-50: Fruit, plants, sweets
    ("cherry", "樱桃", True),
    ("pineapple", "菠萝", False),
    ("carrot", "胡萝卜", True),
    ("pine tree", "松树", False),
    ("palm tree", "棕榈树", True),
    ("cactus", "仙人掌", True),
    ("leaf", "树叶", True),
    ("kite", "风筝", True),
    ("cake", "蛋糕", False),
    ("lollipop", "棒棒糖", True),
    # 51-60: Food, sea animals, birds
    ("candy", "糖果", False),
    ("pizza", "披萨", True),
    ("donut", "甜甜圈", False),
    ("tv", "电视", False),
    ("shark", "鲨鱼", True),
    ("lightbulb", "灯泡", False),
    ("octopus", "章鱼", False),
    ("crab", "螃蟹", False),
    ("sea turtle", "海龟", True),
    ("duck", "鸭子", True),
    # 61-70: Animals & insects
    ("dog", "小狗", True),
    ("pig", "小猪", True),
    ("bear", "小熊", False),
    ("elephant", "大象", True),
    ("frog", "青蛙", False),
    ("snake", "蛇", True),
    ("snail", "蜗牛", True),
    ("bee", "蜜蜂", True),
    ("spider", "蜘蛛", False),
    ("bus", "公交车", True),
    # 71-80: Vehicles & buildings
    ("truck", "卡车", True),
    ("helicopter", "直升机", True),
    ("rocket", "火箭", False),
    ("ship", "轮船", True),
    ("submarine", "潜水艇", True),
    ("train", "火车", True),
    ("hot air balloon", "热气球", False),
    ("castle", "城堡", False),
    ("tent", "帐篷", True),
    ("bridge", "桥", False),
    # 81-90: Home & wearables
    ("bed", "床", True),
    ("couch", "沙发", False),
    ("door", "门", True),
    ("ladder", "梯子", False),
    ("table lamp", "台灯", False),
    ("vase", "花瓶", False),
    ("wineglass", "高脚杯", False),
    ("hand", "手", True),
    ("hat", "帽子", True),
    ("crown", "皇冠", False),
    # 91-100: Clothes, tools, instruments
    ("t-shirt", "T恤衫", False),
    ("pants", "裤子", False),
    ("shoe", "鞋子", True),
    ("guitar", "吉他", True),
    ("pencil", "铅笔", True),
    ("scissors", "剪刀", True),
    ("key", "钥匙", True),
    ("hammer", "锤子", True),
    ("sword", "宝剑", False),
    ("camera", "照相机", True),
]

CATEGORY_CN: Dict[str, str] = {en: cn for en, cn, _ in CATEGORIES}
CATEGORY_ASYM: Dict[str, bool] = {en: asym for en, _, asym in CATEGORIES}


def _new_tpl() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("L", (240, 240), 255)
    return img, ImageDraw.Draw(img)


def _star_pts(
    cx: float, cy: float, r_out: float, r_in: float, n: int = 5, rot: float = -math.pi / 2
) -> List[Tuple[float, float]]:
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def build_template_images() -> List[Tuple[str, Image.Image]]:
    """Generate multi-style hand-drawn stroke templates for all 100 categories."""
    T: List[Tuple[str, Image.Image]] = []
    W = 6

    def add(label: str, im: Image.Image) -> None:
        T.append((label, im))

    # 1. fish
    for body_h, tail_w, has_gill, crossed in [
        (38, 46, True, True),
        (48, 42, True, False),
        (32, 52, True, True),
        (52, 38, False, False),
    ]:
        im, d = _new_tpl()
        if crossed:
            d.line([(35, 120), (50, 120 - body_h), (105, 120 - body_h), (155, 120), (205, 120 - tail_w)], fill=0, width=W)
            d.line([(35, 120), (50, 120 + body_h), (105, 120 + body_h), (155, 120), (205, 120 + tail_w)], fill=0, width=W)
            d.line([(205, 120 - tail_w), (205, 120 + tail_w)], fill=0, width=W)
        else:
            d.ellipse([35, 120 - body_h, 160, 120 + body_h], outline=0, width=W)
            d.polygon([(156, 120), (205, 120 - tail_w), (205, 120 + tail_w)], outline=0, width=W)
        if has_gill:
            d.line([(72, 120 - body_h + 2), (82, 120 + body_h + 10)], fill=0, width=W)
        add("fish", im)

    # 2. sun
    for r_in, r1, r2, n_rays in [(44, 54, 88, 8), (50, 56, 86, 12), (40, 46, 90, 10)]:
        im, d = _new_tpl()
        d.ellipse([120 - r_in, 120 - r_in, 120 + r_in, 120 + r_in], outline=0, width=W)
        for i in range(n_rays):
            a = i * 2 * math.pi / n_rays
            d.line([(120 + r1 * math.cos(a), 120 + r1 * math.sin(a)), (120 + r2 * math.cos(a), 120 + r2 * math.sin(a))], fill=0, width=W)
        add("sun", im)

    # 3. star
    for r_in in (34, 42):
        im, d = _new_tpl()
        d.polygon(_star_pts(120, 120, 90, r_in), outline=0, width=W)
        add("star", im)
    im, d = _new_tpl()
    outer = [(120 + 90 * math.cos(-math.pi / 2 + i * 2 * math.pi / 5), 120 + 90 * math.sin(-math.pi / 2 + i * 2 * math.pi / 5)) for i in range(5)]
    d.line([outer[0], outer[2], outer[4], outer[1], outer[3], outer[0]], fill=0, width=W)
    add("star", im)

    # 4. heart
    for sx, sy in [(1.0, 1.0), (1.12, 0.92)]:
        im, d = _new_tpl()
        pts = [
            (
                120 + 16 * (math.sin(math.radians(deg)) ** 3) * 4.8 * sx,
                115 - (13 * math.cos(math.radians(deg)) - 5 * math.cos(math.radians(2 * deg)) - 2 * math.cos(math.radians(3 * deg)) - math.cos(math.radians(4 * deg))) * 4.8 * sy,
            )
            for deg in range(0, 361, 5)
        ]
        d.line(pts, fill=0, width=W)
        add("heart", im)

    # 5. apple
    for leaf in (True, False):
        im, d = _new_tpl()
        d.arc([46, 68, 126, 195], 70, 295, fill=0, width=W)
        d.arc([114, 68, 194, 195], 245, 110, fill=0, width=W)
        d.arc([95, 65, 145, 95], 0, 180, fill=0, width=W)
        d.arc([98, 180, 142, 200], 180, 360, fill=0, width=W)
        d.line([(120, 76), (128, 42)], fill=0, width=W)
        if leaf:
            d.ellipse([126, 46, 162, 66], outline=0, width=W)
        add("apple", im)

    # 6. flower
    for n_petals, has_stem in [(5, True), (6, True), (5, False)]:
        im, d = _new_tpl()
        cy = 90 if has_stem else 120
        for i in range(n_petals):
            a = i * 2 * math.pi / n_petals
            px, py = 120 + 36 * math.cos(a), cy + 36 * math.sin(a)
            d.ellipse([px - 25, py - 25, px + 25, py + 25], outline=0, width=W)
        d.ellipse([102, cy - 18, 138, cy + 18], fill=255, outline=0, width=W)
        if has_stem:
            d.line([(120, cy + 48), (120, 212)], fill=0, width=W)
            d.ellipse([84, 156, 120, 176], outline=0, width=W)
            d.ellipse([120, 146, 156, 166], outline=0, width=W)
        add("flower", im)

    # 7. tree (broadleaf)
    im, d = _new_tpl()
    d.rectangle([104, 132, 136, 210], outline=0, width=W)
    for cx, cy, r in [(120, 72, 38), (88, 102, 34), (152, 102, 34), (120, 108, 36)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255, outline=0, width=W)
    d.arc([84, 42, 156, 108], 180, 360, fill=0, width=W)
    add("tree", im)
    im, d = _new_tpl()
    d.line([(106, 140), (102, 212)], fill=0, width=W)
    d.line([(134, 140), (138, 212)], fill=0, width=W)
    d.line([(96, 212), (144, 212)], fill=0, width=W)
    d.ellipse([62, 36, 178, 146], outline=0, width=W)
    add("tree", im)

    # 8. house
    for has_door, overhang in [(True, 16), (False, 12)]:
        im, d = _new_tpl()
        d.rectangle([58, 108, 182, 204], outline=0, width=W)
        d.polygon([(120, 42), (58 - overhang, 108), (182 + overhang, 108)], outline=0, width=W)
        if has_door:
            d.rectangle([104, 152, 136, 204], outline=0, width=W)
            d.rectangle([72, 126, 94, 148], outline=0, width=W)
        add("house", im)

    # 9. car
    for sedan in (True, False):
        im, d = _new_tpl()
        if sedan:
            d.polygon([(34, 156), (34, 122), (68, 120), (92, 86), (156, 86), (182, 120), (208, 124), (208, 156)], outline=0, width=W)
            d.line([(96, 120), (176, 120)], fill=0, width=W)
        else:
            d.rectangle([38, 116, 204, 158], outline=0, width=W)
            d.rectangle([74, 82, 168, 116], outline=0, width=W)
        d.ellipse([54, 140, 96, 182], fill=255, outline=0, width=W)
        d.ellipse([148, 140, 190, 182], fill=255, outline=0, width=W)
        add("car", im)

    # 10. bicycle
    for style in (0, 1):
        im, d = _new_tpl()
        d.ellipse([30, 116, 98, 184], outline=0, width=W)
        d.ellipse([142, 116, 210, 184], outline=0, width=W)
        d.line([(64, 150), (112, 150), (152, 104), (92, 104), (64, 150)], fill=0, width=W)
        d.line([(176, 150), (152, 104), (144, 82), (164, 80)], fill=0, width=W)
        if style == 0:
            d.line([(112, 150), (92, 104), (84, 90)], fill=0, width=W)
            d.line([(74, 90), (98, 90)], fill=0, width=W)
        add("bicycle", im)

    # 11. airplane
    for orient in ("horiz", "full"):
        im, d = _new_tpl()
        if orient == "horiz":
            d.ellipse([32, 104, 208, 136], outline=0, width=W)
            d.polygon([(98, 106), (132, 42), (146, 42), (134, 106)], fill=255, outline=0, width=W)
            d.polygon([(98, 134), (132, 198), (146, 198), (134, 134)], fill=255, outline=0, width=W)
            d.polygon([(184, 108), (204, 76), (212, 76), (202, 112)], outline=0, width=W)
        else:
            d.polygon([(40, 120), (96, 108), (134, 44), (150, 48), (132, 108), (188, 108), (204, 82), (210, 86), (198, 120), (210, 154), (204, 158), (188, 132), (132, 132), (150, 192), (134, 196), (96, 132)], outline=0, width=W)
        add("airplane", im)

    # 12. sailboat
    for double_sail in (True, False):
        im, d = _new_tpl()
        d.polygon([(42, 162), (198, 162), (172, 196), (68, 196)], outline=0, width=W)
        d.line([(120, 42), (120, 162)], fill=0, width=W)
        d.polygon([(120, 46), (182, 148), (120, 148)], outline=0, width=W)
        if double_sail:
            d.polygon([(120, 58), (64, 148), (120, 148)], outline=0, width=W)
        add("sailboat", im)

    # 13. umbrella
    for scalloped in (False, True):
        im, d = _new_tpl()
        d.arc([38, 46, 202, 186], 180, 360, fill=0, width=W)
        if scalloped:
            for x0, x1 in [(38, 93), (93, 147), (147, 202)]:
                d.arc([x0, 104, x1, 132], 180, 360, fill=0, width=W)
        else:
            d.line([(38, 116), (202, 116)], fill=0, width=W)
        d.line([(120, 38), (120, 188)], fill=0, width=W)
        d.arc([120, 170, 152, 206], 0, 180, fill=0, width=W)
        add("umbrella", im)

    # 14. cup
    for tapered in (False, True):
        im, d = _new_tpl()
        if not tapered:
            d.rectangle([56, 68, 160, 192], outline=0, width=W)
        else:
            d.polygon([(52, 68), (164, 68), (150, 192), (66, 192)], outline=0, width=W)
        d.arc([140, 92, 198, 166], 270, 90, fill=0, width=W)
        add("cup", im)

    # 15. book
    im, d = _new_tpl()
    d.rectangle([42, 62, 120, 186], outline=0, width=W)
    d.rectangle([120, 62, 198, 186], outline=0, width=W)
    for ly in (92, 118, 144):
        d.line([(58, ly), (104, ly)], fill=0, width=W - 1)
        d.line([(136, ly), (182, ly)], fill=0, width=W - 1)
    add("book", im)
    im, d = _new_tpl()
    d.rectangle([62, 44, 178, 198], outline=0, width=W)
    d.line([(82, 44), (82, 198)], fill=0, width=W)
    d.rectangle([104, 74, 156, 108], outline=0, width=W - 1)
    add("book", im)

    # 16. glasses
    for round_lens in (True, False):
        im, d = _new_tpl()
        if round_lens:
            d.ellipse([34, 92, 104, 162], outline=0, width=W)
            d.ellipse([136, 92, 206, 162], outline=0, width=W)
        else:
            d.rectangle([34, 96, 104, 156], outline=0, width=W)
            d.rectangle([136, 96, 206, 156], outline=0, width=W)
        d.arc([102, 112, 138, 138], 180, 360, fill=0, width=W)
        d.line([(34, 118), (16, 100)], fill=0, width=W)
        d.line([(206, 118), (224, 100)], fill=0, width=W)
        add("glasses", im)

    # 17. clock
    for bells in (True, False):
        im, d = _new_tpl()
        d.ellipse([52, 60, 188, 196], outline=0, width=W)
        d.line([(120, 128), (120, 82)], fill=0, width=W)
        d.line([(120, 128), (158, 128)], fill=0, width=W)
        if bells:
            d.arc([44, 38, 92, 82], 160, 350, fill=0, width=W)
            d.arc([148, 38, 196, 82], 190, 20, fill=0, width=W)
            d.line([(76, 190), (62, 212)], fill=0, width=W)
            d.line([(164, 190), (178, 212)], fill=0, width=W)
        add("clock", im)

    # 18. moon
    for offset in (34, 44):
        im, d = _new_tpl()
        pts = [(128 - 78 * math.cos(math.radians(deg)), 120 + 78 * math.sin(math.radians(deg))) for deg in range(-125, 126, 5)]
        pts += [(128 + offset - 62 * math.cos(math.radians(deg)), 120 + 70 * math.sin(math.radians(deg))) for deg in range(125, -126, -5)]
        pts.append(pts[0])
        d.line(pts, fill=0, width=W)
        add("moon", im)

    # 19. cloud
    for flat_bottom in (True, False):
        im, d = _new_tpl()
        if flat_bottom:
            d.line([(54, 164), (188, 164)], fill=0, width=W)
            d.arc([34, 108, 94, 164], 90, 300, fill=0, width=W)
            d.arc([72, 74, 146, 142], 165, 355, fill=0, width=W)
            d.arc([126, 90, 184, 148], 200, 30, fill=0, width=W)
            d.arc([152, 112, 206, 164], 250, 90, fill=0, width=W)
        else:
            for cx, cy, r in [(74, 132, 32), (112, 102, 38), (156, 116, 34), (172, 142, 26), (118, 146, 34)]:
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255, outline=0, width=W)
            d.ellipse([70, 102, 174, 162], fill=255)
        add("cloud", im)

    # 20. butterfly
    for ant in (True, False):
        im, d = _new_tpl()
        d.ellipse([40, 54, 114, 124], outline=0, width=W)
        d.ellipse([126, 54, 200, 124], outline=0, width=W)
        d.ellipse([54, 120, 114, 184], outline=0, width=W)
        d.ellipse([126, 120, 186, 184], outline=0, width=W)
        d.ellipse([112, 72, 128, 176], fill=255, outline=0, width=W)
        if ant:
            d.line([(116, 72), (96, 40)], fill=0, width=W)
            d.line([(124, 72), (144, 40)], fill=0, width=W)
        add("butterfly", im)

    # 21. bird
    im, d = _new_tpl()
    d.ellipse([74, 102, 168, 162], outline=0, width=W)
    d.ellipse([52, 72, 102, 120], fill=255, outline=0, width=W)
    d.polygon([(52, 92), (28, 98), (52, 106)], outline=0, width=W)
    d.polygon([(166, 124), (204, 108), (196, 138)], outline=0, width=W)
    d.line([(112, 162), (108, 198)], fill=0, width=W)
    d.line([(134, 162), (138, 198)], fill=0, width=W)
    add("bird", im)
    im, d = _new_tpl()
    d.arc([34, 88, 122, 168], 200, 355, fill=0, width=W)
    d.arc([118, 88, 206, 168], 185, 340, fill=0, width=W)
    add("bird", im)

    # 22. cat
    for whiskers in (True, False):
        im, d = _new_tpl()
        d.ellipse([56, 82, 184, 192], outline=0, width=W)
        d.polygon([(64, 104), (56, 46), (102, 84)], fill=255, outline=0, width=W)
        d.polygon([(176, 104), (184, 46), (138, 84)], fill=255, outline=0, width=W)
        d.ellipse([88, 120, 98, 130], fill=0)
        d.ellipse([142, 120, 152, 130], fill=0)
        d.polygon([(114, 142), (126, 142), (120, 150)], outline=0, width=W - 1)
        if whiskers:
            for wy0, wy1 in [(138, 144), (156, 154)]:
                d.line([(38, wy0), (78, wy1)], fill=0, width=W - 1)
                d.line([(162, wy1), (202, wy0)], fill=0, width=W - 1)
        add("cat", im)

    # 23. rabbit
    for detail in (True, False):
        im, d = _new_tpl()
        d.ellipse([82, 24, 114, 124], outline=0, width=W)
        d.ellipse([126, 24, 158, 124], outline=0, width=W)
        d.ellipse([64, 106, 176, 204], fill=255, outline=0, width=W)
        if detail:
            d.ellipse([94, 142, 104, 152], fill=0)
            d.ellipse([136, 142, 146, 152], fill=0)
            d.line([(112, 170), (120, 162), (128, 170)], fill=0, width=W - 1)
        add("rabbit", im)

    # 24. snowman
    for arms in (True, False):
        im, d = _new_tpl()
        d.ellipse([66, 110, 174, 212], outline=0, width=W)
        d.ellipse([82, 44, 158, 118], fill=255, outline=0, width=W)
        d.ellipse([104, 70, 110, 76], fill=0)
        d.ellipse([130, 70, 136, 76], fill=0)
        if arms:
            d.line([(70, 142), (34, 116)], fill=0, width=W)
            d.line([(170, 142), (206, 116)], fill=0, width=W)
        add("snowman", im)

    # 25. ice cream
    for scoops in (1, 2):
        im, d = _new_tpl()
        d.polygon([(78, 112), (162, 112), (120, 212)], outline=0, width=W)
        d.arc([72, 52, 168, 146], 175, 5, fill=0, width=W)
        if scoops == 2:
            d.arc([84, 26, 156, 88], 180, 360, fill=0, width=W)
        add("ice cream", im)

    # 26. mushroom
    for spots in (True, False):
        im, d = _new_tpl()
        d.rectangle([96, 124, 144, 204], outline=0, width=W)
        d.chord([40, 46, 200, 198], 180, 360, fill=255, outline=0, width=W)
        if spots:
            d.ellipse([78, 76, 102, 100], outline=0, width=W - 1)
            d.ellipse([134, 68, 160, 94], outline=0, width=W - 1)
        add("mushroom", im)

    # 27. balloon
    for wavy in (True, False):
        im, d = _new_tpl()
        d.ellipse([68, 28, 172, 142], outline=0, width=W)
        d.polygon([(120, 142), (112, 152), (128, 152)], outline=0, width=W - 1)
        if wavy:
            d.line([(120, 152), (108, 174), (130, 194), (114, 216)], fill=0, width=W)
        else:
            d.line([(120, 152), (120, 216)], fill=0, width=W)
        add("balloon", im)

    # 28. face
    for eye_circle in (True, False):
        im, d = _new_tpl()
        d.ellipse([44, 44, 196, 196], outline=0, width=W)
        if eye_circle:
            d.ellipse([82, 88, 102, 108], outline=0, width=W)
            d.ellipse([138, 88, 158, 108], outline=0, width=W)
        else:
            d.arc([80, 88, 106, 112], 180, 360, fill=0, width=W)
            d.arc([134, 88, 160, 112], 180, 360, fill=0, width=W)
        d.arc([80, 106, 160, 172], 15, 165, fill=0, width=W)
        add("face", im)

    # 29. chair
    for bar in (False, True):
        im, d = _new_tpl()
        d.line([(74, 38), (74, 206)], fill=0, width=W)
        d.line([(74, 132), (168, 132)], fill=0, width=W)
        d.line([(168, 132), (168, 206)], fill=0, width=W)
        if bar:
            d.rectangle([74, 44, 92, 132], outline=0, width=W)
            d.line([(100, 132), (100, 206)], fill=0, width=W)
        add("chair", im)

    # 30. table
    for top_box in (True, False):
        im, d = _new_tpl()
        if top_box:
            d.rectangle([36, 78, 204, 102], outline=0, width=W)
            d.line([(56, 102), (56, 198)], fill=0, width=W)
            d.line([(184, 102), (184, 198)], fill=0, width=W)
        else:
            d.line([(36, 86), (204, 86)], fill=0, width=W)
            d.line([(56, 86), (56, 198)], fill=0, width=W)
            d.line([(184, 86), (184, 198)], fill=0, width=W)
            d.line([(82, 86), (82, 178)], fill=0, width=W - 1)
            d.line([(158, 86), (158, 178)], fill=0, width=W - 1)
        add("table", im)

    # 31. rainbow (彩虹): nested concentric arches (+ optional end clouds)
    for n_arcs, clouds in [(3, False), (4, False), (3, True)]:
        im, d = _new_tpl()
        for k in range(n_arcs):
            pad = 28 + k * 16
            d.arc([pad, 52 + k * 14, 240 - pad, 260 - k * 10], 180, 360, fill=0, width=W)
        if clouds:
            d.ellipse([18, 146, 78, 186], fill=255, outline=0, width=W - 1)
            d.ellipse([162, 146, 222, 186], fill=255, outline=0, width=W - 1)
        else:
            d.line([(28, 156), (28 + (n_arcs - 1) * 16, 156)], fill=0, width=W)
            d.line([(212 - (n_arcs - 1) * 16, 156), (212, 156)], fill=0, width=W)
        add("rainbow", im)

    # 32. lightning (闪电): classic jagged bolt polygon & single-line zigzag
    im, d = _new_tpl()
    d.polygon([(136, 26), (68, 126), (118, 126), (94, 214), (174, 106), (124, 106)], outline=0, width=W)
    add("lightning", im)
    im, d = _new_tpl()
    d.line([(142, 28), (82, 118), (138, 118), (88, 212)], fill=0, width=W + 1)
    add("lightning", im)

    # 33. mountain (大山): twin peaks with snow ridge
    for snow in (True, False):
        im, d = _new_tpl()
        d.polygon([(24, 192), (94, 62), (146, 162), (176, 94), (218, 192)], outline=0, width=W)
        if snow:
            d.line([(75, 98), (90, 108), (102, 96), (114, 102)], fill=0, width=W - 1)
        add("mountain", im)

    # 34. fire (火焰): multi-tongue flame
    for inner in (True, False):
        im, d = _new_tpl()
        d.polygon([(120, 28), (156, 92), (174, 74), (186, 142), (164, 198), (120, 210), (76, 198), (56, 140), (74, 86), (92, 104)], outline=0, width=W)
        if inner:
            d.polygon([(120, 104), (146, 156), (120, 196), (94, 156)], outline=0, width=W - 1)
        add("fire", im)

    # 35. snowflake (雪花): 6-arm radial crystal with V-branches
    for branches in (1, 2):
        im, d = _new_tpl()
        for i in range(6):
            a = i * math.pi / 3
            ca, sa = math.cos(a), math.sin(a)
            d.line([(120, 120), (120 + 88 * ca, 120 + 88 * sa)], fill=0, width=W - 1)
            for dist in ([56] if branches == 1 else [42, 66]):
                bx, by = 120 + dist * ca, 120 + dist * sa
                for da in (-0.65, 0.65):
                    d.line([(bx, by), (bx + 22 * math.cos(a + da), by + 22 * math.sin(a + da))], fill=0, width=W - 1)
        add("snowflake", im)

    # 36. banana (香蕉): thick curved crescent with blunt stem tip
    for tilt in (0, 1):
        im, d = _new_tpl()
        pts_out = [(52, 62 + tilt * 12), (72, 138), (124, 184), (194, 188)]
        pts_in = [(66, 56 + tilt * 12), (96, 118), (138, 152), (194, 168)]
        d.line(pts_out, fill=0, width=W)
        d.line(pts_in, fill=0, width=W)
        d.line([pts_out[0], (56, 42), pts_in[0]], fill=0, width=W)
        d.line([pts_out[-1], pts_in[-1]], fill=0, width=W)
        add("banana", im)

    # 37. strawberry (草莓): berry cone + leafy crown + seed dots
    for seeds in (True, False):
        im, d = _new_tpl()
        d.polygon([(62, 86), (178, 86), (168, 138), (120, 206), (72, 138)], outline=0, width=W)
        d.polygon([(82, 86), (102, 62), (120, 82), (138, 62), (158, 86), (120, 102)], fill=255, outline=0, width=W - 1)
        d.line([(120, 66), (120, 42)], fill=0, width=W)
        if seeds:
            for sx, sy in [(98, 124), (142, 124), (120, 146), (104, 166), (136, 166), (120, 182)]:
                d.ellipse([sx - 3, sy - 4, sx + 3, sy + 4], fill=0)
        add("strawberry", im)

    # 38. watermelon (西瓜): D-wedge semicircle + double rind + seeds
    for upright in (True, False):
        im, d = _new_tpl()
        if upright:
            d.chord([32, 24, 208, 196], 0, 180, outline=0, width=W)
            d.arc([48, 38, 192, 180], 10, 170, fill=0, width=W - 1)
            for sx, sy in [(90, 132), (120, 142), (150, 132), (106, 156), (136, 156)]:
                d.ellipse([sx - 3, sy - 5, sx + 3, sy + 5], fill=0)
        else:
            d.polygon([(120, 46), (44, 184), (196, 184)], outline=0, width=W)
            d.arc([42, 156, 198, 204], 0, 180, fill=0, width=W)
            for sx, sy in [(120, 104), (104, 138), (136, 138), (120, 160)]:
                d.ellipse([sx - 3, sy - 4, sx + 3, sy + 4], fill=0)
        add("watermelon", im)

    # 39. grapes (葡萄): pyramid cluster of round berries + top T-stem
    for rows in (3, 4):
        im, d = _new_tpl()
        d.line([(120, 36), (120, 68)], fill=0, width=W)
        d.line([(92, 42), (148, 42)], fill=0, width=W)
        r = 18 if rows == 4 else 21
        for row in range(rows):
            cnt = rows - row
            y = 84 + row * int(r * 1.65)
            x_start = 120 - (cnt - 1) * r
            for c in range(cnt):
                cx = x_start + c * 2 * r
                d.ellipse([cx - r, y - r, cx + r, y + r], outline=0, width=W - 1)
        add("grapes", im)

    # 40. pear (梨): narrow top neck + wide round bottom + stem
    for leaf in (True, False):
        im, d = _new_tpl()
        d.ellipse([64, 106, 176, 208], outline=0, width=W)
        d.ellipse([86, 58, 154, 132], fill=255, outline=0, width=W)
        d.ellipse([72, 108, 168, 196], fill=255)
        d.arc([64, 106, 176, 208], 335, 205, fill=0, width=W)
        d.line([(120, 58), (126, 32)], fill=0, width=W)
        if leaf:
            d.ellipse([126, 36, 158, 54], outline=0, width=W - 1)
        add("pear", im)

    # 41. cherry (樱桃): two round cherries joined by inverted-V stems
    for leaf in (True, False):
        im, d = _new_tpl()
        d.ellipse([44, 136, 108, 200], outline=0, width=W)
        d.ellipse([132, 142, 196, 206], outline=0, width=W)
        d.line([(78, 136), (128, 44), (164, 142)], fill=0, width=W)
        if leaf:
            d.ellipse([128, 42, 176, 68], outline=0, width=W - 1)
        add("cherry", im)

    # 42. pineapple (菠萝): oval with diagonal crosshatch + spiky crown
    im, d = _new_tpl()
    d.polygon([(120, 26), (104, 78), (82, 38), (94, 84), (146, 84), (158, 38), (136, 78)], outline=0, width=W - 1)
    d.ellipse([66, 80, 174, 210], fill=255, outline=0, width=W)
    for off in (-25, 0, 25):
        d.line([(78, 125 + off), (162, 165 + off)], fill=0, width=W - 2)
        d.line([(162, 125 + off), (78, 165 + off)], fill=0, width=W - 2)
    add("pineapple", im)

    # 43. carrot (胡萝卜): tall pointed root cone + leafy top + ridges
    for diag in (False, True):
        im, d = _new_tpl()
        d.polygon([(86, 82), (154, 82), (120, 214)], outline=0, width=W)
        d.line([(120, 82), (120, 32)], fill=0, width=W)
        d.line([(120, 82), (92, 38)], fill=0, width=W)
        d.line([(120, 82), (148, 38)], fill=0, width=W)
        d.line([(96, 114), (124, 114)], fill=0, width=W - 1)
        d.line([(114, 146), (138, 146)], fill=0, width=W - 1)
        if diag:
            im = im.rotate(-22, fillcolor=255)
        add("carrot", im)

    # 44. pine tree (松树): multi-tier triangle Christmas/evergreen tree
    for tiers in (2, 3):
        im, d = _new_tpl()
        d.rectangle([106, 172, 134, 214], outline=0, width=W)
        if tiers == 2:
            d.polygon([(120, 34), (66, 112), (174, 112)], outline=0, width=W)
            d.polygon([(120, 88), (50, 172), (190, 172)], fill=255, outline=0, width=W)
        else:
            d.polygon([(120, 28), (76, 86), (164, 86)], outline=0, width=W)
            d.polygon([(120, 70), (62, 130), (178, 130)], fill=255, outline=0, width=W)
            d.polygon([(120, 112), (48, 172), (192, 172)], fill=255, outline=0, width=W)
        add("pine tree", im)

    # 45. palm tree (棕榈树): curved slender trunk + radial drooping fronds
    im, d = _new_tpl()
    d.arc([84, 72, 168, 236], 195, 340, fill=0, width=W + 2)
    top_x, top_y = 128, 76
    for ex, ey in [(52, 92), (62, 56), (100, 36), (164, 38), (198, 66), (194, 102)]:
        mx, my = (top_x + ex) / 2, min(top_y, ey) - 16
        d.line([(top_x, top_y), (mx, my), (ex, ey)], fill=0, width=W)
    add("palm tree", im)

    # 46. cactus (仙人掌): central column + asymmetric L-shaped cactus arms
    for pot in (False, True):
        im, d = _new_tpl()
        bot = 172 if pot else 208
        d.rounded_rectangle([102, 42, 138, bot], radius=16, outline=0, width=W)
        d.line([(102, 126), (68, 126), (68, 82)], fill=0, width=W + 2)
        d.line([(138, 108), (172, 108), (172, 66)], fill=0, width=W + 2)
        if pot:
            d.polygon([(86, 172), (154, 172), (144, 212), (96, 212)], outline=0, width=W)
        add("cactus", im)

    # 47. leaf (树叶): pointed almond blade + central midrib + veins
    for tilt in (0, -28):
        im, d = _new_tpl()
        d.arc([38, 30, 202, 194], 15, 165, fill=0, width=W)
        d.arc([38, 46, 202, 210], 195, 345, fill=0, width=W)
        d.line([(36, 120), (206, 120)], fill=0, width=W)
        for vx in (88, 124, 158):
            d.line([(vx, 120), (vx + 18, 92)], fill=0, width=W - 1)
            d.line([(vx, 120), (vx + 18, 148)], fill=0, width=W - 1)
        if tilt:
            im = im.rotate(tilt, fillcolor=255)
        add("leaf", im)

    # 48. kite (风筝): diamond + internal cross + wavy ribbon tail
    im, d = _new_tpl()
    d.polygon([(120, 26), (184, 96), (120, 166), (56, 96)], outline=0, width=W)
    d.line([(120, 26), (120, 166)], fill=0, width=W - 1)
    d.line([(56, 96), (184, 96)], fill=0, width=W - 1)
    d.line([(120, 166), (138, 188), (112, 206), (134, 222)], fill=0, width=W)
    add("kite", im)

    # 49. cake (蛋糕): tiered birthday cake + candles
    for tiers in (1, 2):
        im, d = _new_tpl()
        d.rectangle([48, 128, 192, 198], outline=0, width=W)
        d.line([(48, 156), (192, 156)], fill=0, width=W - 1)
        if tiers == 2:
            d.rectangle([74, 84, 166, 128], outline=0, width=W)
            top_y = 84
            xs = (98, 120, 142)
        else:
            top_y = 128
            xs = (84, 120, 156)
        for cx in xs:
            d.line([(cx, top_y), (cx, top_y - 28)], fill=0, width=W)
            d.ellipse([cx - 5, top_y - 42, cx + 5, top_y - 28], outline=0, width=W - 2)
        add("cake", im)

    # 50. lollipop (棒棒糖): circle with spiral + straight stick below
    im, d = _new_tpl()
    d.ellipse([68, 32, 172, 136], outline=0, width=W)
    pts = []
    for deg in range(0, 620, 15):
        r = deg / 620.0 * 38
        a = math.radians(deg)
        pts.append((120 + r * math.cos(a), 84 + r * math.sin(a)))
    d.line(pts, fill=0, width=W - 1)
    d.line([(120, 136), (120, 216)], fill=0, width=W)
    add("lollipop", im)

    # 51. candy (糖果): wrapped candy oval + left/right bowtie triangles
    im, d = _new_tpl()
    d.ellipse([74, 82, 166, 158], outline=0, width=W)
    d.polygon([(74, 120), (32, 84), (32, 156)], outline=0, width=W)
    d.polygon([(166, 120), (208, 84), (208, 156)], outline=0, width=W)
    add("candy", im)

    # 52. pizza (披萨): pizza wedge slice with crust band + round toppings
    im, d = _new_tpl()
    d.polygon([(52, 64), (192, 86), (98, 206)], outline=0, width=W)
    d.line([(60, 80), (180, 99)], fill=0, width=W - 1)
    for px, py in [(106, 108), (138, 118), (112, 148)]:
        d.ellipse([px - 10, py - 10, px + 10, py + 10], outline=0, width=W - 1)
    add("pizza", im)

    # 53. donut (甜甜圈): concentric thick ring
    for icing in (False, True):
        im, d = _new_tpl()
        d.ellipse([44, 44, 196, 196], outline=0, width=W)
        d.ellipse([92, 92, 148, 148], outline=0, width=W)
        if icing:
            for sx, sy in [(82, 74), (154, 78), (168, 126), (72, 138), (122, 172)]:
                d.line([(sx - 6, sy), (sx + 6, sy + 4)], fill=0, width=W - 1)
        add("donut", im)

    # 54. tv (电视): screen box + V antenna on top
    im, d = _new_tpl()
    d.rounded_rectangle([42, 78, 198, 196], radius=12, outline=0, width=W)
    d.rectangle([56, 92, 166, 182], outline=0, width=W - 1)
    d.line([(120, 78), (84, 34)], fill=0, width=W)
    d.line([(120, 78), (156, 34)], fill=0, width=W)
    d.ellipse([176, 112, 186, 122], fill=0)
    d.ellipse([176, 138, 186, 148], fill=0)
    add("tv", im)

    # 55. shark (鲨鱼): sleek torpedo + tall dorsal triangle fin + crescent tail
    im, d = _new_tpl()
    d.polygon([(28, 132), (76, 104), (112, 104), (128, 56), (144, 106), (184, 122), (214, 88), (198, 132), (214, 174), (184, 142), (132, 154), (112, 180), (98, 154), (66, 152)], outline=0, width=W)
    d.ellipse([58, 120, 66, 128], fill=0)
    add("shark", im)

    # 56. lightbulb (灯泡): round bulb globe + screw base below
    im, d = _new_tpl()
    d.arc([62, 34, 178, 150], 135, 45, fill=0, width=W)
    d.line([(79, 133), (96, 164)], fill=0, width=W)
    d.line([(161, 133), (144, 164)], fill=0, width=W)
    d.rectangle([96, 164, 144, 202], outline=0, width=W)
    d.line([(96, 182), (144, 182)], fill=0, width=W - 1)
    d.line([(112, 164), (108, 114), (120, 124), (132, 114), (128, 164)], fill=0, width=W - 1)
    add("lightbulb", im)

    # 57. octopus (章鱼): big bulbous head + multiple wavy tentacles below
    im, d = _new_tpl()
    d.chord([68, 36, 172, 144], 165, 15, outline=0, width=W)
    d.ellipse([96, 82, 106, 92], fill=0)
    d.ellipse([134, 82, 144, 92], fill=0)
    for tx, dx in [(76, -34), (96, -18), (120, 0), (144, 18), (164, 34)]:
        d.line([(tx, 130), (tx + dx // 2, 174), (tx + dx, 206)], fill=0, width=W)
    add("octopus", im)

    # 58. crab (螃蟹): wide oval shell + two raised pincers + side legs
    im, d = _new_tpl()
    d.ellipse([66, 104, 174, 176], outline=0, width=W)
    d.line([(86, 110), (66, 72)], fill=0, width=W)
    d.arc([44, 42, 86, 84], 30, 310, fill=0, width=W)
    d.line([(154, 110), (174, 72)], fill=0, width=W)
    d.arc([154, 42, 196, 84], 230, 150, fill=0, width=W)
    for ly in (126, 144, 162):
        d.line([(66, ly), (34, ly + 16)], fill=0, width=W - 1)
        d.line([(174, ly), (206, ly + 16)], fill=0, width=W - 1)
    add("crab", im)

    # 59. sea turtle (海龟): top-down oval shell + head + 4 flippers
    im, d = _new_tpl()
    d.ellipse([72, 68, 168, 184], outline=0, width=W)
    d.ellipse([102, 30, 138, 70], outline=0, width=W)
    d.polygon([(74, 92), (34, 74), (44, 112)], outline=0, width=W)
    d.polygon([(166, 92), (206, 74), (196, 112)], outline=0, width=W)
    d.polygon([(78, 162), (46, 188), (68, 198)], outline=0, width=W)
    d.polygon([(162, 162), (194, 188), (172, 198)], outline=0, width=W)
    d.polygon([(120, 88), (144, 112), (136, 152), (104, 152), (96, 112)], outline=0, width=W - 2)
    add("sea turtle", im)

    # 60. duck (鸭子): floating duck profile (round head + bill + curved neck + boat body)
    im, d = _new_tpl()
    d.ellipse([54, 52, 106, 102], outline=0, width=W)
    d.polygon([(54, 72), (26, 78), (54, 88)], outline=0, width=W)
    d.chord([62, 96, 206, 192], 345, 195, fill=255, outline=0, width=W)
    d.line([(74, 98), (68, 136)], fill=0, width=W)
    d.line([(98, 98), (108, 126), (198, 122)], fill=0, width=W)
    add("duck", im)

    # 61. dog (小狗): standing 4-legged dog profile & floppy-ear dog head
    im, d = _new_tpl()
    d.rounded_rectangle([74, 106, 176, 154], radius=18, outline=0, width=W)
    d.ellipse([44, 68, 96, 116], fill=255, outline=0, width=W)
    d.rectangle([28, 86, 52, 106], fill=255, outline=0, width=W)
    d.ellipse([72, 78, 92, 118], outline=0, width=W - 1)
    for lx in (86, 104, 150, 168):
        d.line([(lx, 154), (lx, 202)], fill=0, width=W)
    d.line([(176, 114), (206, 86)], fill=0, width=W)
    add("dog", im)

    # 62. pig (小猪): round head + big oval nostrils snout + ears
    im, d = _new_tpl()
    d.polygon([(64, 86), (52, 48), (92, 66)], outline=0, width=W)
    d.polygon([(176, 86), (188, 48), (148, 66)], outline=0, width=W)
    d.ellipse([54, 62, 186, 194], fill=255, outline=0, width=W)
    d.ellipse([92, 124, 148, 164], outline=0, width=W)
    d.ellipse([104, 138, 112, 150], fill=0)
    d.ellipse([128, 138, 136, 150], fill=0)
    d.ellipse([88, 100, 98, 110], fill=0)
    d.ellipse([142, 100, 152, 110], fill=0)
    add("pig", im)

    # 63. bear (小熊): round head + two round corner ears + muzzle circle
    im, d = _new_tpl()
    d.ellipse([48, 46, 96, 94], outline=0, width=W)
    d.ellipse([144, 46, 192, 94], outline=0, width=W)
    d.ellipse([54, 64, 186, 196], fill=255, outline=0, width=W)
    d.ellipse([96, 130, 144, 174], outline=0, width=W - 1)
    d.ellipse([112, 138, 128, 150], fill=0)
    d.ellipse([90, 106, 100, 116], fill=0)
    d.ellipse([140, 106, 150, 116], fill=0)
    add("bear", im)

    # 64. elephant (大象): big side fan ears + long curved trunk
    im, d = _new_tpl()
    d.ellipse([26, 68, 92, 164], outline=0, width=W)
    d.ellipse([148, 68, 214, 164], outline=0, width=W)
    d.ellipse([72, 62, 168, 162], fill=255, outline=0, width=W)
    d.line([(106, 126), (106, 196), (138, 196), (138, 180)], fill=0, width=W)
    d.line([(134, 126), (134, 172)], fill=0, width=W)
    d.ellipse([96, 98, 104, 106], fill=0)
    d.ellipse([136, 98, 144, 106], fill=0)
    add("elephant", im)

    # 65. frog (青蛙): wide oval head + two big eyes protruding on top + wide smile
    im, d = _new_tpl()
    d.ellipse([46, 92, 194, 194], outline=0, width=W)
    d.ellipse([66, 54, 112, 100], fill=255, outline=0, width=W)
    d.ellipse([128, 54, 174, 100], fill=255, outline=0, width=W)
    d.ellipse([84, 72, 96, 84], fill=0)
    d.ellipse([144, 72, 156, 84], fill=0)
    d.arc([70, 116, 170, 172], 10, 170, fill=0, width=W)
    add("frog", im)

    # 66. snake (蛇): sinusoidal S-curve body + oval head + tongue
    im, d = _new_tpl()
    pts = [(120 + 62 * math.sin(t * 2.2 * math.pi), 46 + t * 156) for t in [i / 40.0 for i in range(41)]]
    d.line(pts, fill=0, width=W + 4)
    hx, hy = pts[0]
    d.ellipse([hx - 16, hy - 14, hx + 16, hy + 14], fill=255, outline=0, width=W)
    d.line([(hx, hy - 14), (hx, hy - 28)], fill=0, width=W - 2)
    add("snake", im)

    # 67. snail (蜗牛): coiled spiral shell + flat foot + two antenna stalks
    im, d = _new_tpl()
    d.ellipse([78, 62, 182, 166], outline=0, width=W)
    pts = [(130 + (deg / 540.0 * 36) * math.cos(math.radians(deg)), 114 + (deg / 540.0 * 36) * math.sin(math.radians(deg))) for deg in range(0, 545, 15)]
    d.line(pts, fill=0, width=W - 1)
    d.rounded_rectangle([36, 156, 198, 184], radius=14, fill=255, outline=0, width=W)
    d.line([(50, 156), (38, 118)], fill=0, width=W - 1)
    d.line([(64, 156), (58, 118)], fill=0, width=W - 1)
    add("snail", im)

    # 68. bee (蜜蜂): striped oval body + top pair of wings + stinger
    im, d = _new_tpl()
    d.ellipse([86, 46, 124, 108], outline=0, width=W)
    d.ellipse([118, 46, 156, 108], outline=0, width=W)
    d.ellipse([58, 96, 182, 168], fill=255, outline=0, width=W)
    for sx in (102, 126, 150):
        d.line([(sx, 98), (sx, 166)], fill=0, width=W)
    d.polygon([(182, 126), (206, 132), (182, 138)], fill=0)
    d.line([(68, 106), (50, 82)], fill=0, width=W - 1)
    add("bee", im)

    # 69. spider (蜘蛛): round body + 4 jointed legs per side
    im, d = _new_tpl()
    d.ellipse([88, 92, 152, 162], outline=0, width=W)
    d.ellipse([98, 64, 142, 102], fill=255, outline=0, width=W)
    for i, ly in enumerate((102, 118, 134, 150)):
        dy = (i - 1.5) * 26
        d.line([(88, ly), (52, ly + dy * 0.5), (32, ly + dy)], fill=0, width=W - 1)
        d.line([(152, ly), (188, ly + dy * 0.5), (208, ly + dy)], fill=0, width=W - 1)
    add("spider", im)

    # 70. bus (公交车): long rectangle body + row of windows + 2 wheels
    im, d = _new_tpl()
    d.rounded_rectangle([26, 76, 214, 162], radius=12, outline=0, width=W)
    for wx in (42, 86, 130, 174):
        d.rectangle([wx, 92, wx + 30, 122], outline=0, width=W - 1)
    d.ellipse([52, 144, 92, 184], fill=255, outline=0, width=W)
    d.ellipse([150, 144, 190, 184], fill=255, outline=0, width=W)
    add("bus", im)

    # 71. truck (卡车): shorter front cab + tall rectangular cargo box + wheels
    im, d = _new_tpl()
    d.rectangle([94, 66, 212, 156], outline=0, width=W)
    d.polygon([(30, 156), (30, 114), (54, 92), (94, 92), (94, 156)], outline=0, width=W)
    d.rectangle([48, 102, 82, 124], outline=0, width=W - 1)
    d.ellipse([48, 140, 86, 178], fill=255, outline=0, width=W)
    d.ellipse([152, 140, 190, 178], fill=255, outline=0, width=W)
    add("truck", im)

    # 72. helicopter (直升机): bubble cockpit + tail boom + wide top T-rotor + skids
    im, d = _new_tpl()
    d.ellipse([44, 90, 148, 162], outline=0, width=W)
    d.line([(148, 122), (208, 116)], fill=0, width=W + 1)
    d.line([(204, 96), (204, 136)], fill=0, width=W)
    d.line([(96, 90), (96, 62)], fill=0, width=W)
    d.line([(30, 62), (168, 62)], fill=0, width=W)
    d.line([(72, 162), (72, 184)], fill=0, width=W)
    d.line([(120, 162), (120, 184)], fill=0, width=W)
    d.line([(50, 184), (144, 184)], fill=0, width=W)
    add("helicopter", im)

    # 73. rocket (火箭): vertical pointed fuselage + round window + side tail fins
    im, d = _new_tpl()
    d.polygon([(120, 24), (154, 78), (154, 174), (86, 174), (86, 78)], outline=0, width=W)
    d.line([(86, 78), (154, 78)], fill=0, width=W - 1)
    d.ellipse([104, 102, 136, 134], outline=0, width=W)
    d.polygon([(86, 142), (56, 194), (86, 174)], outline=0, width=W)
    d.polygon([(154, 142), (184, 194), (154, 174)], outline=0, width=W)
    add("rocket", im)

    # 74. ship (轮船): wide hull + stepped cabin deck + smokestack chimney
    im, d = _new_tpl()
    d.polygon([(28, 146), (212, 146), (186, 192), (54, 192)], outline=0, width=W)
    d.rectangle([68, 108, 172, 146], outline=0, width=W)
    d.rectangle([104, 68, 132, 108], outline=0, width=W)
    for px in (86, 120, 154):
        d.ellipse([px - 6, 122, px + 6, 134], outline=0, width=W - 2)
    add("ship", im)

    # 75. submarine (潜水艇): cigar hull + conning tower + L-periscope
    im, d = _new_tpl()
    d.ellipse([32, 108, 204, 168], outline=0, width=W)
    d.rectangle([98, 78, 142, 110], fill=255, outline=0, width=W)
    d.line([(118, 78), (118, 48), (100, 48)], fill=0, width=W)
    d.line([(204, 122), (216, 154)], fill=0, width=W)
    d.line([(204, 154), (216, 122)], fill=0, width=W)
    for px in (76, 116, 156):
        d.ellipse([px - 9, 129, px + 9, 147], outline=0, width=W - 1)
    add("submarine", im)

    # 76. train (火车): locomotive with rear cab + boiler + front chimney + 3 wheels
    im, d = _new_tpl()
    d.rectangle([126, 68, 202, 160], outline=0, width=W)
    d.rectangle([48, 104, 126, 160], outline=0, width=W)
    d.rectangle([62, 66, 84, 104], outline=0, width=W)
    d.rectangle([144, 84, 184, 116], outline=0, width=W - 1)
    d.polygon([(48, 160), (26, 176), (48, 176)], outline=0, width=W)
    for wx in (72, 118, 168):
        d.ellipse([wx - 18, 152, wx + 18, 188], fill=255, outline=0, width=W)
    add("train", im)

    # 77. hot air balloon (热气球): large bulb + strings + square basket below
    im, d = _new_tpl()
    d.ellipse([62, 26, 178, 146], outline=0, width=W)
    d.arc([92, 26, 148, 146], 0, 360, fill=0, width=W - 2)
    d.line([(92, 140), (102, 176)], fill=0, width=W - 1)
    d.line([(148, 140), (138, 176)], fill=0, width=W - 1)
    d.rectangle([98, 176, 142, 212], outline=0, width=W)
    add("hot air balloon", im)

    # 78. castle (城堡): central wall + left & right towers with battlements + arch gate
    im, d = _new_tpl()
    d.rectangle([42, 74, 84, 198], outline=0, width=W)
    d.rectangle([156, 74, 198, 198], outline=0, width=W)
    d.rectangle([84, 106, 156, 198], outline=0, width=W)
    d.polygon([(63, 38), (38, 74), (88, 74)], outline=0, width=W)
    d.polygon([(177, 38), (152, 74), (202, 74)], outline=0, width=W)
    d.chord([102, 146, 138, 220], 180, 360, outline=0, width=W)
    add("castle", im)

    # 79. tent (帐篷): wide A-frame triangle + inner V doorway
    im, d = _new_tpl()
    d.polygon([(120, 46), (32, 192), (208, 192)], outline=0, width=W)
    d.polygon([(120, 114), (88, 192), (152, 192)], outline=0, width=W)
    d.line([(120, 46), (106, 28)], fill=0, width=W - 1)
    d.line([(120, 46), (134, 28)], fill=0, width=W - 1)
    add("tent", im)

    # 80. bridge (桥): horizontal deck + twin arches below + top railing
    im, d = _new_tpl()
    d.line([(24, 106), (216, 106)], fill=0, width=W)
    d.line([(24, 86), (216, 86)], fill=0, width=W - 1)
    for rx in range(44, 200, 28):
        d.line([(rx, 86), (rx, 106)], fill=0, width=W - 2)
    d.line([(24, 106), (24, 174)], fill=0, width=W)
    d.line([(120, 106), (120, 174)], fill=0, width=W)
    d.line([(216, 106), (216, 174)], fill=0, width=W)
    d.arc([24, 118, 120, 212], 180, 360, fill=0, width=W)
    d.arc([120, 118, 216, 212], 180, 360, fill=0, width=W)
    add("bridge", im)

    # 81. bed (床): tall headboard on left + horizontal mattress + pillow + short footboard
    im, d = _new_tpl()
    d.line([(36, 66), (36, 192)], fill=0, width=W + 1)
    d.line([(204, 112), (204, 192)], fill=0, width=W + 1)
    d.rectangle([36, 132, 204, 162], outline=0, width=W)
    d.rounded_rectangle([46, 110, 92, 132], radius=8, outline=0, width=W - 1)
    add("bed", im)

    # 82. couch (沙发): backrest + seat + symmetric left/right armrests
    im, d = _new_tpl()
    d.rounded_rectangle([54, 76, 186, 146], radius=12, outline=0, width=W)
    d.rounded_rectangle([32, 108, 64, 176], radius=12, fill=255, outline=0, width=W)
    d.rounded_rectangle([176, 108, 208, 176], radius=12, fill=255, outline=0, width=W)
    d.rectangle([64, 136, 176, 174], fill=255, outline=0, width=W)
    d.line([(120, 78), (120, 174)], fill=0, width=W - 1)
    d.line([(46, 176), (46, 194)], fill=0, width=W)
    d.line([(194, 176), (194, 194)], fill=0, width=W)
    add("couch", im)

    # 83. door (门): upright narrow rectangle + doorknob + panels
    for panels in (True, False):
        im, d = _new_tpl()
        d.rectangle([66, 30, 174, 210], outline=0, width=W)
        d.ellipse([146, 116, 160, 130], outline=0, width=W - 1)
        if panels:
            d.rectangle([84, 50, 156, 104], outline=0, width=W - 1)
            d.rectangle([84, 142, 156, 190], outline=0, width=W - 1)
        add("door", im)

    # 84. ladder (梯子): two long parallel rails + 5 horizontal rungs
    im, d = _new_tpl()
    d.line([(82, 26), (76, 214)], fill=0, width=W)
    d.line([(158, 26), (164, 214)], fill=0, width=W)
    for ry in (56, 88, 120, 152, 184):
        d.line([(80, ry), (160, ry)], fill=0, width=W)
    add("ladder", im)

    # 85. table lamp (台灯): trapezoid lampshade + thin stem + flat base
    im, d = _new_tpl()
    d.polygon([(82, 42), (158, 42), (184, 114), (56, 114)], outline=0, width=W)
    d.line([(120, 114), (120, 196)], fill=0, width=W)
    d.line([(82, 198), (158, 198)], fill=0, width=W + 2)
    add("table lamp", im)

    # 86. vase (花瓶): flared rim + curved narrow neck + bulbous belly + flat base
    im, d = _new_tpl()
    pts_l = [(88, 42), (102, 86), (66, 142), (76, 198)]
    pts_r = [(152, 42), (138, 86), (174, 142), (164, 198)]
    d.line(pts_l, fill=0, width=W)
    d.line(pts_r, fill=0, width=W)
    d.ellipse([88, 34, 152, 50], outline=0, width=W)
    d.line([(76, 198), (164, 198)], fill=0, width=W)
    add("vase", im)

    # 87. wineglass (高脚杯): U-bowl + long thin stem + flat foot
    im, d = _new_tpl()
    d.chord([72, 26, 168, 134], 0, 180, outline=0, width=W)
    d.line([(72, 40), (72, 80)], fill=0, width=W)
    d.line([(168, 40), (168, 80)], fill=0, width=W)
    d.line([(72, 40), (168, 40)], fill=0, width=W)
    d.line([(120, 134), (120, 202)], fill=0, width=W)
    d.line([(82, 202), (158, 202)], fill=0, width=W + 1)
    add("wineglass", im)

    # 88. hand (手): palm + 5 spread finger loops
    im, d = _new_tpl()
    pts = [
        (82, 202), (72, 148), (42, 116), (54, 102), (78, 124),
        (72, 56), (90, 54), (98, 112),
        (104, 34), (122, 34), (124, 108),
        (134, 42), (152, 46), (146, 112),
        (164, 66), (180, 74), (166, 136), (158, 202), (82, 202),
    ]
    d.line(pts, fill=0, width=W)
    add("hand", im)

    # 89. hat (帽子): wide flat/curved brim + rounded dome crown
    for top_hat in (False, True):
        im, d = _new_tpl()
        d.ellipse([26, 142, 214, 174], outline=0, width=W)
        if top_hat:
            d.rectangle([72, 62, 168, 156], fill=255, outline=0, width=W)
        else:
            d.chord([64, 68, 176, 232], 180, 360, fill=255, outline=0, width=W)
        d.line([(68, 136), (172, 136)], fill=0, width=W - 1)
        add("hat", im)

    # 90. crown (皇冠): 3-peak royal crown
    im, d = _new_tpl()
    d.polygon([(42, 176), (34, 72), (86, 126), (120, 56), (154, 126), (206, 72), (198, 176)], outline=0, width=W)
    d.line([(42, 156), (198, 156)], fill=0, width=W - 1)
    add("crown", im)

    # 91. t-shirt (T恤衫): T-shaped short-sleeve shirt with crew neck
    im, d = _new_tpl()
    d.polygon([(86, 48), (30, 82), (48, 118), (74, 102), (74, 198), (166, 198), (166, 102), (192, 118), (210, 82), (154, 48)], outline=0, width=W)
    d.chord([94, 32, 146, 72], 0, 180, fill=255, outline=0, width=W)
    add("t-shirt", im)

    # 92. pants (裤子): top waist splitting into two trouser legs
    im, d = _new_tpl()
    d.polygon([(68, 38), (172, 38), (184, 204), (134, 204), (120, 106), (106, 204), (56, 204)], outline=0, width=W)
    d.line([(68, 58), (172, 58)], fill=0, width=W - 1)
    add("pants", im)

    # 93. shoe (鞋子): L-shaped sneaker/boot profile
    im, d = _new_tpl()
    d.polygon([(52, 56), (112, 56), (118, 122), (192, 144), (202, 166), (202, 186), (48, 186)], outline=0, width=W)
    d.line([(48, 170), (202, 170)], fill=0, width=W - 1)
    d.line([(116, 102), (136, 108)], fill=0, width=W - 1)
    d.line([(122, 118), (144, 124)], fill=0, width=W - 1)
    add("shoe", im)

    # 94. guitar (吉他): figure-8 acoustic body + long neck + headstock
    for diag in (False, True):
        im, d = _new_tpl()
        d.ellipse([74, 132, 166, 214], outline=0, width=W)
        d.ellipse([86, 94, 154, 152], fill=255, outline=0, width=W)
        d.ellipse([82, 132, 158, 198], fill=255)
        d.arc([74, 132, 166, 214], 335, 205, fill=0, width=W)
        d.ellipse([106, 136, 134, 164], outline=0, width=W - 1)
        d.rectangle([112, 26, 128, 98], outline=0, width=W)
        if diag:
            im = im.rotate(-35, fillcolor=255)
        add("guitar", im)

    # 95. pencil (铅笔): long parallel barrel + pointed cone tip
    for diag in (False, True):
        im, d = _new_tpl()
        d.rectangle([102, 34, 138, 164], outline=0, width=W)
        d.polygon([(102, 164), (138, 164), (120, 212)], outline=0, width=W)
        d.line([(102, 54), (138, 54)], fill=0, width=W - 1)
        d.line([(120, 54), (120, 164)], fill=0, width=W - 2)
        if diag:
            im = im.rotate(-38, fillcolor=255)
        add("pencil", im)

    # 96. scissors (剪刀): two circular finger loops + X-crossed blades
    im, d = _new_tpl()
    d.ellipse([54, 146, 104, 196], outline=0, width=W)
    d.ellipse([136, 146, 186, 196], outline=0, width=W)
    d.line([(94, 152), (168, 38)], fill=0, width=W + 1)
    d.line([(146, 152), (72, 38)], fill=0, width=W + 1)
    add("scissors", im)

    # 97. key (钥匙): circular ring bow + straight shaft + teeth
    im, d = _new_tpl()
    d.ellipse([32, 84, 104, 156], outline=0, width=W)
    d.ellipse([54, 106, 82, 134], outline=0, width=W - 1)
    d.line([(104, 120), (206, 120)], fill=0, width=W + 1)
    d.line([(174, 120), (174, 150)], fill=0, width=W + 1)
    d.line([(196, 120), (196, 144)], fill=0, width=W + 1)
    add("key", im)

    # 98. hammer (锤子): horizontal T-head at top + long vertical handle
    im, d = _new_tpl()
    d.polygon([(56, 44), (164, 44), (186, 62), (164, 80), (56, 80)], outline=0, width=W)
    d.rectangle([106, 80, 130, 210], outline=0, width=W)
    add("hammer", im)

    # 99. sword (宝剑): pointed long blade + wide crossguard + grip
    im, d = _new_tpl()
    d.polygon([(120, 22), (136, 52), (136, 156), (104, 156), (104, 52)], outline=0, width=W)
    d.rectangle([74, 156, 166, 170], fill=255, outline=0, width=W)
    d.rectangle([112, 170, 128, 212], outline=0, width=W)
    add("sword", im)

    # 100. camera (照相机): rectangular body + top prism/shutter + big central circular lens
    im, d = _new_tpl()
    d.rounded_rectangle([36, 76, 204, 188], radius=14, outline=0, width=W)
    d.polygon([(88, 76), (100, 54), (140, 54), (152, 76)], outline=0, width=W)
    d.rectangle([52, 62, 74, 76], outline=0, width=W - 1)
    d.ellipse([84, 96, 156, 168], outline=0, width=W)
    d.ellipse([100, 112, 140, 152], outline=0, width=W - 2)
    add("camera", im)

    return T
