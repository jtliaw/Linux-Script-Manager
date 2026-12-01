#!/usr/bin/env python3
"""
Linux Script Manager - 第5段：界面小零件 (lsm_widgets.py)
包含：画布按钮、可滚动画布、图标选择窗口、羊皮纸卷轴（脚本预览）窗口。
Copyright (C) 2025 JTLIAW  MIT License
"""

import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox

from PIL import ImageTk

import lsm_art as art
import lsm_core as core
import lsm_x11

# ---------------------------------------------------------------- 木头标题栏设置
BORDERLESS = True      # True=自己画木头标题栏；False=用系统标题栏（主程序会设置这个值）
TITLE_EXTRA = 16       # 木头标题栏比普通边框多出的高度


def title_extra():
    return TITLE_EXTRA if BORDERLESS else 0


def show_frameless(win):
    """显示窗口并去掉系统外框，而且只会“出现”一次（没有先有框、再变无框的闪烁）。
    做法：先让窗口以“已最小化”状态交给窗口管理器（此时已生成管理层，但不会画出来），
    在这时写入“不要外框”，最后再还原显示。"""
    target = getattr(win, '_geo', None)
    if target:
        win.geometry(target)
    if not BORDERLESS:
        win.deiconify()
        win.update()
        return
    parent = None
    try:                             # 弹出窗口是“附属窗口”，附属窗口不能最小化：先临时解除，之后再接回去
        parent = win.tk.call('wm', 'transient', win._w) or None
        if parent:
            win.tk.call('wm', 'transient', win._w, '')
    except tk.TclError:
        parent = None
    win.iconify()                    # 以最小化状态建立窗口（不可见）
    win.update()
    ok = lsm_x11.strip(win)
    radius = getattr(win, '_radius', 0)
    if radius and target:
        sw, sh = (int(v) for v in target.split('+')[0].split('x'))
        lsm_x11.round_corners(win, sw, sh, radius)      # 窗口四角裁成圆角
    win.deiconify()                  # 第一次真正显示：已经没有外框
    win.update()
    if parent:
        try:
            win.transient(win.nametowidget(str(parent)))    # 接回主窗口：弹出窗口永远在主窗口上面
        except Exception:
            pass
    if ok and lsm_x11.has_frame(win) is True:
        # 个别窗口管理器不会对“最小化中”的窗口实时读取设置：补一次重新显示
        win.withdraw()
        win.update_idletasks()
        win.deiconify()
        win.update_idletasks()

def center_over(top, parent, w, h):
    """把窗口放在父窗口中间"""
    try:
        x = parent.winfo_x() + (parent.winfo_width() - w) // 2
        y = parent.winfo_y() + (parent.winfo_height() - h) // 2
    except Exception:
        x = y = 60
    top._geo = f"{w}x{h}+{max(0, x)}+{max(0, y)}"
    top.geometry(top._geo)


def add_titlebar(win, stage, width, bar_h, title, font, close_cmd, minimize_cmd=None,
                 shift=0, draw_title=True):
    """给无边框窗口加上木头标题栏：把已画好的内容下移 shift，再画标题、按钮，并支持拖动。
    BORDERLESS 为 False 时什么都不做。"""
    if not BORDERLESS:
        return
    if shift:
        for it in stage.find_all():
            if 'chrome' not in stage.gettags(it):
                stage.move(it, 0, shift)
    cy = bar_h // 2 - 1
    if draw_title:
        stage.create_text(width // 2 + 1, cy + 1, text=title, font=(font, 12, 'bold'),
                          fill='#25140a', tags=('chrome',))
        stage.create_text(width // 2, cy, text=title, font=(font, 12, 'bold'),
                          fill='#f7e8c4', tags=('chrome',))
    bf = (font, 11, 'bold')
    t = canvas_button(stage, width - 44, cy, 36, 22, '✕', 'red', close_cmd, bf)
    stage.addtag_withtag('nodrag', t)
    if minimize_cmd:
        t = canvas_button(stage, width - 88, cy, 36, 22, '—', 'brown', minimize_cmd, bf)
        stage.addtag_withtag('nodrag', t)

    def press(e):
        if e.y > bar_h or 'nodrag' in stage.gettags('current'):
            return
        win._drag = (e.x_root - win.winfo_x(), e.y_root - win.winfo_y())

    def move(e):
        d = getattr(win, '_drag', None)
        if d:
            win.geometry(f"+{e.x_root - d[0]}+{e.y_root - d[1]}")

    def release(_e):
        win._drag = None

    stage.bind('<ButtonPress-1>', press, add='+')
    stage.bind('<B1-Motion>', move, add='+')
    stage.bind('<ButtonRelease-1>', release, add='+')


