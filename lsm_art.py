#!/usr/bin/env python3
"""
Linux Script Manager - 第3段：美术素材 (lsm_art.py)
用程序画出：木框、羊皮纸、藤蔓、卡片、按钮、图标底座、灯笼、卷轴。
全部是即时生成，不需要任何图片文件。

想用自己的图片？把同名 PNG 放进 theme/ 文件夹即可覆盖：
  theme/background.png  整个窗口背景（会自动缩放到窗口大小）
  theme/parchment.png   羊皮纸纹理（用于卷轴预览窗口）
  theme/lantern.png     左上角灯笼
Copyright (C) 2025 JTLIAW  MIT License
"""

import os
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageChops

# 注意：这里故意不使用 numpy。
# 有些较旧的 CPU（没有 SSE4.2 / AVX 指令）上，numpy 的预编译包会直接崩溃（“非法指令”），
# 而且这种崩溃无法用 try/except 捕获。纹理只用 Pillow + 标准库生成就够了。

from lsm_core import base_path

# ---------------------------------------------------------------- 配色
INK = '#3b2614'          # 深棕：标题
TEXT = '#5a3d22'         # 棕：正文
TEXT_SOFT = '#8a6a45'    # 浅棕：次要文字
GREEN_OK = '#4f7a2a'     # 普通权限
RED_WARN = '#a8452f'     # 需要管理员
WOOD_DARK = '#4a2c14'
PARCH = (242, 226, 186)

_cache = {}


def theme_file(name):
    p = base_path('theme', name)
    return p if os.path.isfile(p) else None


# ---------------------------------------------------------------- 纹理基础
def _noise(w, h, cell, seed=0, sx=1.0, sy=1.0):
    """柔和噪声 0~255。cell 越大越平滑；sx/sy 可拉伸成木纹"""
    rnd = random.Random(seed)
    gw = max(2, int(w / (cell * sx)) + 2)
    gh = max(2, int(h / (cell * sy)) + 2)
    img = Image.new('L', (gw, gh))
    img.putdata([rnd.randint(0, 255) for _ in range(gw * gh)])
    return img.resize((w, h), Image.BICUBIC)


def _blend_noise(base, noise, strength):
    """base(RGB) 按 noise(L) 明暗起伏（亮度中性），strength 0~1"""
    n = noise.point(lambda v: max(0, min(255, int(128 + (v - 128) * strength * 0.55))))
    n_rgb = Image.merge('RGB', (n, n, n))
    return ImageChops.add(base, n_rgb, 1.0, -128)


def parchment(w, h, seed=3):
    """羊皮纸纹理"""
    img = Image.new('RGB', (w, h), PARCH)
    for cell, strength, sd in ((120, 0.28, seed), (36, 0.16, seed + 1), (7, 0.07, seed + 2)):
        n = _noise(w, h, cell, sd)
        img = _blend_noise(img, n, strength)
    # 四周泛黄的老化边缘
    vign = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(vign)
    m = int(min(w, h) * 0.04)
    d.rectangle([m, m, w - m, h - m], fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(min(w, h) * 0.06))
    edge = Image.new('RGB', (w, h), (190, 150, 92))
    img = Image.composite(img, edge, vign.point(lambda v: min(255, int(v * 1.15))))
    return img


def wood(w, h, seed=7, base=(126, 82, 44)):
    """木头纹理（横向木纹）"""
    img = Image.new('RGB', (w, h), base)
    img = _blend_noise(img, _noise(w, h, 90, seed, sx=3.0, sy=0.35), 0.35)
    img = _blend_noise(img, _noise(w, h, 18, seed + 1, sx=4.0, sy=0.12), 0.22)
    img = _blend_noise(img, _noise(w, h, 5, seed + 2, sx=6.0, sy=0.2), 0.10)
    return img


def rounded_mask(size, radius, ss=3):
    w, h = size
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def _shadow(size_wh, radius, blur, alpha=90, pad=14):
    w, h = size_wh
    sh = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad, pad + w, pad + h], radius, fill=(40, 22, 8, alpha))
    return sh.filter(ImageFilter.GaussianBlur(blur))


def _shift(mask, dx, dy):
    """平移遮罩（不像 ImageChops.offset 那样会绕回另一边）"""
    out = Image.new('L', mask.size, 0)
    out.paste(mask, (dx, dy))
    return out


