"""
UI样式定义模块
现代工程UI风格 - 极简、精致、专业
"""

# ==================== 配色系统 ====================
COLORS = {
    # 背景层次 (严格的灰度梯度)
    'bg_base': '#0A0A0A',            # 最深 - 预览区
    'bg_dark': '#111111',            # 深色 - 主窗口
    'bg_main': '#181818',            # 主背景
    'bg_elevated': '#1F1F1F',        # 卡片/面板
    'bg_input': '#262626',           # 输入框背景
    'bg_hover': '#2A2A2A',           # 悬停
    'bg_active': '#333333',          # 激活/按下
    
    # 主色调 - 电光紫
    'primary': '#A78BFA',            # 主色 (柔和紫)
    'primary_light': '#C4B5FD',      # 浅主色
    'primary_dark': '#8B5CF6',       # 深主色
    'primary_glow': 'rgba(167, 139, 250, 0.15)',  # 发光效果
    
    # 功能色
    'success': '#34D399',            # 成功 - 翡翠绿
    'success_hover': '#6EE7B7',
    'warning': '#FBBF24',            # 警告
    'error': '#F87171',              # 错误
    
    # 文字层次 (严格对比度)
    'text_primary': '#FAFAFA',       # 主文字
    'text_secondary': '#A3A3A3',     # 次要
    'text_tertiary': '#737373',      # 辅助
    'text_disabled': '#525252',      # 禁用
    'text_hint': '#404040',          # 最弱提示
    
    # 边框 (极简使用)
    'border': '#2A2A2A',
    'border_subtle': '#222222',
    'border_focus': '#A78BFA',
}

# 间距系统
SPACING = {
    'xs': 4,
    'sm': 8,
    'md': 12,
    'lg': 16,
    'xl': 24,
    'xxl': 32,
}

