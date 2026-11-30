#!/usr/bin/env python3
"""
Linux Script Manager - 第4段：图标管理 (lsm_icons.py)

● 备用图标放在 icons/ 文件夹（第一次运行会自动画出 15 个备用图标）
● 想换图标：在卡片的图标上【右键】→「更换图标」，选一个备用图标，或从电脑挑任意图片
● 你挑的图片会自动复制进 icons/，之后也成为备用图标
● 每个脚本用哪个图标，记录在 icons/icon_map.json
● 也可以在脚本开头加一行  # ICON: usb.png  指定默认图标
Copyright (C) 2025 JTLIAW  MIT License
"""

import os
import json
import shutil

from PIL import Image, ImageDraw, ImageFilter

from lsm_core import base_path

ICON_DIR = base_path('icons')
MAP_FILE = os.path.join(ICON_DIR, 'icon_map.json')
EXTS = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp')

# 脚本文件名里出现这些关键字，就自动配对应的图标（按顺序，先匹配先用）
KEYWORDS = [
    (('bootable', 'boot'), 'disk.png'),
    (('format', 'usb'), 'usb.png'),
    (('brightness', 'screen', 'display'), 'monitor.png'),
    (('clean', 'clear', 'trash'), 'broom.png'),
    (('wifi', 'wlan', 'wireless'), 'wifi.png'),
    (('network', 'net', 'ping'), 'network.png'),
    (('printer', 'print'), 'printer.png'),
    (('pdf', 'doc'), 'document.png'),
    (('extract', 'unzip', 'archive', 'zip'), 'folder.png'),
    (('fix', 'repair'), 'wrench.png'),
    (('info', 'system'), 'info.png'),
    (('backup',), 'shield.png'),
]
FALLBACK = 'gear.png'

# ---------------------------------------------------------------- 画备用图标
INK = (46, 32, 24, 255)
S = 512   # 先画 512，再缩小到 128，边缘更平滑


def _canvas():
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _vgrad(box, top, bot, radius=0):
    """渐变填充的圆角矩形（返回一层RGBA）"""
    x0, y0, x1, y1 = box
    w, h = int(x1 - x0), int(y1 - y0)
    g = Image.new('RGBA', (w, h))
    gd = ImageDraw.Draw(g)
    for y in range(h):
        t = y / max(1, h - 1)
        gd.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,))
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
    g.putalpha(m)
    return g, (int(x0), int(y0))


def _rr(im, box, top, bot, radius=24, outline=INK, width=10):
    g, pos = _vgrad(box, top, bot, radius)
    im.alpha_composite(g, pos)
    ImageDraw.Draw(im).rounded_rectangle(box, radius, outline=outline, width=width)


SILVER = ((236, 240, 246), (150, 160, 176))


def _ic_usb():
    im, d = _canvas()
    _rr(im, (196, 40, 316, 190), (214, 220, 230), (150, 158, 172), 14)
    d.rectangle([226, 80, 252, 120], fill=INK)
    d.rectangle([262, 80, 288, 120], fill=INK)
    _rr(im, (166, 180, 346, 470), SILVER[0], SILVER[1], 44)
    d.ellipse([226, 396, 286, 446], fill=(90, 100, 118, 255), outline=INK, width=8)
    d.rounded_rectangle([200, 220, 312, 250], 12, fill=(255, 255, 255, 120))
    return im.rotate(40, resample=Image.BICUBIC, center=(256, 256))


def _ic_disk():
    im, d = _canvas()
    _rr(im, (50, 110, 462, 410), SILVER[0], (132, 142, 158), 46)
    d.ellipse([150, 150, 362, 362], fill=(70, 78, 92, 255), outline=INK, width=9)
    d.ellipse([196, 196, 316, 316], fill=(206, 214, 226, 255), outline=INK, width=7)
    d.ellipse([240, 240, 272, 272], fill=(70, 78, 92, 255))
    d.line([(256, 256), (330, 190)], fill=(250, 250, 250, 255), width=14)
    d.ellipse([396, 350, 424, 378], fill=(120, 220, 100, 255), outline=INK, width=5)
    return im


