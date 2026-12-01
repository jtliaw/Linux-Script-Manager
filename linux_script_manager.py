#!/usr/bin/env python3
"""
Linux Script Manager  （木框 · 羊皮纸 · 藤蔓 主题版）

Copyright (C) 2025 JTLIAW

Licensed under the MIT License. See the LICENSE file for details.

本程序分成几个文件，需要放在同一个文件夹：
  linux_script_manager.py  第6段：主界面（本文件）
  lsm_i18n.py              第1段：中英文文字
  lsm_core.py              第2段：脚本读取 / 运行
  lsm_art.py               第3段：木框、羊皮纸、藤蔓等美术（程序即时绘制）
  lsm_icons.py             第4段：图标管理（备用图标 / 手动更换）
  lsm_widgets.py           第5段：按钮、滚动区、图标选择窗、卷轴预览窗
  lsm_x11.py               第7段：去掉系统外框（窗口仍由窗口管理器正常管理）
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageTk

from lsm_i18n import I18n
import lsm_core as core
import lsm_art as art
from lsm_icons import IconManager
import lsm_widgets
import lsm_x11
from lsm_widgets import (canvas_button, ScrollCanvas, make_scrollbar,
                         IconPicker, CodeScroll, add_titlebar, title_extra)

# ★ 木头标题栏开关：True = 自己画的木头标题栏（无系统边框）
#   若在你的桌面上出现问题（任务栏不显示、无法最小化等），有三种退回系统标题栏的办法：
#   1) 把下面的 True 改成 False
#   2) 运行时加参数：  python3 linux_script_manager.py --system-titlebar
#   3) 设置环境变量：  LSM_SYSTEM_TITLEBAR=1
WOOD_TITLEBAR = True
if '--system-titlebar' in sys.argv or os.environ.get('LSM_SYSTEM_TITLEBAR') == '1':
    WOOD_TITLEBAR = False
lsm_widgets.BORDERLESS = WOOD_TITLEBAR

WIN_W, WIN_H = 900, 720
BORDER = 36            # 木框更厚
CORNER = 26            # 窗口四角的圆角半径
CARD_W, CARD_H = 372, 158
GAP_X, GAP_Y = 12, 20


class LinuxScriptManager:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()          # 先隐藏，去掉系统标题栏之后再显示
        self.i18n = I18n('zh')  # 默认中文
        self.root.title(self.i18n.t('title'))
        self.te = title_extra()
        self.root.geometry(f"{WIN_W}x{WIN_H + self.te}")
        self.root.resizable(False, False)
        self.font_family = art.pick_font(self.root)

        self.icons = IconManager()
        self.icon_images = []   # 防止图片被垃圾回收

        # 脚本目录（以程序所在位置为准）
        self.script_dir = core.base_path('scripts')
        if not os.path.exists(self.script_dir):
            os.makedirs(self.script_dir)
            core.create_default_scripts(self.script_dir)

        self.scripts = []
        self.load_scripts()
        self.set_window_icon()
        self.create_ui()

    # ------------------------------------------------------------ 基础
    def F(self, size, bold=False):
        return (self.font_family, size, 'bold') if bold else (self.font_family, size)

    def set_window_icon(self):
        try:
            p = core.base_path('linux-tool.png')
            if os.path.exists(p):
                img = Image.open(p).resize((256, 256), Image.Resampling.LANCZOS)
                ph = ImageTk.PhotoImage(img)
                self.root.iconphoto(True, ph)
                self.icon_images.append(ph)
        except Exception as e:
            print(f"Icon setup error: {e}")

    def load_scripts(self):
        self.scripts = core.load_scripts(self.script_dir, self.i18n.t('system_tool'))

    # ------------------------------------------------------------ 界面骨架
    def create_ui(self):
        """（重新）创建整个界面"""
        for w in self.root.winfo_children():
            w.destroy()
        self.icon_images = self.icon_images[:1]   # 只保留窗口图标
        self._tips = None

        te = self.te
        self.stage = tk.Canvas(self.root, width=WIN_W, height=WIN_H + te, highlightthickness=0, bd=0)
        self.stage.pack()
        self._bg_img = ImageTk.PhotoImage(art.window_background(WIN_W, WIN_H + te, BORDER, te, CORNER))
        self.stage.create_image(0, 0, image=self._bg_img, anchor='nw', tags=('chrome',))

        self.create_header()
        self.create_cards_area()
        self.create_footer()
        self.display_cards()
        # 木头标题栏：内容整体下移，标题写在木头上
        add_titlebar(self.root, self.stage, WIN_W, BORDER + te, self.i18n.t('title'),
                     self.font_family, self.root.quit, self.minimize, shift=te)

    def create_header(self):
        s = self.stage
        lan = ImageTk.PhotoImage(art.lantern(86))
        self.icon_images.append(lan)
        s.create_image(BORDER + 34, BORDER + 50, image=lan)
        s.create_text(BORDER + 96, BORDER + 34, text=self.i18n.t('title'), anchor='w',
                      font=self.F(23, True), fill=art.INK)
        s.create_text(BORDER + 98, BORDER + 72, text=self.i18n.t('subtitle'), anchor='w',
                      font=self.F(11), fill=art.TEXT)

    def create_cards_area(self):
        ax, ay = BORDER + 14, BORDER + 98
        aw, ah = WIN_W - 2 * (BORDER + 14) - 18, WIN_H - ay - 96
        bg = art.window_background(WIN_W, WIN_H + self.te, BORDER, self.te, CORNER).crop(
            (ax, ay + self.te, ax + aw, ay + self.te + ah))
        self.area = ScrollCanvas(self.root, aw, ah, bg)
        self.stage.create_window(ax, ay, window=self.area, anchor='nw')
        sb = make_scrollbar(self.root)
        self.area.attach_scrollbar(sb)
        self.stage.create_window(ax + aw + 3, ay, window=sb, anchor='nw', height=ah)

    def create_footer(self):
        s = self.stage
        y = WIN_H - BORDER - 42
        s.create_text(BORDER + 18, y - 4, text=f"{self.i18n.t('script_dir')}: {os.path.abspath(self.script_dir)}",
                      anchor='w', font=self.F(8), fill=art.TEXT_SOFT)
        s.create_text(BORDER + 18, y + 16, text=self.i18n.t('right_click_tip'),
                      anchor='w', font=self.F(8), fill=art.TEXT_SOFT)
        f = self.F(10, True)
        x = WIN_W - BORDER - 18
        for text, kind, cmd in ((self.i18n.t('quit'), 'red', self.root.quit),
                                (self.i18n.t('terminal'), 'brown', self.open_terminal),
                                (self.i18n.t('refresh'), 'green', self.refresh_scripts),
                                (self.get_lang_text(), 'gold', self.toggle_language)):
            w = 84
            canvas_button(s, x - w // 2, y, w, 32, text, kind, cmd, f)
            x -= w + 12

    # ------------------------------------------------------------ 语言
    def get_lang_text(self):
        return "English" if self.i18n.lang == 'zh' else "中文"

    def toggle_language(self):
        new_lang = 'en' if self.i18n.lang == 'zh' else 'zh'
        self.i18n.set_language(new_lang)
        self.root.title(self.i18n.t('title'))
        self.load_scripts()      # 默认说明文字会随语言变化，所以重新读取
        self.create_ui()

    # ------------------------------------------------------------ 卡片
    def display_cards(self):
        a = self.area
        a.clear()
        if not self.scripts:
            a.create_text(a.view_w // 2, 120, text=self.i18n.t('no_scripts'), font=self.F(12),
                          fill=art.TEXT_SOFT, justify='center')
            a.set_content_height(0)
            return

        total_w = 2 * CARD_W + GAP_X
        left = (a.view_w - total_w) // 2
        rows = 0
        for i, script in enumerate(self.scripts):
            r, c = divmod(i, 2)
            x = left + c * (CARD_W + GAP_X)
            y = 10 + r * (CARD_H + GAP_Y)
            self.draw_card(x, y, script, i)
            rows = r + 1
        a.set_content_height(10 + rows * (CARD_H + GAP_Y))

    def draw_card(self, x, y, script, idx):
        a = self.area
        tag = f'card{idx}'
        pad = art.CARD_PAD   # 卡片图片四周的阴影留白
        normal = ImageTk.PhotoImage(art.card_image(CARD_W, CARD_H, False))
        hover = ImageTk.PhotoImage(art.card_image(CARD_W, CARD_H, True))
        a._refs += [normal, hover]
        card_img = a.create_image(x - pad, y - pad, image=normal, anchor='nw', tags=(tag,))

        # ---- 左侧：木牌 + 图标（右键 / 单击都可以更换）
        pl_tag = f'plq{idx}'
        plaque = ImageTk.PhotoImage(art.plaque_image(art.PLAQUE))
        a._refs.append(plaque)
        px, py = x + 18 + art.PLAQUE // 2, y + 22 + art.PLAQUE // 2 + 8
        a.create_image(px, py, image=plaque, tags=(tag, pl_tag))
        ipath = self.icons.resolve(script)
        if ipath:
            ph = ImageTk.PhotoImage(self.icons.thumb(ipath, art.PLAQUE - 22))
            a._refs.append(ph)
            a.create_image(px, py + 1, image=ph, tags=(tag, pl_tag))
        a.tag_bind(pl_tag, '<Button-3>', lambda e, s=script: self.icon_menu(e, s))
        a.tag_bind(pl_tag, '<Double-Button-1>', lambda e, s=script: self.change_icon(s))

        # ---- 文字
        tx = x + 18 + art.PLAQUE + 22 - 6
        name = script['display_name']
        tsize = 15 if len(name) <= 16 else (13 if len(name) <= 20 else 11)
        a.create_text(tx, y + 30, text=name, anchor='w',
                      font=self.F(tsize, True), fill=art.INK, tags=(tag,))
        a.create_text(tx, y + 52, text=script['description'], anchor='nw', width=CARD_W - (tx - x) - 8,
                      font=self.F(9), fill=art.TEXT, tags=(tag,))

        perm_text = self.i18n.t('requires_sudo') if script['requires_sudo'] else self.i18n.t('normal_user')
        perm_color = art.RED_WARN if script['requires_sudo'] else art.GREEN_OK
        perm = a.create_text(tx, y + 96, text=f"{self.i18n.t('perm_label')}: {perm_text}", anchor='w',
                             font=self.F(9, True), fill=perm_color, tags=(tag, f'perm{idx}'))

        def toggle_sudo(_e, s=script, pid=perm):
            s['requires_sudo'] = not s['requires_sudo']
            try:
                core.write_sudo_flag(s)
            except Exception as ex:
                messagebox.showerror(self.i18n.t('error'), f"{self.i18n.t('script_run_error')}: {ex}")
                return
            self.display_cards_keep_scroll()
            t = self.i18n.t('requires_sudo') if s['requires_sudo'] else self.i18n.t('normal_user')
            messagebox.showinfo(self.i18n.t('success'),
                                f"{self.i18n.t('script_updated')}: {s['display_name']}\n"
                                f"{self.i18n.t('perm_updated')}: {t}")

        a.tag_bind(f'perm{idx}', '<ButtonRelease-1>', toggle_sudo)
        a.tag_bind(f'perm{idx}', '<Enter>', lambda e: a.configure(cursor='hand2'))
        a.tag_bind(f'perm{idx}', '<Leave>', lambda e: a.configure(cursor=''))

        # ---- 启动按钮：需要管理员=绿，普通=黄（和参考图一致）
        kind = 'green' if script['requires_sudo'] else 'yellow'
        bw, bh = 150, 34
        bx = x + CARD_W - 18 - bw // 2 - 6
        bx = tx + (CARD_W - (tx - x) - 14) // 2
        canvas_button(a, bx, y + CARD_H - 26, bw, bh, self.i18n.t('launch'), kind,
                      lambda s=script: self.run_script(s), self.F(11, True))

        # ---- 卡片悬停高亮 + 滚轮透传
        def on_enter(_e):
            a.itemconfigure(card_img, image=hover)

        def on_leave(_e):
            a.itemconfigure(card_img, image=normal)

        a.tag_bind(tag, '<Enter>', on_enter, add='+')
        a.tag_bind(tag, '<Leave>', on_leave, add='+')

    def display_cards_keep_scroll(self):
        first = self.area.yview()[0]
        self.display_cards()
        self.area.yview_moveto(first)

    # ------------------------------------------------------------ 图标更换
    def icon_menu(self, event, script):
        m = tk.Menu(self.root, tearoff=0, bg='#f1e2bb', fg=art.INK, activebackground='#c9a23c',
                    activeforeground=art.INK, bd=1, relief='solid', font=self.F(10))
        m.add_command(label=self.i18n.t('change_icon'), command=lambda: self.change_icon(script))
        m.add_command(label=self.i18n.t('reset_icon'), command=lambda: self.reset_icon(script))
        m.add_separator()
        m.add_command(label=self.i18n.t('view_code'), command=lambda: CodeScroll(self.root, self, script))
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

    def change_icon(self, script):
        IconPicker(self.root, self, script)

    def reset_icon(self, script):
        self.icons.reset_icon(script['name'])
        self.on_icon_changed()

    def on_icon_changed(self):
        self.display_cards_keep_scroll()

    # ------------------------------------------------------------ 动作
    def run_script(self, script):
        thread = threading.Thread(target=self._run_script_thread, args=(script,))
        thread.daemon = True
        thread.start()

    def _run_script_thread(self, script):
        try:
            core.run_in_terminal(script, self.i18n.t('press_enter'))
        except Exception as e:
            msg = f"{self.i18n.t('script_run_error')}: {e}"
            self.root.after(0, lambda: messagebox.showerror(self.i18n.t('error'), msg))

    def open_terminal(self):
        try:
            ok = core.open_terminal_at(self.script_dir)
        except Exception as e:
            messagebox.showerror(self.i18n.t('error'), f"{self.i18n.t('terminal_open_error')}: {e}")
            return
        if not ok:
            messagebox.showerror(self.i18n.t('error'), self.i18n.t('terminal_not_found'))

    def refresh_scripts(self):
        self.load_scripts()
        self.icons.load_map()
        self.display_cards()
        messagebox.showinfo(self.i18n.t('success'),
                            f"{self.i18n.t('scripts_refreshed')} {len(self.scripts)} {self.i18n.t('scripts')}")

    def minimize(self):
        """最小化（窗口由窗口管理器管理，所以可以直接最小化，任务栏里也能找回）"""
        self.root.iconify()

    def strip_main(self, tier=1):
        """去掉系统外框，然后检查窗口管理器是不是真的听话；不听话就换下一招"""
        r = self.root
        lsm_x11.strip(r)
        r.withdraw()
        r.update_idletasks()
        r.deiconify()
        r.after(500, lambda: self._verify_frame(tier))

    def _verify_frame(self, tier):
        r = self.root
        if lsm_x11.has_frame(r) is not True:
            return                      # 外框已消失（或无法判断）：保持木头标题栏
        try:
            if tier == 1:               # 第二招：把窗口类型设为 splash（多数窗口管理器不给它画外框）
                r.withdraw()
                r.attributes('-type', 'splash')
                r.update_idletasks()
                r.deiconify()
                self.strip_main(2)
                return
            r.withdraw()                # 两招都没用：退回系统标题栏，避免出现两条标题栏
            r.attributes('-type', 'normal')
            r.deiconify()
        except tk.TclError:
            pass
        self.use_system_titlebar()

    def use_system_titlebar(self):
        lsm_widgets.BORDERLESS = False
        lsm_x11.clear_shape(self.root)
        self.te = 0
        self.root.geometry(f"{WIN_W}x{WIN_H}")
        self.create_ui()

    def run(self):
        x = (self.root.winfo_screenwidth() // 2) - (WIN_W // 2)
        y = max(0, (self.root.winfo_screenheight() // 2) - ((WIN_H + self.te) // 2))
        size = f"{WIN_W}x{WIN_H + self.te}"
        self.root._geo = f"{size}+{x}+{y}"
        self.root._radius = CORNER
        if lsm_widgets.BORDERLESS:
            lsm_widgets.show_frameless(self.root)      # 屏幕外去外框，再回到中间显示
            self.root.after(500, lambda: self._verify_frame(1))
        else:
            self.root.geometry(self.root._geo)
            self.root.deiconify()
        self.root.mainloop()


def main():
    try:
        app = LinuxScriptManager()
        app.run()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Application startup error: {e}")
        print("Please ensure Python3 and Tkinter are installed")
        print("On Ubuntu/Debian: sudo apt install python3-tk python3-pil python3-pil.imagetk")


if __name__ == "__main__":
    main()