# ==================== 全局样式表 ====================
GLOBAL_STYLESHEET = f"""
/* ==================== 基础重置 ==================== */
* {{
    margin: 0;
    padding: 0;
    outline: none;
}}

QWidget {{
    font-family: "SF Pro Display", "Segoe UI", "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
    color: {COLORS['text_primary']};
    background-color: transparent;
}}

QMainWindow {{
    background-color: {COLORS['bg_dark']};
}}

/* ==================== 标签 ==================== */
QLabel {{
    background: transparent;
    border: none;
    padding: 0;
}}

/* ==================== 按钮 - 完全覆盖原生样式 ==================== */
QPushButton {{
    background-color: #2D2D2D;
    border: none;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #404040 #404040 #505050 #404040;
    border-radius: 6px;
    padding: 0 16px;
    min-height: 34px;
    font-weight: 500;
    font-size: 13px;
    color: #D4D4D4;
    outline: none;
}}

QPushButton:hover {{
    background-color: #3A3A3A;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #555555 #555555 {COLORS['primary']} #555555;
    color: #FFFFFF;
}}

QPushButton:pressed {{
    background-color: #454545;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #606060 #606060 {COLORS['primary_light']} #606060;
}}

QPushButton:disabled {{
    background-color: #1A1A1A;
    border-style: solid;
    border-width: 1px;
    border-color: #252525;
    color: #505050;
}}

/* 主要按钮 - 底部紫色高亮 */
QPushButton[class="primary"] {{
    background-color: #3D3D3D;
    border: none;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #505050 #505050 {COLORS['primary']} #505050;
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 13px;
    padding: 0 20px;
    outline: none;
}}

QPushButton[class="primary"]:hover {{
    background-color: #484848;
    border-style: solid;
    border-width: 1px 1px 3px 1px;
    border-color: {COLORS['primary']} {COLORS['primary']} {COLORS['primary_light']} {COLORS['primary']};
    color: #FFFFFF;
}}

QPushButton[class="primary"]:pressed {{
    background-color: #525252;
    border-style: solid;
    border-width: 1px 1px 3px 1px;
    border-color: {COLORS['primary_light']} {COLORS['primary_light']} #DDD6FE {COLORS['primary_light']};
}}

/* 成功按钮 - 底部绿色高亮 */
QPushButton[class="success"] {{
    background-color: #1F3D30;
    border: none;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #2A5040 #2A5040 {COLORS['success']} #2A5040;
    border-radius: 6px;
    color: {COLORS['success']};
    font-weight: 600;
    font-size: 13px;
    outline: none;
}}

QPushButton[class="success"]:hover {{
    background-color: #2A4D3E;
    border-style: solid;
    border-width: 1px 1px 3px 1px;
    border-color: {COLORS['success']} {COLORS['success']} {COLORS['success_hover']} {COLORS['success']};
    color: {COLORS['success_hover']};
}}

QPushButton[class="success"]:disabled {{
    background-color: #151515;
    border-style: solid;
    border-width: 1px;
    border-color: #1A2520;
    color: #3A5D4E;
}}

/* ==================== 输入框 - 明确可交互 ==================== */
QLineEdit {{
    background-color: #2A2A2A;
    border: none;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #3A3A3A #3A3A3A #4A4A4A #3A3A3A;
    border-radius: 6px;
    padding: 8px 12px;
    color: {COLORS['text_primary']};
    selection-background-color: {COLORS['primary']};
    selection-color: #0A0A0A;
}}

QLineEdit:hover {{
    background-color: #333333;
    border-color: #4A4A4A #4A4A4A #5A5A5A #4A4A4A;
}}

QLineEdit:focus {{
    background-color: #2A2A2A;
    border-color: {COLORS['primary']} {COLORS['primary']} {COLORS['primary_light']} {COLORS['primary']};
}}

/* SpinBox - 明确可交互 */
QSpinBox, QDoubleSpinBox {{
    background-color: #2A2A2A;
    border: none;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #3A3A3A #3A3A3A #4A4A4A #3A3A3A;
    border-radius: 6px;
    padding: 8px 12px;
    padding-right: 8px;
    color: {COLORS['text_primary']};
}}

QSpinBox:hover, QDoubleSpinBox:hover {{
    background-color: #333333;
    border-color: #4A4A4A #4A4A4A #5A5A5A #4A4A4A;
}}

QSpinBox:focus, QDoubleSpinBox:focus {{
    background-color: #2A2A2A;
    border-color: {COLORS['primary']} {COLORS['primary']} {COLORS['primary_light']} {COLORS['primary']};
}}

/* 完全隐藏上下箭头 */
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    width: 0;
    height: 0;
    border: none;
}}

/* ==================== 滑块 - 现代粗轨道 ==================== */
QSlider::groove:horizontal {{
    background-color: {COLORS['bg_active']};
    height: 6px;
    border-radius: 3px;
}}

QSlider::handle:horizontal {{
    background-color: {COLORS['text_primary']};
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}}

QSlider::handle:horizontal:hover {{
    background-color: {COLORS['primary']};
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
}}

QSlider::sub-page:horizontal {{
    background-color: {COLORS['primary']};
    border-radius: 3px;
}}

/* ==================== 下拉框 - 明确可交互 ==================== */
QComboBox {{
    background-color: #2A2A2A;
    border: none;
    border-style: solid;
    border-width: 1px 1px 2px 1px;
    border-color: #3A3A3A #3A3A3A #4A4A4A #3A3A3A;
    border-radius: 6px;
    padding: 8px 12px;
    padding-right: 36px;
    color: {COLORS['text_primary']};
    min-height: 20px;
}}

QComboBox:hover {{
    background-color: #333333;
    border-color: #4A4A4A #4A4A4A #5A5A5A #4A4A4A;
}}

QComboBox:focus, QComboBox:on {{
    background-color: #2A2A2A;
    border-color: {COLORS['primary']} {COLORS['primary']} {COLORS['primary_light']} {COLORS['primary']};
}}

QComboBox::drop-down {{
    border: none;
    background: transparent;
    width: 32px;
    padding-right: 8px;
}}

QComboBox::down-arrow {{
    image: none;
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #808080;
}}

QComboBox:hover::down-arrow {{
    border-top-color: #AAAAAA;
}}

QComboBox:on::down-arrow {{
    border-top-color: {COLORS['primary']};
}}

/* 下拉列表 */
QComboBox QAbstractItemView {{
    background-color: #252525;
    border: 1px solid #404040;
    border-radius: 6px;
    padding: 4px;
    outline: none;
}}

QComboBox QAbstractItemView::item {{
    padding: 10px 14px;
    border-radius: 4px;
    min-height: 24px;
    color: {COLORS['text_primary']};
    background: transparent;
}}

QComboBox QAbstractItemView::item:hover {{
    background-color: #3A3A3A;
}}

QComboBox QAbstractItemView::item:selected {{
    background-color: {COLORS['primary']};
    color: #0A0A0A;
}}

/* ==================== 单选框 - 现代圆形 ==================== */
QRadioButton {{
    spacing: 12px;
    background: transparent;
    padding: 6px 0;
    font-size: 13px;
    color: {COLORS['text_secondary']};
}}

QRadioButton:hover {{
    color: {COLORS['text_primary']};
}}

QRadioButton:checked {{
    color: {COLORS['text_primary']};
}}

QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 9px;
    border: 2px solid {COLORS['text_tertiary']};
    background: transparent;
}}

QRadioButton::indicator:hover {{
    border-color: {COLORS['primary']};
}}

QRadioButton::indicator:checked {{
    border: 6px solid {COLORS['primary']};
    background: {COLORS['text_primary']};
}}

/* ==================== 复选框 - 现代方形 ==================== */
QCheckBox {{
    spacing: 12px;
    background: transparent;
    padding: 6px 0;
    font-size: 13px;
    color: {COLORS['text_secondary']};
}}

QCheckBox:hover {{
    color: {COLORS['text_primary']};
}}

QCheckBox:checked {{
    color: {COLORS['text_primary']};
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid {COLORS['text_tertiary']};
    background: transparent;
}}

QCheckBox::indicator:hover {{
    border-color: {COLORS['primary']};
}}

QCheckBox::indicator:checked {{
    border: none;
    background-color: {COLORS['primary']};
    image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxMiIgaGVpZ2h0PSIxMiIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiMwQTBBMEEiIHN0cm9rZS13aWR0aD0iMyIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cG9seWxpbmUgcG9pbnRzPSIyMCA2IDkgMTcgNCAxMiI+PC9wb2x5bGluZT48L3N2Zz4=);
}}

/* ==================== 进度条 ==================== */
QProgressBar {{
    background-color: {COLORS['bg_active']};
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
}}

QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['primary_dark']}, 
        stop:1 {COLORS['primary']});
    border-radius: 3px;
}}

/* ==================== 滚动条 - 极简 ==================== */
QScrollArea {{
    border: none;
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 4px 2px;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['bg_active']};
    border-radius: 4px;
    min-height: 40px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['text_tertiary']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
    height: 0;
}}

/* ==================== 菜单 ==================== */
QMenuBar {{
    background-color: {COLORS['bg_dark']};
    border: none;
    padding: 4px 8px;
    font-size: 13px;
}}

QMenuBar::item {{
    background: transparent;
    padding: 6px 12px;
    border-radius: 4px;
}}

QMenuBar::item:selected {{
    background-color: {COLORS['bg_hover']};
}}

QMenu {{
    background-color: {COLORS['bg_elevated']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 6px;
}}

QMenu::item {{
    padding: 8px 32px 8px 16px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {COLORS['primary']};
    color: #0A0A0A;
}}

QMenu::separator {{
    height: 1px;
    background: {COLORS['border']};
    margin: 6px 8px;
}}

/* ==================== 状态栏 ==================== */
QStatusBar {{
    background-color: {COLORS['bg_dark']};
    border-top: 1px solid {COLORS['border_subtle']};
    padding: 6px 12px;
    font-size: 12px;
    color: {COLORS['text_tertiary']};
}}

/* ==================== 工具提示 ==================== */
QToolTip {{
    background-color: {COLORS['bg_elevated']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
}}

/* ==================== 分组框 - 无边框 ==================== */
QGroupBox {{
    background: transparent;
    border: none;
    margin: 0;
    padding: 0;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0;
}}
"""


def get_color(name: str) -> str:
    return COLORS.get(name, '#ffffff')
