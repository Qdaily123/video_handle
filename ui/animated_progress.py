"""
动画进度条组件
支持平滑过渡和流动效果
"""

from PyQt6.QtWidgets import QProgressBar, QWidget, QVBoxLayout
from PyQt6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, pyqtProperty, 
    QTimer, QVariantAnimation
)
from PyQt6.QtGui import QPainter, QColor, QLinearGradient, QPen, QBrush

from .styles import COLORS


class AnimatedProgressBar(QProgressBar):
    """
    动画进度条
    - 数值变化时平滑过渡
    - 处理中时有流动光效
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._animated_value = 0.0
        self._glow_offset = 0.0
        self._is_animating = False
        
        # 数值平滑动画
        self._value_animation = QPropertyAnimation(self, b"animatedValue")
        self._value_animation.setDuration(300)
        self._value_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        # 流动光效动画
        self._glow_animation = QVariantAnimation()
        self._glow_animation.setStartValue(0.0)
        self._glow_animation.setEndValue(1.0)
        self._glow_animation.setDuration(1500)
        self._glow_animation.setLoopCount(-1)  # 无限循环
        self._glow_animation.valueChanged.connect(self._on_glow_changed)
        
        self._setup_style()
    
    def _setup_style(self):
        """设置基础样式"""
        self.setTextVisible(False)
        self.setMinimumHeight(6)
        self.setMaximumHeight(8)
    
    @pyqtProperty(float)
    def animatedValue(self):
        return self._animated_value
    
    @animatedValue.setter
    def animatedValue(self, value):
        self._animated_value = value
        self.update()
    
    def setValue(self, value: int):
        """重写setValue，添加动画效果"""
        # 启动数值动画
        self._value_animation.stop()
        self._value_animation.setStartValue(self._animated_value)
        self._value_animation.setEndValue(float(value))
        self._value_animation.start()
        
        # 更新实际值
        super().setValue(value)
        
        # 控制流动动画
        if 0 < value < 100:
            if not self._is_animating:
                self._glow_animation.start()
                self._is_animating = True
        else:
            self._glow_animation.stop()
            self._is_animating = False
            self._glow_offset = 0.0
    
    def _on_glow_changed(self, value):
        """流动光效更新"""
        self._glow_offset = value
        self.update()
    
    def reset(self):
        """重置进度条"""
        self._value_animation.stop()
        self._glow_animation.stop()
        self._animated_value = 0.0
        self._glow_offset = 0.0
        self._is_animating = False
        super().setValue(0)
        self.update()
    
    def paintEvent(self, event):
        """自定义绘制"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 尺寸
        w = self.width()
        h = self.height()
        radius = h / 2
        
        # 背景轨道
        bg_color = QColor(COLORS['bg_active'])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(0, 0, w, h, radius, radius)
        
        # 进度值
        progress = self._animated_value / 100.0 if self.maximum() > 0 else 0
        progress_width = int(w * progress)
        
        if progress_width > 0:
            # 进度条渐变
            gradient = QLinearGradient(0, 0, progress_width, 0)
            
            primary = QColor(COLORS['primary'])
            primary_dark = QColor(COLORS['primary_dark'])
            primary_light = QColor(COLORS['primary_light'])
            
            # 基础渐变
            gradient.setColorAt(0, primary_dark)
            gradient.setColorAt(1, primary)
            
            # 流动光效 - 添加高亮带
            if self._is_animating and progress_width > 20:
                glow_pos = self._glow_offset
                glow_width = 0.3
                
                # 计算光效位置
                start = max(0, glow_pos - glow_width / 2)
                end = min(1, glow_pos + glow_width / 2)
                
                gradient = QLinearGradient(0, 0, progress_width, 0)
                gradient.setColorAt(0, primary_dark)
                
                if start > 0:
                    gradient.setColorAt(start, primary)
                gradient.setColorAt(glow_pos, primary_light)
                if end < 1:
                    gradient.setColorAt(end, primary)
                    
                gradient.setColorAt(1, primary)
            
            painter.setBrush(QBrush(gradient))
            painter.drawRoundedRect(0, 0, progress_width, h, radius, radius)
            
            # 边缘发光效果
            if self._is_animating:
                glow = QColor(COLORS['primary_light'])
                glow.setAlpha(100)
                painter.setPen(QPen(glow, 1))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(0, 0, progress_width, h, radius, radius)
        
        painter.end()


class AnimatedProgressBarWithText(QWidget):
    """
    带文字的动画进度条
    显示百分比或自定义文字
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._progress = AnimatedProgressBar()
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._progress)
    
    def setValue(self, value: int):
        self._progress.setValue(value)
    
    def value(self) -> int:
        return self._progress.value()
    
    def setMinimum(self, value: int):
        self._progress.setMinimum(value)
    
    def setMaximum(self, value: int):
        self._progress.setMaximum(value)
    
    def reset(self):
        self._progress.reset()
    
    def setFixedHeight(self, h: int):
        self._progress.setMinimumHeight(h)
        self._progress.setMaximumHeight(h)