# ---------------------------------------------------------------- 画布按钮
def canvas_button(cv, cx, cy, w, h, text, kind, command, font):
    """在画布上画一个木牌按钮（中心 cx,cy），带悬停效果。返回 tag"""
    tag = f'btn{id(command)}_{cx}_{cy}'
    normal = ImageTk.PhotoImage(art.button_image(w, h, kind, False))
    hover = ImageTk.PhotoImage(art.button_image(w, h, kind, True))
    if not hasattr(cv, '_refs'):
        cv._refs = []
    cv._refs += [normal, hover]
    img = cv.create_image(cx, cy, image=normal, tags=(tag,))
    cv.create_text(cx, cy - 1, text=text, font=font, fill=art.button_text_color(kind), tags=(tag,))

    def on_enter(_e):
        cv.itemconfigure(img, image=hover)
        cv.configure(cursor='hand2')

    def on_leave(_e):
        cv.itemconfigure(img, image=normal)
        cv.configure(cursor='')

    cv.tag_bind(tag, '<Enter>', on_enter)
    cv.tag_bind(tag, '<Leave>', on_leave)
    cv.tag_bind(tag, '<ButtonRelease-1>', lambda e: command())
    return tag


# ---------------------------------------------------------------- 可滚动画布（背景固定不动）
class ScrollCanvas(tk.Canvas):
    def __init__(self, parent, width, height, bg_image):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bd=0)
        self.view_w, self.view_h = width, height
        self._bg_photo = ImageTk.PhotoImage(bg_image)
        self._bg = self.create_image(0, 0, image=self._bg_photo, anchor='nw', tags='bg')
        self._sb = None
        self._refs = []
        self.configure(yscrollcommand=self._on_yview)
        self.bind('<MouseWheel>', lambda e: self.yview_scroll(int(-1 * (e.delta / 120)), 'units'))
        self.bind('<Button-4>', lambda e: self.yview_scroll(-3, 'units'))
        self.bind('<Button-5>', lambda e: self.yview_scroll(3, 'units'))

    def attach_scrollbar(self, sb):
        self._sb = sb
        sb.configure(command=self.yview)

    def _on_yview(self, first, last):
        self.coords(self._bg, 0, self.canvasy(0))
        self.tag_lower('bg')
        if self._sb:
            self._sb.set(first, last)

    def set_content_height(self, h):
        self.configure(scrollregion=(0, 0, self.view_w, max(h, self.view_h)))
        self.yview_moveto(0)

    def clear(self):
        for item in self.find_all():
            if item != self._bg:
                self.delete(item)
        self._refs = []


def make_scrollbar(parent):
    return tk.Scrollbar(parent, orient='vertical', width=14, bd=0, relief='flat',
                        bg='#9a6a3a', activebackground='#b98450', troughcolor='#d8c398',
                        highlightthickness=0, elementborderwidth=0)


