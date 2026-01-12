"""
控制面板模块
严格栅格对齐 - 统一左对齐，留白分区
"""

import os
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QSlider, QSpinBox, QComboBox, QPushButton,
    QRadioButton, QButtonGroup, QFileDialog,
    QColorDialog, QScrollArea, QLineEdit, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor

from .styles import COLORS
from core.ffmpeg_commander import BackgroundMode, ProcessingParams
from utils.helpers import get_image_filter


class SectionTitle(QLabel):
    """
    一级标题 - 大号加粗亮色
    """
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            color: {COLORS['text_primary']};
            font-size: 14px;
            font-weight: 600;
            letter-spacing: 0.5px;
            padding: 0;
            margin: 0;
            background: transparent;
        """)


class SubLabel(QLabel):
    """次要标签"""
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            color: {COLORS['text_tertiary']};
            font-size: 12px;
            background: transparent;
        """)


class SliderControl(QWidget):
    """
    滑块控件 - 统一布局
    """
    value_changed = pyqtSignal(int)
    
    def __init__(self, label: str, min_val: int, max_val: int, default: int, suffix: str = "", parent=None):
        super().__init__(parent)
        self.suffix = suffix
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标签行
        label_row = QHBoxLayout()
        label_row.setSpacing(0)
        
        self.label = QLabel(label)
        self.label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px;")
        label_row.addWidget(self.label)
        
        label_row.addStretch()
        
        self.value_label = QLabel(f"{default}{suffix}")
        self.value_label.setStyleSheet(f"""
            color: {COLORS['text_primary']};
            font-size: 13px;
            font-weight: 500;
            font-family: "SF Mono", "Consolas", monospace;
        """)
        label_row.addWidget(self.value_label)
        
        layout.addLayout(label_row)
        
        # 滑块
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(min_val)
        self.slider.setMaximum(max_val)
        self.slider.setValue(default)
        self.slider.valueChanged.connect(self._on_change)
        layout.addWidget(self.slider)
    
    def _on_change(self, val):
        self.value_label.setText(f"{val}{self.suffix}")
        self.value_changed.emit(val)
    
    def value(self):
        return self.slider.value()
    
    def setValue(self, v: int):
        """设置值"""
        self.slider.blockSignals(True)
        self.slider.setValue(v)
        self.value_label.setText(f"{v}{self.suffix}")
        self.slider.blockSignals(False)


class FloatSliderControl(QWidget):
    """浮点滑块"""
    value_changed = pyqtSignal(float)
    
    def __init__(self, label: str, min_v: float, max_v: float, default: float, step: float, decimals: int, suffix: str = "", parent=None):
        super().__init__(parent)
        self.min_v, self.max_v, self.step, self.decimals, self.suffix = min_v, max_v, step, decimals, suffix
        self._scale = int((max_v - min_v) / step)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        label_row = QHBoxLayout()
        self.label = QLabel(label)
        self.label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px;")
        label_row.addWidget(self.label)
        label_row.addStretch()
        
        self.value_label = QLabel(f"{default:.{decimals}f}{suffix}")
        self.value_label.setStyleSheet(f"""
            color: {COLORS['text_primary']};
            font-size: 13px;
            font-weight: 500;
            font-family: "SF Mono", "Consolas", monospace;
        """)
        label_row.addWidget(self.value_label)
        layout.addLayout(label_row)
        
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(self._scale)
        self.slider.setValue(int((default - min_v) / step))
        self.slider.valueChanged.connect(self._on_change)
        layout.addWidget(self.slider)
    
    def _on_change(self, v):
        val = self.min_v + v * self.step
        self.value_label.setText(f"{val:.{self.decimals}f}{self.suffix}")
        self.value_changed.emit(val)
    
    def value(self):
        return self.min_v + self.slider.value() * self.step
    
    def setValue(self, v: float):
        """设置值"""
        self.slider.blockSignals(True)
        slider_val = int((v - self.min_v) / self.step)
        self.slider.setValue(slider_val)
        self.value_label.setText(f"{v:.{self.decimals}f}{self.suffix}")
        self.slider.blockSignals(False)


