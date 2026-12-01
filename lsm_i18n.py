#!/usr/bin/env python3
"""
Linux Script Manager - 第1段：语言文字 (lsm_i18n.py)
Copyright (C) 2025 JTLIAW  MIT License
"""


class I18n:
    """国际化翻译类"""
    LANGUAGES = {
        'zh': {
            'title': 'Linux脚本管理器',
            'subtitle': '快速访问和管理您的Linux脚本工具',
            'no_scripts': '暂无可用脚本\n请将.sh脚本文件放入scripts目录',
            'script_dir': '脚本目录',
            'refresh': '刷新',
            'terminal': '终端',
            'quit': '退出',
            'launch': '启动工具',
            'requires_sudo': '需要管理员权限',
            'normal_user': '普通权限',
            'perm_label': '权限',
            'ready': '就绪',
            'success': '成功',
            'error': '错误',
            'script_updated': '已更新',
            'perm_updated': '权限已更新',
            'script_run_error': '执行脚本时出错',
            'terminal_not_found': '未找到可用的终端程序',
            'terminal_open_error': '无法打开终端',
            'scripts_refreshed': '脚本列表已刷新，共找到',
            'scripts': '个脚本',
            'system_tool': '系统工具脚本',
            'menu_language': '语言',
            'menu_english': '英文',
            'menu_chinese': '中文',
            'press_enter': '按Enter关闭',
            # 图标相关
            'change_icon': '更换图标…',
            'reset_icon': '恢复默认图标',
            'view_code': '查看脚本预览',
            'icon_picker_title': '选择图标',
            'icon_picker_hint': '点击一个图标即可套用到：',
            'icon_from_file': '从电脑选择图片…',
            'icon_reset': '恢复默认',
            'cancel': '取消',
            'icon_changed': '图标已更换',
            'icon_file_error': '无法使用这个图片',
            'code_preview': '脚本预览',
            'close': '关闭',
            'right_click_tip': '提示：右键点击图标可更换',
        },
        'en': {
            'title': 'Linux Script Manager',
            'subtitle': 'Quick access and management of your Linux script tools',
            'no_scripts': 'No scripts available\nPlease put .sh script files in the scripts directory',
            'script_dir': 'Script Directory',
            'refresh': 'Refresh',
            'terminal': 'Terminal',
            'quit': 'Quit',
            'launch': 'Launch Tool',
            'requires_sudo': 'Admin required',
            'normal_user': 'Standard user',
            'perm_label': 'Permission',
            'ready': 'Ready',
            'success': 'Success',
            'error': 'Error',
            'script_updated': 'Updated',
            'perm_updated': 'Permission Updated',
            'script_run_error': 'Error running script',
            'terminal_not_found': 'No terminal found',
            'terminal_open_error': 'Cannot open terminal',
            'scripts_refreshed': 'Script list refreshed, found',
            'scripts': 'scripts',
            'system_tool': 'System Tool Script',
            'menu_language': 'Language',
            'menu_english': 'English',
            'menu_chinese': '中文',
            'press_enter': 'Press Enter to close',
            # icons
            'change_icon': 'Change icon...',
            'reset_icon': 'Reset to default icon',
            'view_code': 'Preview script',
            'icon_picker_title': 'Choose an icon',
            'icon_picker_hint': 'Click an icon to apply it to:',
            'icon_from_file': 'Pick image from computer...',
            'icon_reset': 'Reset default',
            'cancel': 'Cancel',
            'icon_changed': 'Icon changed',
            'icon_file_error': 'Cannot use this image',
            'code_preview': 'Script preview',
            'close': 'Close',
            'right_click_tip': 'Tip: right-click an icon to change it',
        }
    }

    def __init__(self, lang='zh'):
        self.lang = lang if lang in self.LANGUAGES else 'zh'

    def t(self, key):
        """获取翻译文本"""
        return self.LANGUAGES[self.lang].get(key, key)

    def set_language(self, lang):
        """切换语言"""
        if lang in self.LANGUAGES:
            self.lang = lang