def _ic_monitor():
    im, d = _canvas()
    _rr(im, (40, 70, 472, 350), (96, 104, 116), (50, 56, 68), 30)
    g, pos = _vgrad((70, 98, 442, 322), (186, 214, 236), (92, 134, 176), 12)
    im.alpha_composite(g, pos)
    d = ImageDraw.Draw(im)
    d.polygon([(90, 120), (230, 120), (150, 300), (90, 300)], fill=(255, 255, 255, 60))
    d.polygon([(206, 350), (306, 350), (330, 410), (182, 410)], fill=(120, 128, 142, 255), outline=INK)
    d.line([(206, 350), (306, 350)], fill=INK, width=6)
    _rr(im, (120, 406, 392, 440), (190, 198, 210), (120, 128, 142), 14, width=8)
    return im


def _ic_broom():
    im, d = _canvas()
    d.line([(410, 60), (230, 280)], fill=INK, width=44)
    d.line([(410, 60), (230, 280)], fill=(80, 150, 220, 255), width=30)
    d.line([(404, 70), (238, 272)], fill=(150, 200, 250, 255), width=8)
    d.polygon([(190, 250), (290, 300), (290, 330), (130, 470), (50, 400), (170, 262)],
              fill=(232, 178, 70, 255), outline=INK)
    d.polygon([(190, 250), (290, 300), (270, 320), (170, 270)], fill=(150, 98, 40, 255), outline=INK)
    for i in range(5):
        x0 = 150 - i * 20 + 60
        d.line([(x0 + 70, 330 + i * 10), (x0 - 40 + i * 12, 440 - i * 6)], fill=(176, 120, 40, 255), width=6)
    return im


def _ic_wifi():
    im, d = _canvas()
    c = (256, 400)
    for r, col in ((300, (110, 200, 120, 255)), (210, (96, 190, 108, 255)), (120, (80, 176, 96, 255))):
        d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], 228, 312, fill=INK, width=70)
        d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], 230, 310, fill=col, width=50)
    d.ellipse([216, 360, 296, 440], fill=(80, 176, 96, 255), outline=INK, width=10)
    return im


def _ic_printer():
    im, d = _canvas()
    _rr(im, (120, 50, 392, 200), (255, 255, 255), (222, 226, 232), 12)
    for y in (90, 120, 150):
        d.line([(160, y), (350, y)], fill=(170, 180, 196, 255), width=8)
    _rr(im, (40, 180, 472, 380), (176, 184, 198), (110, 118, 134), 34)
    d.ellipse([390, 220, 424, 254], fill=(120, 220, 100, 255), outline=INK, width=5)
    _rr(im, (120, 330, 392, 470), (255, 255, 255), (232, 236, 242), 10)
    d.line([(160, 380), (350, 380)], fill=(170, 180, 196, 255), width=8)
    d.line([(160, 415), (300, 415)], fill=(170, 180, 196, 255), width=8)
    return im


def _ic_document():
    im, d = _canvas()
    d.polygon([(110, 40), (320, 40), (410, 130), (410, 470), (110, 470)], fill=(250, 250, 252, 255), outline=INK)
    d.line([(110, 40), (320, 40), (410, 130), (410, 470), (110, 470), (110, 40)], fill=INK, width=10)
    d.polygon([(320, 40), (320, 130), (410, 130)], fill=(205, 212, 224, 255), outline=INK)
    d.rounded_rectangle([150, 220, 370, 300], 14, fill=(200, 64, 54, 255), outline=INK, width=8)
    for y in (180,):
        d.line([(150, y), (300, y)], fill=(160, 170, 190, 255), width=10)
    for y in (340, 378, 416):
        d.line([(150, y), (370 - (y % 3) * 30, y)], fill=(160, 170, 190, 255), width=10)
    # 用线条拼出 "PDF" 感的三个竖块
    for x in (186, 246, 306):
        d.rectangle([x, 238, x + 26, 282], fill=(255, 235, 230, 255))
    return im


def _ic_gear():
    import math
    im, d = _canvas()
    cx = cy = 256
    pts = []
    n = 10
    for i in range(n * 4):
        a = 2 * math.pi * i / (n * 4)
        phase = i % 4
        r = 230 if phase in (1, 2) else 165
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=(176, 184, 198, 255), outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=10)
    d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=(206, 212, 224, 255), outline=INK, width=8)
    d.ellipse([cx - 66, cy - 66, cx + 66, cy + 66], fill=(0, 0, 0, 0), outline=INK, width=10)
    d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=(0, 0, 0, 0))
    return im