class ColorButton(QPushButton):
    """颜色按钮"""
    color_changed = pyqtSignal(str)
    
    def __init__(self, color: str = "#000000", parent=None):
        super().__init__(parent)
        self._color = color
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self._pick)
        self._update()
    
    def _update(self):
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {self._color};
                border: 2px solid {COLORS['border']};
                border-radius: 6px;
            }}
            QPushButton:hover {{
                border-color: {COLORS['primary']};
            }}
        """)
    
    def _pick(self):
        c = QColorDialog.getColor(QColor(self._color), self)
        if c.isValid():
            self._color = c.name()
            self._update()
            self.color_changed.emit(self._color)
    
    def color(self):
        return self._color
    
    def setColor(self, color: str):
        """设置颜色"""
        self._color = color
        self._update()


class BackgroundSection(QWidget):
    """背景设置区"""
    settings_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._bg_image: Optional[str] = None
        self._setup()
    
    def _setup(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        
        # 标题
        layout.addWidget(SectionTitle("背景"))
        
        # 选项组
        self.mode_group = QButtonGroup(self)
        
        # --- 模糊 ---
        self.blur_radio = QRadioButton("模糊原视频")
        self.blur_radio.setChecked(True)
        self.mode_group.addButton(self.blur_radio, 0)
        layout.addWidget(self.blur_radio)
        
        # 模糊滑块（缩进）
        blur_container = QWidget()
        blur_container.setContentsMargins(28, 0, 0, 0)
        blur_layout = QVBoxLayout(blur_container)
        blur_layout.setContentsMargins(0, 0, 0, 0)
        self.blur_slider = SliderControl("强度", 1, 100, 20)
        self.blur_slider.value_changed.connect(lambda: self.settings_changed.emit())
        blur_layout.addWidget(self.blur_slider)
        layout.addWidget(blur_container)
        
        layout.addSpacing(8)
        
        # --- 抽帧 ---
        self.frame_radio = QRadioButton("视频帧")
        self.mode_group.addButton(self.frame_radio, 1)
        layout.addWidget(self.frame_radio)
        
        frame_container = QWidget()
        frame_layout = QHBoxLayout(frame_container)
        frame_layout.setContentsMargins(28, 4, 0, 0)
        frame_layout.setSpacing(8)
        
        frame_label = SubLabel("时间")
        frame_layout.addWidget(frame_label)
        
        self.frame_time = QLineEdit("0:00")
        self.frame_time.setFixedWidth(72)
        self.frame_time.setFixedHeight(32)
        self.frame_time.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.frame_time.setPlaceholderText("0:00")
        self.frame_time.textChanged.connect(lambda: self.settings_changed.emit())
        frame_layout.addWidget(self.frame_time)
        frame_layout.addStretch()
        layout.addWidget(frame_container)
        
        layout.addSpacing(8)
        
        # --- 纯色 ---
        self.solid_radio = QRadioButton("纯色")
        self.mode_group.addButton(self.solid_radio, 2)
        layout.addWidget(self.solid_radio)
        
        color_container = QWidget()
        color_layout = QHBoxLayout(color_container)
        color_layout.setContentsMargins(28, 4, 0, 0)
        color_layout.setSpacing(8)
        
        self.color_btn = ColorButton("#000000")
        self.color_btn.color_changed.connect(lambda: self.settings_changed.emit())
        color_layout.addWidget(self.color_btn)
        
        color_hint = SubLabel("点击选择")
        color_layout.addWidget(color_hint)
        color_layout.addStretch()
        layout.addWidget(color_container)
        
        layout.addSpacing(8)
        
        # --- 图片 ---
        self.image_radio = QRadioButton("自定义图片")
        self.mode_group.addButton(self.image_radio, 3)
        layout.addWidget(self.image_radio)
        
        img_container = QWidget()
        img_layout = QHBoxLayout(img_container)
        img_layout.setContentsMargins(28, 4, 0, 0)
        img_layout.setSpacing(8)
        
        self.img_btn = QPushButton("选择")
        self.img_btn.setFixedWidth(64)
        self.img_btn.setFixedHeight(32)
        self.img_btn.clicked.connect(self._select_img)
        img_layout.addWidget(self.img_btn)
        
        self.img_label = SubLabel("未选择")
        img_layout.addWidget(self.img_label, 1)
        layout.addWidget(img_container)
        
        self.mode_group.buttonClicked.connect(lambda: self.settings_changed.emit())
    
    def _select_img(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择图片", "", get_image_filter())
        if path:
            self._bg_image = path
            name = os.path.basename(path)
            self.img_label.setText(name[:18] + "..." if len(name) > 18 else name)
            self.image_radio.setChecked(True)
            self.settings_changed.emit()
    
    def get_mode(self):
        return {0: BackgroundMode.BLUR, 1: BackgroundMode.FRAME, 2: BackgroundMode.SOLID, 3: BackgroundMode.IMAGE}.get(self.mode_group.checkedId(), BackgroundMode.BLUR)
    
    def get_blur(self):
        return float(self.blur_slider.value())
    
    def get_color(self):
        return self.color_btn.color()
    
    def get_image(self):
        return self._bg_image
    
    def get_frame_time(self):
        from utils.helpers import parse_time
        return parse_time(self.frame_time.text())
    
    # ===== 设置方法 =====
    def set_mode(self, mode: str):
        """设置背景模式"""
        mode_map = {"blur": 0, "frame": 1, "solid": 2, "image": 3}
        btn_id = mode_map.get(mode, 0)
        btn = self.mode_group.button(btn_id)
        if btn:
            btn.setChecked(True)
    
    def set_blur(self, value: int):
        """设置模糊值"""
        self.blur_slider.setValue(value)
    
    def set_frame_time(self, time_str: str):
        """设置抽帧时间"""
        self.frame_time.setText(time_str)
    
    def set_color(self, color: str):
        """设置颜色"""
        self.color_btn.setColor(color)
    
    def set_image(self, path: str):
        """设置图片路径"""
        if path and os.path.exists(path):
            self._bg_image = path
            name = os.path.basename(path)
            self.img_label.setText(name[:18] + "..." if len(name) > 18 else name)


class BrightnessSection(QWidget):
    """明度区"""
    settings_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup()
    
    def _setup(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        layout.addWidget(SectionTitle("明度"))
        
        self.slider = SliderControl("亮度", 0, 100, 100, "%")
        self.slider.value_changed.connect(lambda: self.settings_changed.emit())
        layout.addWidget(self.slider)
        
        hint = SubLabel("100% 原始，0% 纯黑")
        layout.addWidget(hint)
    
    def get_brightness(self):
        return self.slider.value()
    
    def set_brightness(self, value: int):
        """设置明度"""
        self.slider.setValue(value)


class ForegroundSection(QWidget):
    """前景区"""
    settings_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup()
    
    def _setup(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        layout.addWidget(SectionTitle("前景"))
        
        # 缩放
        self.scale_slider = FloatSliderControl("缩放", 0.1, 2.0, 1.0, 0.05, 2, "×")
        self.scale_slider.value_changed.connect(lambda: self.settings_changed.emit())
        layout.addWidget(self.scale_slider)
        
        layout.addSpacing(8)
        
        # 位置
        pos_label = QLabel("位置偏移")
        pos_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px;")
        layout.addWidget(pos_label)
        
        pos_row = QHBoxLayout()
        pos_row.setSpacing(16)
        
        # X
        x_box = QHBoxLayout()
        x_box.setSpacing(8)
        x_l = SubLabel("X")
        x_box.addWidget(x_l)
        self.x_spin = QSpinBox()
        self.x_spin.setRange(-960, 960)
        self.x_spin.setValue(0)
        self.x_spin.setFixedWidth(72)
        self.x_spin.setFixedHeight(32)
        self.x_spin.valueChanged.connect(lambda: self.settings_changed.emit())
        x_box.addWidget(self.x_spin)
        pos_row.addLayout(x_box)
        
        # Y
        y_box = QHBoxLayout()
        y_box.setSpacing(8)
        y_l = SubLabel("Y")
        y_box.addWidget(y_l)
        self.y_spin = QSpinBox()
        self.y_spin.setRange(-540, 540)
        self.y_spin.setValue(0)
        self.y_spin.setFixedWidth(72)
        self.y_spin.setFixedHeight(32)
        self.y_spin.valueChanged.connect(lambda: self.settings_changed.emit())
        y_box.addWidget(self.y_spin)
        pos_row.addLayout(y_box)
        
        pos_row.addStretch()
        layout.addLayout(pos_row)
        
        # 居中按钮 - 单独一行
        self.center_btn = QPushButton("居中")
        self.center_btn.setFixedWidth(72)
        self.center_btn.setFixedHeight(32)
        self.center_btn.clicked.connect(self._center)
        layout.addWidget(self.center_btn)
    
    def _center(self):
        self.x_spin.setValue(0)
        self.y_spin.setValue(0)
        self.settings_changed.emit()
    
    def get_scale(self):
        return self.scale_slider.value()
    
    def get_x(self):
        return self.x_spin.value()
    
    def get_y(self):
        return self.y_spin.value()
    
    def set_scale(self, value: float):
        """设置缩放"""
        self.scale_slider.setValue(value)
    
    def set_x(self, value: int):
        """设置X偏移"""
        self.x_spin.blockSignals(True)
        self.x_spin.setValue(value)
        self.x_spin.blockSignals(False)
    
    def set_y(self, value: int):
        """设置Y偏移"""
        self.y_spin.blockSignals(True)
        self.y_spin.setValue(value)
        self.y_spin.blockSignals(False)


class OutputSection(QWidget):
    """输出区"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup()
    
    def _setup(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        
        layout.addWidget(SectionTitle("输出"))
        
        # 输出分辨率
        res_label = QLabel("输出分辨率")
        res_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px;")
        layout.addWidget(res_label)

        self.res_combo = QComboBox()
        self.res_options = [
            ("1920 x 1080", (1920, 1080)),
            ("2560 x 1440", (2560, 1440)),
            ("3840 x 2160", (3840, 2160)),
            ("1280 x 720",  (1280, 720)),
        ]
        for label, _ in self.res_options:
            self.res_combo.addItem(label)
        self.res_combo.setCurrentIndex(0)
        layout.addWidget(self.res_combo)

        res_hint = SubLabel("常用横屏分辨率，可匹配输出画布")
        layout.addWidget(res_hint)

        layout.addSpacing(12)

        # 速度
        speed_label = QLabel("编码速度")
        speed_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px;")
        layout.addWidget(speed_label)
        
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["极快", "很快", "较快", "快速", "推荐", "均衡"])
        self.speed_combo.setCurrentIndex(4)
        layout.addWidget(self.speed_combo)
        
        speed_hint = SubLabel("速度越快，质量略有下降")
        layout.addWidget(speed_hint)
        
        layout.addSpacing(8)
        
        # 质量
        self.quality_slider = SliderControl("画质 CRF", 0, 28, 23)
        layout.addWidget(self.quality_slider)
        
        quality_hint = SubLabel("数值越低质量越高，文件越大（推荐18-23）")
        layout.addWidget(quality_hint)
        
        layout.addSpacing(8)
        
        # 硬件加速
        self.hw_check = QCheckBox("NVIDIA 硬件加速")
        layout.addWidget(self.hw_check)
        
        hw_hint = SubLabel("需要 NVIDIA 显卡")
        hw_hint.setContentsMargins(28, 0, 0, 0)
        layout.addWidget(hw_hint)
    
    def get_quality(self):
        return self.quality_slider.value()
    
    def get_speed(self):
        return ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium"][self.speed_combo.currentIndex()]
    
    def use_hw(self):
        return self.hw_check.isChecked()

    def get_resolution(self):
        idx = self.res_combo.currentIndex()
        return self.res_options[idx][1]
    
    def set_quality(self, value: int):
        """设置质量"""
        self.quality_slider.setValue(value)
    
    def set_speed(self, preset: str):
        """设置编码速度"""
        speed_map = {"ultrafast": 0, "superfast": 1, "veryfast": 2, "faster": 3, "fast": 4, "medium": 5}
        idx = speed_map.get(preset, 4)
        self.speed_combo.setCurrentIndex(idx)
    
    def set_hw(self, enabled: bool):
        """设置硬件加速"""
        self.hw_check.setChecked(enabled)

    def set_resolution(self, width: int, height: int):
        """设置分辨率"""
        for idx, (_, res) in enumerate(self.res_options):
            if res == (width, height):
                self.res_combo.setCurrentIndex(idx)
                return
        # 不在预设中，默认1080p
        self.res_combo.setCurrentIndex(0)