# ---------------------------------------------------------------- 图标选择窗口
class IconPicker:
    W, H = 580, 560
    COLS = 5
    CELL_W, CELL_H = 96, 108
    PLAQUE = 72

    def __init__(self, root, app, script):
        self.app, self.script = app, script
        self.i18n = app.i18n
        self.icons = app.icons
        self.font = app.font_family

        self.top = tk.Toplevel(root)
        self.top.withdraw()                      # 先藏起来，设置好再显示
        self.top.title(self.i18n.t('icon_picker_title'))
        self.top.resizable(False, False)
        self.top.transient(root)                 # 弹出窗口永远在主窗口上面
        te = title_extra()
        center_over(self.top, root, self.W, self.H + te)

        self.top._radius = 18
        bgimg = art.window_background(self.W, self.H + te, 26, te, 18)
        self.stage = tk.Canvas(self.top, width=self.W, height=self.H + te, highlightthickness=0, bd=0)
        self.stage.pack()
        self._bg = ImageTk.PhotoImage(bgimg)
        self.stage.create_image(0, 0, image=self._bg, anchor='nw', tags=('chrome',))
        self.stage.create_text(52, 62, text=self.i18n.t('icon_picker_title'), anchor='w',
                               font=(self.font, 17, 'bold'), fill=art.INK)
        self.stage.create_text(52, 94, text=f"{self.i18n.t('icon_picker_hint')}  {script['display_name']}",
                               anchor='w', font=(self.font, 10), fill=art.TEXT)

        ax, ay, aw, ah = 50, 116, 470, 330
        self.area = ScrollCanvas(self.top, aw, ah, bgimg.crop((ax, ay + te, ax + aw, ay + te + ah)))
        self.stage.create_window(ax, ay, window=self.area, anchor='nw')
        sb = make_scrollbar(self.top)
        self.area.attach_scrollbar(sb)
        self.stage.create_window(ax + aw + 4, ay, window=sb, anchor='nw', height=ah)

        btn_font = (self.font, 10, 'bold')
        by = 478
        canvas_button(self.stage, 170, by, 200, 36, self.i18n.t('icon_from_file'), 'green',
                      self.pick_file, btn_font)
        canvas_button(self.stage, 332, by, 110, 36, self.i18n.t('icon_reset'), 'yellow',
                      self.reset, btn_font)
        canvas_button(self.stage, 440, by, 90, 36, self.i18n.t('cancel'), 'brown',
                      self.top.destroy, btn_font)
        self.fill_grid()
        add_titlebar(self.top, self.stage, self.W, 26 + te, self.i18n.t('icon_picker_title'),
                     self.font, self.top.destroy, shift=te)
        self.top._keep = self      # 防止图片被回收
        show_frameless(self.top)
        self.top.lift()
        self.top.focus_force()

    def fill_grid(self):
        cur = self.icons.resolve(self.script)
        cur_name = cur.replace('\\', '/').split('/')[-1] if cur else None
        names = self.icons.list_icons()
        plaque = ImageTk.PhotoImage(art.plaque_image(self.PLAQUE))
        self.area._refs.append(plaque)
        rows = (len(names) + self.COLS - 1) // self.COLS
        margin_x = (self.area.view_w - self.COLS * self.CELL_W) // 2
        ps = self.PLAQUE
        for i, name in enumerate(names):
            r, c = divmod(i, self.COLS)
            x0 = margin_x + c * self.CELL_W
            y0 = 6 + r * self.CELL_H
            cx = x0 + self.CELL_W // 2
            self.area.create_image(cx, y0 + 50, image=plaque, tags=(f'ic{i}',))
            thumb = ImageTk.PhotoImage(self.icons.thumb(self.icons.full_path(name), ps - 20))
            self.area._refs.append(thumb)
            self.area.create_image(cx, y0 + 50 + 1, image=thumb, tags=(f'ic{i}',))
            label = name if len(name) <= 14 else name[:12] + '…'
            self.area.create_text(cx, y0 + 98, text=label, font=(self.font, 8), fill=art.TEXT, tags=(f'ic{i}',))
            ring = self.area.create_rectangle(cx - ps // 2 - 3, y0 + 50 - ps // 2 - 3,
                                              cx + ps // 2 + 3, y0 + 50 + ps // 2 + 3,
                                              outline='#e0a82e', width=3,
                                              state='disabled' if name == cur_name else 'hidden')
            # 注意：高亮框必须是 'disabled'（不接收鼠标事件）。
            # 否则框一出现就盖住图标，触发 Leave -> 框消失 -> 又触发 Enter ... 无限循环，界面就会卡死、鼠标抖动。
            self.area.tag_bind(f'ic{i}', '<Enter>', lambda e, rg=ring: self._hover(rg, True, False))
            self.area.tag_bind(f'ic{i}', '<Leave>', lambda e, rg=ring, n=name: self._hover(rg, False, n == cur_name))
            self.area.tag_bind(f'ic{i}', '<ButtonRelease-1>', lambda e, n=name: self.choose(n))
        self.area.set_content_height(rows * self.CELL_H + 12)

    def _hover(self, ring, inside, is_current):
        self.area.itemconfigure(ring, state='disabled' if (inside or is_current) else 'hidden')
        cur = 'hand2' if inside else ''
        if str(self.area.cget('cursor')) != cur:      # 只在真正变化时才改鼠标形状
            self.area.configure(cursor=cur)

    def choose(self, name):
        try:
            self.icons.set_icon(self.script['name'], name)
        except Exception as e:
            messagebox.showerror(self.i18n.t('error'), f"{self.i18n.t('icon_file_error')}: {e}", parent=self.top)
            return
        self.top.destroy()
        self.app.on_icon_changed()

    def pick_file(self):
        path = filedialog.askopenfilename(
            parent=self.top, title=self.i18n.t('icon_from_file'),
            filetypes=[('Images', '*.png *.jpg *.jpeg *.webp *.gif *.bmp'), ('All', '*.*')])
        if path:
            self.choose(path)

    def reset(self):
        self.icons.reset_icon(self.script['name'])
        self.top.destroy()
        self.app.on_icon_changed()


