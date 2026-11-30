#!/usr/bin/env python3
"""
Linux Script Manager - 第2段：脚本核心 (lsm_core.py)
负责：读取/解析脚本、修改权限标记、在终端中运行脚本。
这一段不含任何界面代码。
Copyright (C) 2025 JTLIAW  MIT License
"""

import os
import glob
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def base_path(*parts):
    """程序所在目录下的路径（不受启动时所在目录影响）"""
    return os.path.join(BASE_DIR, *parts)


def create_default_scripts(script_dir):
    """创建默认示例脚本文件（仅当 scripts 目录不存在时）"""
    scripts_info = [
        ('backup-tool.sh', 'Backup Tool', False, 'File backup and recovery / 文件备份和恢复'),
        ('network-diag.sh', 'Network Diagram', False, 'Network connection diagnostics / 网络连接诊断工具'),
        ('fix-usb.sh', 'Fix USB', False, 'Detect and fix USB issues / 检测并修复USB设备问题'),
        ('usb-info.sh', 'USB Info', False, 'View USB device details / 查看USB设备详细信息'),
        ('format-usb.sh', 'Format USB', True, 'Quick format USB device / 快速格式化USB设备'),
        ('disk-clean.sh', 'Disk Clean', True, 'Clean temp files and cache / 清理临时文件和缓存')
    ]
    for script_name, display_name, requires_sudo, description in scripts_info:
        script_path = os.path.join(script_dir, script_name)
        content = f'''#!/bin/bash
# {display_name}
# DESCRIPTION: {description}
# REQUIRES_SUDO: {'true' if requires_sudo else 'false'}

echo "=== {display_name} ==="
echo "This is a sample script / 这是一个示例脚本"
echo "Running task... / 正在执行任务..."
for i in 1 2 3 4 5; do
    echo "Progress: $i/5 / 进度: $i/5"
    sleep 0.5
done
echo "Execution completed / 执行完成！"
'''
        with open(script_path, 'w') as f:
            f.write(content)
        os.chmod(script_path, 0o755)