class ControlPanel(QScrollArea):
    """控制面板"""
    settings_changed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(280)
        self.setMaximumWidth(320)
        self.setStyleSheet(f"""
            QScrollArea {{
                background-color: {COLORS['bg_elevated']};
                border: none;
                border-left: 1px solid {COLORS['border_subtle']};
            }}
        """)
        
        self._setup()
    
    def _setup(self):
        container = QWidget()
        container.setStyleSheet(f"background: {COLORS['bg_elevated']};")
        
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setSpacing(0)  # 由各区块自己控制间距
        
        # 背景区
        self.bg_section = BackgroundSection()
        self.bg_section.settings_changed.connect(self.settings_changed.emit)
        layout.addWidget(self.bg_section)
        
        # 大间距分区
        layout.addSpacing(32)
        
        # 明度区
        self.brightness_section = BrightnessSection()
        self.brightness_section.settings_changed.connect(self.settings_changed.emit)
        layout.addWidget(self.brightness_section)
        
        layout.addSpacing(32)
        
        # 前景区
        self.fg_section = ForegroundSection()
        self.fg_section.settings_changed.connect(self.settings_changed.emit)
        layout.addWidget(self.fg_section)
        
        layout.addSpacing(32)
        
        # 输出区
        self.output_section = OutputSection()
        layout.addWidget(self.output_section)
        
        layout.addStretch()
        
        self.setWidget(container)
    
    def get_params(self) -> ProcessingParams:
        return ProcessingParams(
            background_mode=self.bg_section.get_mode(),
            blur_sigma=self.bg_section.get_blur(),
            solid_color=self.bg_section.get_color(),
            background_image_path=self.bg_section.get_image(),
            frame_timestamp=self.bg_section.get_frame_time(),
            brightness=self.brightness_section.get_brightness(),
            scale_factor=self.fg_section.get_scale(),
            x_offset=self.fg_section.get_x(),
            y_offset=self.fg_section.get_y(),
            auto_center=True,
            use_hardware_accel=self.output_section.use_hw(),
            output_quality=self.output_section.get_quality(),
            encoding_speed=self.output_section.get_speed(),
            output_width=self.output_section.get_resolution()[0],
            output_height=self.output_section.get_resolution()[1]
        )
    
    def save_settings(self):
        """保存设置到配置文件"""
        from utils.config import get_config, save_config
        
        cfg = get_config()
        
        # 背景模式
        mode = self.bg_section.get_mode()
        cfg.background_mode = mode.value
        
        # 模糊设置
        cfg.blur_sigma = int(self.bg_section.get_blur())
        
        # 抽帧时间
        cfg.frame_time = self.bg_section.frame_time.text()
        
        # 纯色
        cfg.solid_color = self.bg_section.get_color()
        
        # 自定义图片
        cfg.custom_image_path = self.bg_section.get_image() or ""
        
        # 明度
        cfg.brightness = self.brightness_section.get_brightness()
        
        # 前景
        cfg.foreground_scale = self.fg_section.get_scale()
        cfg.foreground_x = self.fg_section.get_x()
        cfg.foreground_y = self.fg_section.get_y()
        
        # 输出
        cfg.encoding_preset = self.output_section.get_speed()
        res_w, res_h = self.output_section.get_resolution()
        cfg.output_width = res_w
        cfg.output_height = res_h
        
        save_config()
    
    def load_settings(self):
        """从配置文件加载设置"""
        from utils.config import get_config
        
        cfg = get_config()
        
        # 背景模式
        self.bg_section.set_mode(cfg.background_mode)
        
        # 模糊设置
        self.bg_section.set_blur(cfg.blur_sigma)
        
        # 抽帧时间
        self.bg_section.set_frame_time(cfg.frame_time)
        
        # 纯色
        self.bg_section.set_color(cfg.solid_color)
        
        # 自定义图片
        if cfg.custom_image_path:
            self.bg_section.set_image(cfg.custom_image_path)
        
        # 明度
        self.brightness_section.set_brightness(cfg.brightness)
        
        # 前景
        self.fg_section.set_scale(cfg.foreground_scale)
        self.fg_section.set_x(cfg.foreground_x)
        self.fg_section.set_y(cfg.foreground_y)
        
        # 输出
        self.output_section.set_speed(cfg.encoding_preset)
        self.output_section.set_resolution(cfg.output_width, cfg.output_height)