def wood_frame(w, h, radius=0, seed=7):
    """整块木板：木纹 + 左上亮、右下暗的斜边 + 深色外轮廓（有圆角时角是圆的）。返回 RGB"""
    img = wood(w, h, seed=seed, base=(112, 70, 36))
    full = rounded_mask((w, h), radius) if radius else Image.new('L', (w, h), 255)
    bev = 4
    hi = ImageChops.subtract(full, _shift(full, bev, bev))          # 左上边
    lo = ImageChops.subtract(full, _shift(full, -bev, -bev))        # 右下边
    img = Image.composite(Image.new('RGB', (w, h), (222, 168, 104)), img, hi.point(lambda v: int(v * 0.60)))
    img = Image.composite(Image.new('RGB', (w, h), (30, 15, 5)), img, lo.point(lambda v: int(v * 0.70)))
    outline = ImageChops.subtract(full, full.filter(ImageFilter.MinFilter(5)))
    img = Image.composite(Image.new('RGB', (w, h), (28, 14, 5)), img, outline)
    # 圆角之外的部分填深色（实际会被窗口形状裁掉）
    return Image.composite(img, Image.new('RGB', (w, h), (28, 14, 5)), full)



# ---------------------------------------------------------------- 藤蔓
_LEAF = [(0, 0), (.12, .20), (.28, .27), (.34, .52), (.52, .40), (.70, .46),
         (.74, .26), (.90, .12), (1.0, 0)]
_LEAF_POLY = _LEAF + [(x, -y) for x, y in reversed(_LEAF[:-1])]
_GREENS = [(62, 122, 38), (78, 142, 44), (98, 160, 52), (48, 100, 34), (118, 170, 62)]