def _ic_terminal():
    im, d = _canvas()
    _rr(im, (40, 70, 472, 440), (58, 64, 76), (28, 32, 40), 34)
    d.rounded_rectangle([40, 70, 472, 120], 34, fill=(96, 104, 118, 255), outline=INK, width=10)
    d.rectangle([60, 100, 452, 122], fill=(96, 104, 118, 255))
    for i, c in enumerate(((230, 100, 90), (240, 190, 80), (110, 200, 110))):
        d.ellipse([70 + i * 36, 86, 94 + i * 36, 110], fill=c + (255,))
    d.line([(110, 200), (190, 260), (110, 320)], fill=(120, 240, 130, 255), width=26, joint='curve')
    d.line([(220, 340), (330, 340)], fill=(120, 240, 130, 255), width=26)
    return im


def _ic_shield():
    im, d = _canvas()
    pts = [(256, 36), (440, 100), (430, 280), (256, 476), (82, 280), (72, 100)]
    d.polygon(pts, fill=(70, 120, 190, 255))
    d.polygon([(256, 36), (440, 100), (430, 280), (256, 476)], fill=(54, 98, 170, 255))
    d.line(pts + [pts[0]], fill=INK, width=12, joint='curve')
    d.line([(160, 250), (234, 330), (356, 170)], fill=(250, 250, 250, 255), width=34, joint='curve')
    return im


def _ic_info():
    im, d = _canvas()
    d.ellipse([40, 40, 472, 472], fill=(74, 134, 206, 255), outline=INK, width=12)
    d.pieslice([40, 40, 472, 472], 180, 360, fill=(104, 164, 230, 255))
    d.ellipse([40, 40, 472, 472], outline=INK, width=12)
    d.ellipse([226, 100, 286, 160], fill=(255, 255, 255, 255))
    d.rounded_rectangle([226, 196, 286, 396], 16, fill=(255, 255, 255, 255))
    return im


def _ic_folder():
    im, d = _canvas()
    d.polygon([(40, 120), (190, 120), (230, 170), (472, 170), (472, 440), (40, 440)],
              fill=(214, 156, 62, 255), outline=INK)
    d.line([(40, 120), (190, 120), (230, 170), (472, 170), (472, 440), (40, 440), (40, 120)], fill=INK, width=10)
    _rr(im, (40, 210, 472, 440), (250, 210, 110), (226, 168, 66), 24)
    d.rounded_rectangle([236, 190, 276, 330], 8, fill=(120, 80, 30, 255))
    for y in range(200, 330, 28):
        d.rectangle([236, y, 276, y + 14], fill=(240, 220, 170, 255))
    return im


def _ic_wrench():
    im, d = _canvas()
    d.rounded_rectangle([226, 200, 286, 470], 28, fill=(190, 198, 212, 255), outline=INK, width=10)
    d.ellipse([146, 40, 366, 260], fill=(190, 198, 212, 255), outline=INK, width=10)
    d.polygon([(226, 20), (286, 20), (286, 130), (226, 130)], fill=(0, 0, 0, 0))
    d.line([(226, 24), (226, 134), (286, 134), (286, 24)], fill=INK, width=10)
    d.rectangle([232, 20, 280, 128], fill=(0, 0, 0, 0))
    d.ellipse([236, 380, 276, 420], fill=(120, 128, 142, 255), outline=INK, width=6)
    return im.rotate(40, resample=Image.BICUBIC, center=(256, 256))


def _ic_network():
    im, d = _canvas()
    nodes = [(256, 90), (90, 380), (422, 380), (256, 270)]
    for a, b in ((0, 3), (1, 3), (2, 3), (0, 1), (0, 2), (1, 2)):
        d.line([nodes[a], nodes[b]], fill=INK, width=26)
    for a, b in ((0, 3), (1, 3), (2, 3), (0, 1), (0, 2), (1, 2)):
        d.line([nodes[a], nodes[b]], fill=(250, 224, 150, 255), width=12)
    for i, (x, y) in enumerate(nodes):
        r = 62 if i == 3 else 52
        d.ellipse([x - r, y - r, x + r, y + r], fill=(96, 170, 220, 255) if i != 3 else (240, 170, 60, 255),
                  outline=INK, width=10)
        d.ellipse([x - r + 16, y - r + 14, x - 4, y - 8], fill=(255, 255, 255, 110))
    return im


def _ic_bolt():
    im, d = _canvas()
    pts = [(300, 30), (110, 290), (240, 290), (190, 482), (402, 210), (270, 210)]
    d.polygon(pts, fill=(250, 208, 64, 255))
    d.polygon([(300, 30), (270, 210), (402, 210)], fill=(255, 232, 130, 255))
    d.line(pts + [pts[0]], fill=INK, width=12, joint='curve')
    return im


