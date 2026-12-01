#!/usr/bin/env python3
"""
Linux Script Manager - 第7段：去掉系统外框 (lsm_x11.py)

让窗口管理器「不要画系统标题栏和边框」，但窗口仍由窗口管理器正常管理
（可被盖住、有任务栏、Alt+Tab 正常、弹出窗口可盖在它上面）。

重点：Tk 的窗口外面还套着一层「包装窗口」，窗口管理器管理的是这一层，
所以必须把设置写在包装窗口上（写在里面那一层没有用）。

Copyright (C) 2025 JTLIAW  MIT License
"""

import ctypes
import ctypes.util

_x = None
_handler = None


def _lib():
    global _x, _handler
    if _x is not None:
        return _x
    x = ctypes.CDLL(ctypes.util.find_library('X11') or 'libX11.so.6')
    # 遇到无效窗口 ID 时不要让整个程序退出
    handler_t = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    _handler = handler_t(lambda d, e: 0)
    x.XSetErrorHandler.argtypes = [handler_t]
    x.XSetErrorHandler(_handler)
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x.XCloseDisplay.argtypes = [ctypes.c_void_p]
    x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x.XInternAtom.restype = ctypes.c_ulong
    x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x.XFree.argtypes = [ctypes.c_void_p]
    x.XQueryTree.argtypes = [ctypes.c_void_p, ctypes.c_ulong,
                             ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                             ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint)]
    x.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
                                  ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    x.XGetWindowProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong,
                                     ctypes.c_long, ctypes.c_long, ctypes.c_int, ctypes.c_ulong,
                                     ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
                                     ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                                     ctypes.POINTER(ctypes.c_void_p)]
    _x = x
    return x


class _Display:
    def __enter__(self):
        self.x = _lib()
        self.d = self.x.XOpenDisplay(None)
        if not self.d:
            raise RuntimeError('cannot open X display')
        return self

    def __exit__(self, *a):
        try:
            self.x.XSync(self.d, 0)
            self.x.XCloseDisplay(self.d)
        except Exception:
            pass

    def atom(self, name):
        return self.x.XInternAtom(self.d, name.encode(), 0)

    def parent(self, wid):
        root, parent, kids, n = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_void_p(), ctypes.c_uint()
        ok = self.x.XQueryTree(self.d, wid, ctypes.byref(root), ctypes.byref(parent),
                               ctypes.byref(kids), ctypes.byref(n))
        if kids.value:
            self.x.XFree(kids)
        if not ok:
            return None, None
        return parent.value, root.value


def window_ids(win):
    """返回 [里面那层窗口, 包装窗口]（窗口管理器真正管理的是包装窗口）"""
    inner = win.winfo_id()
    ids = [inner]
    try:
        with _Display() as dp:
            parent, root = dp.parent(inner)
            if parent and parent != root:
                ids.append(parent)
    except Exception as e:
        print('x11 window_ids failed:', e)
    return ids


def strip(win):
    """告诉窗口管理器：这个窗口不要系统标题栏/边框。窗口必须已经显示过一次。成功返回 True"""
    win.update_idletasks()
    try:
        ids = window_ids(win)
        with _Display() as dp:
            atom = dp.atom('_MOTIF_WM_HINTS')
            data = (ctypes.c_long * 5)(2, 0, 0, 0, 0)    # flags=只设置decorations, decorations=0
            for wid in ids:
                dp.x.XChangeProperty(dp.d, wid, atom, atom, 32, 0, data, 5)
        return True
    except Exception as e:
        print('x11 strip failed:', e)
        return False


def frame_top(win):
    """窗口管理器给窗口加的标题栏高度（读取 _NET_FRAME_EXTENTS）。
    返回 整数（0 = 没有标题栏）；窗口管理器不提供该信息时返回 None"""
    try:
        ids = window_ids(win)
        with _Display() as dp:
            atom = dp.atom('_NET_FRAME_EXTENTS')
            for wid in reversed(ids):            # 先看包装窗口
                actual_type, fmt = ctypes.c_ulong(), ctypes.c_int()
                nitems, after = ctypes.c_ulong(), ctypes.c_ulong()
                prop = ctypes.c_void_p()
                st = dp.x.XGetWindowProperty(dp.d, wid, atom, 0, 4, 0, 0,
                                             ctypes.byref(actual_type), ctypes.byref(fmt),
                                             ctypes.byref(nitems), ctypes.byref(after),
                                             ctypes.byref(prop))
                if st == 0 and prop.value and nitems.value >= 4 and fmt.value == 32:
                    vals = ctypes.cast(prop.value, ctypes.POINTER(ctypes.c_long))
                    top = vals[2]
                    dp.x.XFree(prop)
                    return int(top)
                if prop.value:
                    dp.x.XFree(prop)
    except Exception as e:
        print('x11 frame_top failed:', e)
    return None


def has_frame(win):
    """True=还有系统标题栏；False=没有；None=无法判断"""
    top = frame_top(win)
    if top is None:
        return None
    return top > 2


# ---------------------------------------------------------------- 圆角窗口（X11 Shape 扩展）
def _xext():
    x = _lib()
    xe = ctypes.CDLL(ctypes.util.find_library('Xext') or 'libXext.so.6')
    x.XCreateBitmapFromData.restype = ctypes.c_ulong
    x.XCreateBitmapFromData.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_char_p,
                                        ctypes.c_uint, ctypes.c_uint]
    x.XFreePixmap.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    xe.XShapeCombineMask.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_int, ctypes.c_ulong, ctypes.c_int]
    return x, xe


def round_corners(win, w, h, radius):
    """把窗口四个角裁成圆角（不需要合成器）。裁不了就保持方角，返回 False"""
    try:
        from PIL import Image, ImageDraw
        x, xe = _xext()
        ss = 4
        m = Image.new('L', (w * ss, h * ss), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius * ss, fill=255)
        m = m.resize((w, h), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0).convert('1')
        data = m.tobytes('raw', '1;R')              # X 位图：每个字节低位在前
        ids = window_ids(win)
        with _Display() as dp:
            for wid in ids:
                pix = x.XCreateBitmapFromData(dp.d, wid, data, w, h)
                if pix:
                    xe.XShapeCombineMask(dp.d, wid, 0, 0, 0, pix, 0)   # ShapeBounding, ShapeSet
                    x.XFreePixmap(dp.d, pix)
        return True
    except Exception as e:
        print('round corners failed:', e)
        return False


def clear_shape(win):
    """取消圆角裁切（退回系统标题栏时用）"""
    try:
        x, xe = _xext()
        ids = window_ids(win)
        with _Display() as dp:
            for wid in ids:
                xe.XShapeCombineMask(dp.d, wid, 0, 0, 0, 0, 0)         # 位图=None：恢复矩形
        return True
    except Exception as e:
        print('clear shape failed:', e)
        return False
