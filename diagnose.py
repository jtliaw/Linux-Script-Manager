#!/usr/bin/env python3
"""
Linux Script Manager - 诊断工具 (diagnose.py)

程序打不开、出现「非法指令」「段错误」时，运行它：
    python3 diagnose.py
它会逐项测试，找出到底是哪个环节崩溃，并把结果存到 diagnose_report.txt
（把屏幕上的内容或这个文件发给开发者即可）。
这个工具只用 Python 标准库，本身不会崩溃。
"""

import os
import sys
import signal
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, 'diagnose_report.txt')
lines = []


def out(s=''):
    print(s)
    lines.append(s)


def cpu_info():
    model, flags = '?', set()
    try:
        with open('/proc/cpuinfo') as f:
            for ln in f:
                if ln.startswith('model name') and model == '?':
                    model = ln.split(':', 1)[1].strip()
                elif ln.startswith('flags') and not flags:
                    flags = set(ln.split(':', 1)[1].split())
    except Exception:
        pass
    return model, flags


def run(py, code, timeout=60):
    """在子进程里运行一小段代码，返回 (是否成功, 说明)"""
    try:
        p = subprocess.run([py, '-c', code], capture_output=True, text=True, timeout=timeout, cwd=HERE)
    except subprocess.TimeoutExpired:
        return False, '超时（卡住了）'
    except Exception as e:
        return False, str(e)
    if p.returncode == 0:
        return True, '正常'
    if p.returncode < 0:
        try:
            name = signal.Signals(-p.returncode).name
        except Exception:
            name = f'信号{-p.returncode}'
        meaning = {'SIGILL': '非法指令：CPU 不支持这个程序里的指令', 'SIGSEGV': '段错误：程序内存访问出错',
                   'SIGABRT': '程序异常中止', 'SIGBUS': '总线错误'}.get(name, '')
        return False, f'崩溃！{name} {meaning}'.strip()
    err = (p.stderr or '').strip().splitlines()
    return False, '报错：' + (err[-1] if err else f'退出码 {p.returncode}')


TESTS = [
    ('Tk 界面库 (tkinter)', 'import tkinter', False),
    ('Pillow 基础', 'from PIL import Image; Image.new("RGB",(4,4))', False),
    ('Pillow 滤镜/缩放/绘图',
     'from PIL import Image, ImageFilter, ImageDraw; im=Image.new("RGB",(64,64)); '
     'im.filter(ImageFilter.GaussianBlur(3)); im.resize((32,32), Image.LANCZOS); '
     'ImageDraw.Draw(im).rounded_rectangle([1,1,30,30],5,fill=1)', False),
    ('Pillow 的 Tk 支持 (ImageTk)', 'from PIL import ImageTk', False),
    ('程序的美术生成',
     f'import sys; sys.path.insert(0,{HERE!r}); import lsm_art as a; '
     'a.window_background(300,240,20,0,10); a.card_image(120,60)', False),
    ('（参考）numpy', 'import numpy', True),
]
DISPLAY_TESTS = [
    ('打开一个 Tk 窗口', 'import tkinter as tk; r=tk.Tk(); r.update(); r.destroy()'),
    ('X11 去外框/圆角调用',
     f'import sys; sys.path.insert(0,{HERE!r}); import tkinter as tk, lsm_x11; r=tk.Tk(); r.update(); '
     'lsm_x11.strip(r); lsm_x11.round_corners(r,100,100,10); lsm_x11.frame_top(r); r.destroy()'),
    ('完整启动程序（不进入主循环）',
     f'import sys; sys.path.insert(0,{HERE!r}); import linux_script_manager as m; '
     'app=m.LinuxScriptManager(); app.root.update(); app.root.destroy()'),
]


def interpreters():
    cands = []
    venv = os.path.join(HERE, 'venv', 'bin', 'python3')
    for label, p in (('当前使用的 Python', sys.executable), ('虚拟环境 venv', venv),
                     ('系统 Python', '/usr/bin/python3')):
        if p and os.path.exists(p) and not any(os.path.abspath(p) == os.path.abspath(c[1]) for c in cands):
            cands.append((label, p))
    return cands


def main():
    out('=== Linux Script Manager 诊断 ===')
    model, flags = cpu_info()
    out(f'CPU: {model}')
    want = ['sse3', 'ssse3', 'sse4_1', 'sse4_2', 'avx', 'avx2']
    out('CPU 指令支持: ' + '  '.join(f"{w}:{'有' if (w in flags or (w == 'sse3' and 'pni' in flags)) else '无'}" for w in want))
    out(f'DISPLAY: {os.environ.get("DISPLAY") or "(无)"}')
    out()
    results = {}
    for label, py in interpreters():
        out(f'--- {label}: {py}')
        v = subprocess.run([py, '-c', 'import sys;print(sys.version.split()[0])'], capture_output=True, text=True)
        out(f'    Python {v.stdout.strip()}')
        core_ok = True
        for name, code, optional in TESTS:
            ok, msg = run(py, code)
            mark = '✓' if ok else ('·' if optional else '✗')
            out(f'    {mark} {name}: {msg}')
            if not ok and not optional:
                core_ok = False
        if os.environ.get('DISPLAY'):
            for name, code in DISPLAY_TESTS:
                ok, msg = run(py, code)
                out(f'    {"✓" if ok else "✗"} {name}: {msg}')
                if not ok:
                    core_ok = False
        results[label] = (py, core_ok)
        out()
    good = [(l, p) for l, (p, ok) in results.items() if ok]
    out('=== 结论 ===')
    if good:
        l, p = good[0]
        out(f'能正常工作的是: {l}')
        out(f'请这样启动:  {p} {os.path.join(HERE, "linux_script_manager.py")}')
        if any(not ok for _, (_, ok) in results.items()):
            out('（另一个 Python 有问题，通常是 pip 下载的预编译包不适合这台电脑的 CPU；')
            out('  改用系统自带的 Python / Pillow 即可：sudo apt install python3-pil python3-pil.imagetk python3-tk）')
    else:
        out('没有任何 Python 能完整通过测试，请把上面带 ✗ 的几行发给开发者。')
        out('常见处理：sudo apt install --reinstall python3-pil python3-pil.imagetk python3-tk')
    try:
        with open(REPORT, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        print(f'\n报告已保存: {REPORT}')
    except Exception:
        pass


if __name__ == '__main__':
    main()