def _draw_leaf(draw, x, y, angle, size, color, ss):
    ca, sa = math.cos(angle), math.sin(angle)
    pts = []
    for px, py in _LEAF_POLY:
        px *= size
        py *= size
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    dark = tuple(int(c * 0.55) for c in color)
    draw.polygon(pts, fill=color + (255,), outline=dark + (255,))
    # 叶脉
    ex, ey = x + size * 0.92 * ca, y + size * 0.92 * sa
    light = tuple(min(255, int(c * 1.3)) for c in color)
    draw.line([(x, y), (ex, ey)], fill=light + (255,), width=max(1, ss // 2))


def draw_vine(layer, p0, p1, ss, seed, leaf=26, wave=22, thick=3, density=1.0, flip=1):
    """在 layer(RGBA, 已按 ss 放大) 上，从 p0 到 p1 画一条带叶子的弯曲藤蔓"""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(layer)
    (x0, y0), (x1, y1) = p0, p1
    length = math.hypot(x1 - x0, y1 - y0)
    if length < 1:
        return
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    nx, ny = -uy, ux
    phase = rnd.uniform(0, 6)
    freq = rnd.uniform(2.0, 3.2)
    pts = []
    steps = int(length / 4) + 2
    for i in range(steps + 1):
        t = i / steps
        off = math.sin(t * freq * math.pi + phase) * wave * flip * (0.4 + 0.6 * math.sin(t * math.pi))
        pts.append((x0 + ux * length * t + nx * off, y0 + uy * length * t + ny * off))
    stem = (84, 62, 30, 255)
    d.line([(x * ss, y * ss) for x, y in pts], fill=stem, width=int(thick * ss), joint='curve')
    # 叶子沿茎生长
    gap = 22 / density
    acc = 0.0
    side = 1
    for i in range(1, len(pts)):
        ax, ay = pts[i - 1]
        bx, by = pts[i]
        seg = math.hypot(bx - ax, by - ay)
        acc += seg
        if acc >= gap:
            acc = 0
            ang = math.atan2(by - ay, bx - ax) + side * rnd.uniform(0.7, 1.2)
            size = leaf * rnd.uniform(0.7, 1.15)
            _draw_leaf(d, bx * ss, by * ss, ang, size * ss, rnd.choice(_GREENS), ss)
            side = -side
    # 末端小叶
    ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    _draw_leaf(d, pts[-1][0] * ss, pts[-1][1] * ss, ang, leaf * 0.8 * ss, rnd.choice(_GREENS), ss)


def vine_layer(size, strands, ss=3, seed=1):
    """strands: [(p0, p1, kwargs)]，返回带阴影的 RGBA 层"""
    w, h = size
    big = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    for i, (p0, p1, kw) in enumerate(strands):
        draw_vine(big, p0, p1, ss, seed + i * 11, **kw)
    layer = big.resize((w, h), Image.LANCZOS)
    shadow = Image.new('RGBA', (w, h), (30, 20, 5, 0))
    shadow.putalpha(layer.split()[3].point(lambda v: int(v * 0.45)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(2.2))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.alpha_composite(shadow, (2, 3))
    out.alpha_composite(layer)
    return out


# ---------------------------------------------------------------- 整体窗口背景
def window_background(w, h, border=30, top_extra=0, radius=0):
    key = ('bg', w, h, border, top_extra, radius)
    if key in _cache:
        return _cache[key].copy()

    custom = theme_file('background.png')
    if custom:
        try:
            img = Image.open(custom).convert('RGB').resize((w, h), Image.LANCZOS)
            _cache[key] = img
            return img.copy()
        except Exception as e:
            print('background.png error:', e)

    img = wood_frame(w, h, radius)

    # ---- 羊皮纸（凹进木框里）
    inner = (border, border + top_extra, w - border, h - border)
    iw, ih = inner[2] - inner[0], inner[3] - inner[1]
    par = parchment(iw, ih)
    pmask_small = rounded_mask((iw, ih), 12)
    img.paste(par, (inner[0], inner[1]), pmask_small)
    pm = Image.new('L', (w, h), 0)
    pm.paste(pmask_small, (inner[0], inner[1]))
    # 深而柔的内阴影：光从左上来，所以左边和上边的阴影最重 -> 有“凹下去很深”的厚重感
    inv = ImageChops.invert(pm).filter(ImageFilter.GaussianBlur(10))
    inv = _shift(inv, 5, 7)
    inner_sh = ImageChops.multiply(inv, pm).point(lambda v: min(255, int(v * 0.95)))
    img = Image.composite(Image.new('RGB', (w, h), (34, 17, 5)), img, inner_sh)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(inner, 12, outline=(58, 33, 14), width=2)
    # 羊皮纸下缘和右缘被光照到的一道亮边
    lip = ImageChops.subtract(_shift(pm, 2, 2), pm)
    img = Image.composite(Image.new('RGB', (w, h), (196, 146, 88)), img, lip.point(lambda v: int(v * 0.8)))

    # ---- 左上角温暖的光
    img = img.convert('RGBA')
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-120, -120, 330, 260], fill=(255, 236, 170, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img.alpha_composite(glow)

    # ---- 藤蔓
    strands = [
        ((w - 6, 4), (w - 250, 26), dict(leaf=30, wave=20, thick=3.4)),
        ((w - 10, 6), (w - 20, 200), dict(leaf=32, wave=22, thick=3.4)),
        ((w - 16, 90), (w - 70, 40), dict(leaf=24, wave=12, thick=2.6)),
        ((w - 14, 200), (w - 24, h - 160), dict(leaf=26, wave=16, thick=3, density=0.9)),
        ((w - 8, h - 6), (w - 12, h - 200), dict(leaf=28, wave=20, thick=3.2)),
        ((w - 8, h - 8), (w - 230, h - 18), dict(leaf=26, wave=14, thick=3)),
        ((8, 150), (14, 330), dict(leaf=22, wave=10, thick=2.6, density=0.8)),
        ((10, h - 8), (170, h - 14), dict(leaf=20, wave=10, thick=2.4, density=0.8)),
        ((8, 10), (110, 10), dict(leaf=20, wave=8, thick=2.4, density=0.8, flip=-1)),
    ]
    img.alpha_composite(vine_layer((w, h), strands, seed=5))
    out = img.convert('RGB')
    _cache[key] = out
    return out.copy()


# ---------------------------------------------------------------- 卡片 / 图标底座 / 按钮
CARD_PAD = 26


def card_image(w, h, hover=False):
    key = ('card', w, h, hover)
    if key in _cache:
        return _cache[key]
    pad = CARD_PAD
    out = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    out.alpha_composite(_shadow((w, h), 18, 10, 125, pad), (0, 8))     # 远处的大阴影
    out.alpha_composite(_shadow((w, h), 18, 3, 150, pad), (0, 4))      # 贴近的深阴影
    d = ImageDraw.Draw(out)
    # 卡片的“厚度”：下面垫一块深色木板，露出底边
    d.rounded_rectangle([pad, pad + 6, pad + w - 1, pad + h + 5], 18,
                        fill=(168, 124, 72, 255), outline=(98, 62, 28, 255), width=2)
    fill_top = (255, 247, 226) if not hover else (255, 242, 205)
    fill_bot = (238, 220, 182) if not hover else (246, 226, 176)
    grad = Image.new('RGB', (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        t = y / max(1, h - 1)
        gd.line([(0, y), (w, y)], fill=tuple(int(fill_top[i] + (fill_bot[i] - fill_top[i]) * t) for i in range(3)))
    grad = _blend_noise(grad, _noise(w, h, 40, 9), 0.10)
    out.paste(grad, (pad, pad), rounded_mask((w, h), 16))
    d.rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], 16,
                        outline=(150, 104, 56) if not hover else (200, 140, 50), width=2)
    d.rounded_rectangle([pad + 4, pad + 4, pad + w - 5, pad + h - 5], 13, outline=(255, 252, 238, 170), width=1)
    _cache[key] = out
    return out


PLAQUE = 84


def plaque_image(size=PLAQUE):
    """木牌：图标放在上面，顶部有一个小钉子；有厚度和较重的投影"""
    key = ('plaque', size)
    if key in _cache:
        return _cache[key]
    pad = 14
    s = size
    out = Image.new('RGBA', (s + pad * 2, s + pad * 2), (0, 0, 0, 0))
    out.alpha_composite(_shadow((s, s), 12, 6, 150, pad), (2, 6))
    out.alpha_composite(_shadow((s, s), 12, 2, 170, pad), (1, 3))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([pad, pad + 4, pad + s - 1, pad + s + 3], 12, fill=(78, 46, 20, 255),
                        outline=(40, 22, 8, 255), width=2)                      # 厚度
    w_img = wood(s, s, seed=21, base=(150, 98, 52))
    out.paste(w_img, (pad, pad), rounded_mask((s, s), 12))
    d.rounded_rectangle([pad, pad, pad + s - 1, pad + s - 1], 12, outline=(64, 36, 14), width=2)
    d.rounded_rectangle([pad + 3, pad + 3, pad + s - 4, pad + s - 4], 10, outline=(224, 176, 116, 210), width=1)
    d.rounded_rectangle([pad + 9, pad + 9, pad + s - 10, pad + s - 10], 8, outline=(86, 50, 22, 170), width=1)
    cx = pad + s // 2
    d.ellipse([cx - 4, pad + 2, cx + 4, pad + 10], fill=(56, 32, 14), outline=(214, 176, 116))
    _cache[key] = out
    return out


_BTN = {
    # 顶部色, 底部色, 边框色, 文字色
    'green': ((112, 150, 72), (66, 98, 44), (40, 62, 26), '#f6f0d8'),
    'yellow': ((240, 200, 90), (206, 160, 48), (120, 86, 22), '#4a3210'),
    'brown': ((170, 120, 70), (120, 78, 40), (62, 36, 16), '#f6ead0'),
    'red': ((190, 98, 76), (140, 58, 42), (84, 32, 22), '#fbeee0'),
    'gold': ((226, 186, 84), (176, 132, 40), (100, 70, 18), '#3e2a0c'),
}


def button_image(w, h, kind='green', hover=False):
    key = ('btn', w, h, kind, hover)
    if key in _cache:
        return _cache[key]
    top, bot, edge, _ = _BTN[kind]
    if hover:
        top = tuple(min(255, c + 22) for c in top)
        bot = tuple(min(255, c + 22) for c in bot)
    pad = 10
    out = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    out.alpha_composite(_shadow((w, h), 10, 4, 150, pad), (0, 5))
    d = ImageDraw.Draw(out)
    side = tuple(int(c * 0.62) for c in bot)
    d.rounded_rectangle([pad, pad + 3, pad + w - 1, pad + h + 2], 10, fill=side + (255,), outline=edge, width=2)   # 厚度
    grad = Image.new('RGB', (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        t = y / max(1, h - 1)
        gd.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    grad = _blend_noise(grad, _noise(w, h, 6, 4), 0.14)
    out.paste(grad, (pad, pad), rounded_mask((w, h), 10))
    d.rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], 10, outline=edge, width=2)
    d.line([(pad + 9, pad + 3), (pad + w - 10, pad + 3)], fill=(255, 255, 255, 100), width=1)
    _cache[key] = out
    return out


def button_text_color(kind):
    return _BTN[kind][3]


# ---------------------------------------------------------------- 灯笼
def lantern(size=84):
    key = ('lantern', size)
    if key in _cache:
        return _cache[key]
    custom = theme_file('lantern.png')
    if custom:
        try:
            im = Image.open(custom).convert('RGBA')
            im.thumbnail((size, size), Image.LANCZOS)
            _cache[key] = im
            return im
        except Exception as e:
            print('lantern.png error:', e)
    ss = 4
    W = size * ss
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = W / 100.0
    # 光晕
    glow = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([22 * s, 34 * s, 78 * s, 90 * s], fill=(255, 200, 80, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(5 * s))
    im.alpha_composite(glow)
    d = ImageDraw.Draw(im)
    iron = (58, 38, 22, 255)
    d.arc([36 * s, 2 * s, 64 * s, 30 * s], 180, 360, fill=iron, width=int(3 * s))      # 提环
    d.polygon([(30 * s, 30 * s), (70 * s, 30 * s), (62 * s, 20 * s), (38 * s, 20 * s)], fill=iron)
    d.rounded_rectangle([34 * s, 30 * s, 66 * s, 38 * s], int(2 * s), fill=(104, 70, 36, 255), outline=iron)
    # 玻璃
    gl = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.polygon([(36 * s, 38 * s), (64 * s, 38 * s), (68 * s, 80 * s), (32 * s, 80 * s)], fill=(255, 214, 110, 255))
    gd.ellipse([40 * s, 48 * s, 60 * s, 72 * s], fill=(255, 246, 200, 255))
    im.alpha_composite(gl)
    d = ImageDraw.Draw(im)
    d.line([(36 * s, 38 * s), (32 * s, 80 * s)], fill=iron, width=int(2.5 * s))
    d.line([(64 * s, 38 * s), (68 * s, 80 * s)], fill=iron, width=int(2.5 * s))
    d.line([(50 * s, 38 * s), (50 * s, 80 * s)], fill=iron, width=int(1.6 * s))
    d.rounded_rectangle([28 * s, 80 * s, 72 * s, 88 * s], int(2 * s), fill=(104, 70, 36, 255), outline=iron)
    out = im.resize((size, size), Image.LANCZOS)
    _cache[key] = out
    return out


# ---------------------------------------------------------------- 卷轴（脚本预览）
def scroll_image(w, h):
    """羊皮纸卷轴：上下各一根卷起的纸卷。内部可写代码的区域约为 (40, 46)~(w-40, h-46)"""
    key = ('scroll', w, h)
    if key in _cache:
        return _cache[key]
    custom = theme_file('parchment.png')
    roll = 30
    body_top, body_bot = roll // 2, h - roll // 2
    if custom:
        try:
            par = Image.open(custom).convert('RGB').resize((w - 40, body_bot - body_top), Image.LANCZOS)
        except Exception:
            par = parchment(w - 40, body_bot - body_top, seed=11)
    else:
        par = parchment(w - 40, body_bot - body_top, seed=11)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([22, body_top, w - 22, body_bot], fill=(30, 18, 6, 120))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (2, 3))
    out.paste(par, (20, body_top))
    d = ImageDraw.Draw(out)
    d.line([(20, body_top), (20, body_bot)], fill=(150, 112, 66), width=1)
    d.line([(w - 21, body_top), (w - 21, body_bot)], fill=(150, 112, 66), width=1)

    def roller(y0):
        r = Image.new('RGBA', (w, roll), (0, 0, 0, 0))
        rd = ImageDraw.Draw(r)
        for i in range(roll):          # 圆筒的明暗
            t = abs((i - roll / 2) / (roll / 2))
            c = int(236 - 70 * t * t)
            rd.line([(14, i), (w - 14, i)], fill=(c, int(c * 0.88), int(c * 0.66), 255))
        rd.rounded_rectangle([14, 0, w - 15, roll - 1], roll // 2, outline=(140, 100, 56, 255), width=2)
        rd.ellipse([6, 2, 6 + roll - 6, roll - 3], fill=(224, 196, 144, 255), outline=(140, 100, 56, 255), width=2)
        rd.ellipse([w - 6 - (roll - 6), 2, w - 6, roll - 3], fill=(224, 196, 144, 255), outline=(140, 100, 56, 255), width=2)
        rd.ellipse([13, 9, 13 + 11, 9 + 11], outline=(150, 108, 60, 255), width=1)
        rd.ellipse([w - 24, 9, w - 13, 20], outline=(150, 108, 60, 255), width=1)
        out.alpha_composite(r, (0, y0))
    roller(0)
    roller(h - roll)
    _cache[key] = out
    return out


# ---------------------------------------------------------------- 字体
def pick_font(root):
    """挑一个系统里有的、能显示中文的字体"""
    import tkinter.font as tkfont
    fams = set(tkfont.families(root))
    for f in ['Noto Sans CJK SC', 'Noto Sans SC', 'Source Han Sans SC', 'Microsoft YaHei',
              'WenQuanYi Micro Hei', 'WenQuanYi Zen Hei', 'PingFang SC', 'Droid Sans Fallback',
              'Noto Sans CJK JP', 'Noto Sans', 'DejaVu Sans']:
        if f in fams:
            return f
    return 'TkDefaultFont'