# ---------------------------------------------------------------- 羊皮纸卷轴：脚本预览
class CodeScroll:
    W, H = 660, 590
    SW, SH = 620, 470
    MAX_LINES = 21

    def __init__(self, root, app, script):
        self.i18n = app.i18n
        font = app.font_family
        self.top = tk.Toplevel(root)
        self.top.withdraw()
        self.top.title(f"{self.i18n.t('code_preview')} - {script['display_name']}")
        self.top.resizable(False, False)
        self.top.transient(root)
        center_over(self.top, root, self.W, self.H)

        self.stage = tk.Canvas(self.top, width=self.W, height=self.H, highlightthickness=0, bd=0)
        self.stage.pack()
        self.top._radius = 18
        self._bg = ImageTk.PhotoImage(art.wood_frame(self.W, self.H, 18, seed=5))
        self.stage.create_image(0, 0, image=self._bg, anchor='nw', tags=('chrome',))
        self.stage.create_text(self.W // 2, 30, text=f"{self.i18n.t('code_preview')}  ·  {script['name']}",
                               font=(font, 13, 'bold'), fill='#f4e6c4')
        ox, oy = (self.W - self.SW) // 2, 58
        self._scroll = ImageTk.PhotoImage(art.scroll_image(self.SW, self.SH))
        self.stage.create_image(ox, oy, image=self._scroll, anchor='nw')

        mono = tkfont.nametofont('TkFixedFont').actual('family')
        text = core.read_script_head(script['path'], self.MAX_LINES)
        y = oy + 52
        for line in text.split('\n')[:self.MAX_LINES + 1]:
            line = line.replace('\t', '    ')
            if len(line) > 62:
                line = line[:61] + '…'
            color = '#7a5a34' if line.strip().startswith('#') else '#34240f'
            self.stage.create_text(ox + 54, y, text=line, anchor='w', font=(mono, 10), fill=color)
            y += 17.5
        canvas_button(self.stage, self.W // 2, self.H - 34, 120, 34, self.i18n.t('close'), 'brown',
                      self.top.destroy, (font, 10, 'bold'))
        # 卷轴窗口顶部本来就是木头并写着标题，只需要加拖动和关闭
        add_titlebar(self.top, self.stage, self.W, 50, '', font, self.top.destroy,
                     shift=0, draw_title=False)
        self.top._keep = self      # 防止图片被回收
        show_frameless(self.top)
        self.top.lift()
        self.top.focus_force()