ICON_MAKERS = {
    'usb.png': _ic_usb, 'disk.png': _ic_disk, 'monitor.png': _ic_monitor,
    'broom.png': _ic_broom, 'wifi.png': _ic_wifi, 'printer.png': _ic_printer,
    'document.png': _ic_document, 'gear.png': _ic_gear, 'terminal.png': _ic_terminal,
    'shield.png': _ic_shield, 'info.png': _ic_info, 'folder.png': _ic_folder,
    'wrench.png': _ic_wrench, 'network.png': _ic_network, 'bolt.png': _ic_bolt,
}


def make_default_icons(force=False):
    """icons/ 里一张图片都没有时，自动画出备用图标"""
    os.makedirs(ICON_DIR, exist_ok=True)
    has_any = any(f.lower().endswith(EXTS) for f in os.listdir(ICON_DIR))
    if has_any and not force:
        return
    for name, fn in ICON_MAKERS.items():
        path = os.path.join(ICON_DIR, name)
        if force or not os.path.exists(path):
            fn().resize((128, 128), Image.LANCZOS).save(path)


# ---------------------------------------------------------------- 图标管理器
class IconManager:
    def __init__(self):
        make_default_icons()
        self.map = {}
        self._thumbs = {}
        self.load_map()

    # --- 配置文件
    def load_map(self):
        try:
            with open(MAP_FILE, 'r', encoding='utf-8') as f:
                self.map = json.load(f)
        except Exception:
            self.map = {}

    def save_map(self):
        try:
            os.makedirs(ICON_DIR, exist_ok=True)
            with open(MAP_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.map, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print('save icon map error:', e)

    # --- 备用图标列表
    def list_icons(self):
        try:
            names = [f for f in os.listdir(ICON_DIR) if f.lower().endswith(EXTS)]
        except Exception:
            names = []
        return sorted(names)

    def full_path(self, name):
        return name if os.path.isabs(name) else os.path.join(ICON_DIR, name)

    # --- 决定某个脚本用哪张图标
    def guess_default(self, script):
        key = script['name'].lower()
        for words, icon in KEYWORDS:
            if any(w in key for w in words):
                if os.path.exists(self.full_path(icon)):
                    return icon
        return FALLBACK

    def resolve(self, script):
        """优先级：用户手动选择 > 脚本里的 # ICON: > 按名字自动配"""
        for cand in (self.map.get(script['name']), script.get('icon_hint'), self.guess_default(script)):
            if cand and os.path.exists(self.full_path(cand)):
                return self.full_path(cand)
        return None

    def is_custom(self, script):
        return script['name'] in self.map

    # --- 修改
    def set_icon(self, script_name, source_path):
        """source_path 可以是 icons/ 里的文件名，也可以是电脑上任意图片。成功返回 True"""
        src = self.full_path(source_path)
        with Image.open(src) as im:       # 验证图片能打开，不能就抛异常
            im.verify()
        if os.path.dirname(os.path.abspath(src)) != os.path.abspath(ICON_DIR):
            base = os.path.basename(src)
            dst = os.path.join(ICON_DIR, base)
            n = 1
            while os.path.exists(dst) and not _same_file(src, dst):
                root, ext = os.path.splitext(base)
                dst = os.path.join(ICON_DIR, f'{root}_{n}{ext}')
                n += 1
            if not os.path.exists(dst):
                shutil.copyfile(src, dst)
            source_path = os.path.basename(dst)
        else:
            source_path = os.path.basename(src)
        self.map[script_name] = source_path
        self.save_map()
        return True

    def reset_icon(self, script_name):
        if script_name in self.map:
            del self.map[script_name]
            self.save_map()

    # --- 取得缩略图（PIL RGBA，正方形留边）
    def thumb(self, path, size):
        key = (path, size, _mtime(path))
        if key in self._thumbs:
            return self._thumbs[key]
        try:
            with Image.open(path) as im:
                im = im.convert('RGBA')
            im.thumbnail((size, size), Image.LANCZOS)
            canvas = Image.new('RGBA', (size, size), (0, 0, 0, 0))
            canvas.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
        except Exception as e:
            print('icon load error:', path, e)
            canvas = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        self._thumbs[key] = canvas
        return canvas


def _mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0


def _same_file(a, b):
    try:
        return os.path.getsize(a) == os.path.getsize(b) and open(a, 'rb').read() == open(b, 'rb').read()
    except Exception:
        return False