def parse_script_info(script_path, default_desc):
    """解析脚本头部信息。支持：
       # DISPLAY_NAME:  显示名称
       # DESCRIPTION:   说明
       # REQUIRES_SUDO: true/false
       # ICON:          默认图标文件名（可选，例如 usb.png）
    """
    try:
        script_name = os.path.basename(script_path)
        base_name = script_name.replace('.sh', '')
        display_name = ' '.join(
            word.capitalize()
            for word in base_name.replace('-', ' ').replace('_', ' ').split())

        requires_sudo = False
        description = default_desc
        icon_hint = None

        with open(script_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()

        for line in lines[:20]:
            line = line.strip()
            if line.startswith('# DESCRIPTION:'):
                description = line.split('# DESCRIPTION:')[1].strip()
            elif line.startswith('# REQUIRES_SUDO:'):
                requires_sudo = 'true' in line.lower()
            elif line.startswith('# DISPLAY_NAME:'):
                display_name = line.split('# DISPLAY_NAME:')[1].strip()
            elif line.startswith('# ICON:'):
                icon_hint = line.split('# ICON:')[1].strip()
            elif line.startswith('#'):
                if description == default_desc and len(line) > 2 and not line.startswith('#!/'):
                    potential_desc = line[1:].strip()
                    if potential_desc and not any(
                            x in potential_desc.upper()
                            for x in ['REQUIRES_SUDO', 'DISPLAY_NAME', 'ICON:']):
                        description = potential_desc

        return {
            'path': script_path,
            'name': script_name,
            'display_name': display_name,
            'description': description,
            'requires_sudo': requires_sudo,
            'icon_hint': icon_hint,
        }
    except Exception as e:
        print(f"Error parsing script {script_path}: {e}")
        return None


def load_scripts(script_dir, default_desc):
    """加载 scripts 目录中的所有 .sh 脚本"""
    scripts = []
    for script_file in glob.glob(os.path.join(script_dir, "*.sh")):
        if os.path.isfile(script_file):
            if not os.access(script_file, os.X_OK):
                try:
                    os.chmod(script_file, 0o755)
                except OSError:
                    pass
            info = parse_script_info(script_file, default_desc)
            if info:
                scripts.append(info)
    scripts.sort(key=lambda x: x['display_name'])
    return scripts


def write_sudo_flag(script):
    """把 REQUIRES_SUDO 写回脚本文件。出错时抛出异常。"""
    with open(script['path'], 'r', encoding='utf-8') as f:
        lines = f.readlines()

    sudo_value = 'true' if script['requires_sudo'] else 'false'
    updated = False
    for i, line in enumerate(lines):
        if '# REQUIRES_SUDO:' in line:
            lines[i] = f"# REQUIRES_SUDO: {sudo_value}\n"
            updated = True
            break

    if not updated:
        for i, line in enumerate(lines):
            if line.startswith('#!/'):
                lines.insert(i + 1, f"# REQUIRES_SUDO: {sudo_value}\n")
                break

    with open(script['path'], 'w', encoding='utf-8') as f:
        f.writelines(lines)


def check_command(command):
    """检查命令是否存在"""
    try:
        subprocess.run(['which', command], check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError:
        return False


def get_terminal():
    """获取可用的终端 - 优先使用 QTerminal (Lubuntu默认)"""
    terminals = ['qterminal', 'lxterminal', 'gnome-terminal',
                 'konsole', 'xfce4-terminal', 'xterm']
    for terminal in terminals:
        if check_command(terminal):
            return terminal
    return None


def run_in_terminal(script, press_enter_text):
    """在终端中运行脚本（沿用原版的各终端兼容写法）。出错时抛出异常。"""
    script_path = os.path.abspath(script['path'])
    terminal = get_terminal()
    sudo = script['requires_sudo']

    if not terminal:
        # 没找到终端：直接执行（不推荐）
        if sudo:
            if check_command('pkexec'):
                subprocess.Popen(['pkexec', 'bash', script_path])
            else:
                subprocess.Popen(['sudo', 'bash', script_path])
        else:
            subprocess.Popen(['bash', script_path])
        return

    pe = press_enter_text
    if 'qterminal' in terminal:
        prefix = 'sudo bash' if sudo else 'bash'
        subprocess.Popen([terminal, '-e', 'bash', '-c',
                          f'{prefix} "{script_path}"; echo ""; echo "{pe}"; read'])
    elif 'lxterminal' in terminal:
        prefix = 'sudo bash' if sudo else 'bash'
        cmd = f'bash -c "{prefix} \\"{script_path}\\"; echo \\"\\n{pe}\\"; read"'
        subprocess.Popen([terminal, '--command', cmd])
    elif 'konsole' in terminal:
        if sudo:
            subprocess.Popen([terminal, '--hold', '-e', 'sudo', 'bash', script_path])
        else:
            subprocess.Popen([terminal, '--hold', '-e', 'bash', script_path])
    else:
        prefix = 'sudo bash' if sudo else 'bash'
        cmd = f'bash -c \'{prefix} "{script_path}"; echo "\\n{pe}"; read\''
        subprocess.Popen([terminal, '-e', cmd])


def open_terminal_at(directory):
    """打开一个终端。没有终端时返回 False。"""
    terminal = get_terminal()
    if not terminal:
        return False
    subprocess.Popen([terminal], cwd=os.path.abspath(directory))
    return True


def read_script_head(script_path, max_lines=40):
    """读取脚本开头若干行，供羊皮纸预览使用"""
    try:
        out = []
        with open(script_path, 'r', encoding='utf-8', errors='ignore') as f:
            for i, line in enumerate(f):
                if i >= max_lines:
                    out.append('...')
                    break
                out.append(line.rstrip('\n'))
        return '\n'.join(out)
    except Exception as e:
        return f"# {e}"
