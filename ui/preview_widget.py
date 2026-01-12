"""
预览组件模块
极简设计 - 无边框、沉浸式
"""

import os
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QSizePolicy, QSlider, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent, QColor

from .styles import COLORS
from utils.helpers import format_time, SUPPORTED_VIDEO_FORMATS


class DropZone(QWidget):
    """
    拖放区域 - 极简设计
    空闲：干净深色，无边框
    拖拽：高亮背景
    点击：打开文件选择
    """
    
    file_dropped = pyqtSignal(str)
    clicked = pyqtSignal()  # 点击信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)  # 手型光标
        self._is_dragging = False
        self._update_style()
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)
        
        # 图标容器
        icon_container = QWidget()
        icon_container.setFixedSize(80, 80)
        icon_container.setStyleSheet(f"""
            background-color: {COLORS['bg_input']};
            border-radius: 40px;
        """)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 箭头图标
        icon = QLabel("↑")
        icon.setStyleSheet(f"""
            font-size: 32px;
            color: {COLORS['text_tertiary']};
            background: transparent;
        """)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_layout.addWidget(icon)
        
        layout.addWidget(icon_container, 0, Qt.AlignmentFlag.AlignCenter)
        
        # 主提示
        self.hint_label = QLabel("拖放视频文件")
        self.hint_label.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 500;
            color: {COLORS['text_secondary']};
            background: transparent;
        """)
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.hint_label)
        
        # 次要提示
        sub_hint = QLabel("或点击此处选择文件")
        sub_hint.setStyleSheet(f"""
            font-size: 13px;
            color: {COLORS['text_tertiary']};
            background: transparent;
        """)
        sub_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub_hint)
        
        # 格式提示
        format_hint = QLabel("MP4 · AVI · MKV · MOV")
        format_hint.setStyleSheet(f"""
            font-size: 11px;
            color: {COLORS['text_hint']};
            background: transparent;
            margin-top: 16px;
        """)
        format_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(format_hint)
    
    def _update_style(self):
        if self._is_dragging:
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {COLORS['primary_glow']};
                    border: 2px solid {COLORS['primary']};
                    border-radius: 16px;
                }}
            """)
        else:
            # 完全无边框
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {COLORS['bg_base']};
                    border: none;
                    border-radius: 16px;
                }}
            """)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                file_path = urls[0].toLocalFile()
                ext = os.path.splitext(file_path)[1].lower()
                if ext in SUPPORTED_VIDEO_FORMATS:
                    event.acceptProposedAction()
                    self._is_dragging = True
                    self._update_style()
                    self.hint_label.setText("释放以加载视频")
                    return
        event.ignore()
    
    def dragLeaveEvent(self, event):
        self._is_dragging = False
        self._update_style()
        self.hint_label.setText("拖放视频文件")
    
    def dropEvent(self, event: QDropEvent):
        self._is_dragging = False
        self._update_style()
        self.hint_label.setText("拖放视频文件")
        
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                file_path = urls[0].toLocalFile()
                ext = os.path.splitext(file_path)[1].lower()
                if ext in SUPPORTED_VIDEO_FORMATS:
                    self.file_dropped.emit(file_path)
                    event.acceptProposedAction()
                    return
        event.ignore()
    
    def mousePressEvent(self, event):
        """鼠标点击打开文件选择"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class PreviewLabel(QLabel):
    """预览图片 - 带投影效果"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap: Optional[QPixmap] = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(f"background: transparent; border: none;")
        
        # 添加投影效果
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setXOffset(0)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 120))
        self.setGraphicsEffect(shadow)
    
    def setPreviewPixmap(self, pixmap: QPixmap):
        self._pixmap = pixmap
        self._update_display()
    
    def clearPreview(self):
        self._pixmap = None
        self.clear()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_display()
    
    def _update_display(self):
        if self._pixmap:
            scaled = self._pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            super().setPixmap(scaled)


class PreviewWidget(QWidget):
    """预览组件"""
    
    file_selected = pyqtSignal(str)
    time_changed = pyqtSignal(float)
    open_file_requested = pyqtSignal()  # 请求打开文件选择对话框
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._video_path: Optional[str] = None
        self._duration: float = 0.0
        self._current_time: float = 0.0
        
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 0)
        layout.setSpacing(0)
        
        # 预览容器 - 纯黑背景
        self.preview_container = QWidget()
        self.preview_container.setStyleSheet(f"""
            background-color: {COLORS['bg_base']};
            border-radius: 12px;
        """)
        container_layout = QVBoxLayout(self.preview_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        
        # 拖放区
        self.drop_zone = DropZone()
        self.drop_zone.file_dropped.connect(self._on_file_dropped)
        self.drop_zone.clicked.connect(self._on_click_open)
        container_layout.addWidget(self.drop_zone)
        
        # 预览标签
        self.preview_label = PreviewLabel()
        self.preview_label.hide()
        container_layout.addWidget(self.preview_label)
        
        layout.addWidget(self.preview_container, 1)
        
        # 时间轴
        self.timeline_widget = QWidget()
        self.timeline_widget.setStyleSheet(f"background: {COLORS['bg_main']};")
        self.timeline_widget.hide()
        timeline_layout = QVBoxLayout(self.timeline_widget)
        timeline_layout.setContentsMargins(0, 16, 0, 16)
        timeline_layout.setSpacing(12)
        
        # 滑块
        self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
        self.timeline_slider.setMinimum(0)
        self.timeline_slider.setMaximum(1000)
        self.timeline_slider.setValue(0)
        self.timeline_slider.valueChanged.connect(self._on_slider_changed)
        timeline_layout.addWidget(self.timeline_slider)
        
        # 时间显示行
        time_layout = QHBoxLayout()
        time_layout.setSpacing(8)
        
        self.current_time_label = QLabel("0:00")
        self.current_time_label.setStyleSheet(f"""
            color: {COLORS['text_primary']};
            font-family: "SF Mono", "Consolas", monospace;
            font-size: 13px;
            font-weight: 500;
        """)
        time_layout.addWidget(self.current_time_label)
        
        slash = QLabel("/")
        slash.setStyleSheet(f"color: {COLORS['text_hint']};")
        time_layout.addWidget(slash)
        
        self.total_time_label = QLabel("0:00")
        self.total_time_label.setStyleSheet(f"""
            color: {COLORS['text_tertiary']};
            font-family: "SF Mono", "Consolas", monospace;
            font-size: 13px;
        """)
        time_layout.addWidget(self.total_time_label)
        time_layout.addStretch()
        
        timeline_layout.addLayout(time_layout)
        
        layout.addWidget(self.timeline_widget)
        
        # ===== 视频信息面板 =====
        self.info_panel = QWidget()
        self.info_panel.setStyleSheet(f"""
            QWidget {{
                background-color: #1A1A1A;
                border: 1px solid #2A2A2A;
                border-radius: 8px;
            }}
        """)
        self.info_panel.hide()
        
        info_panel_layout = QVBoxLayout(self.info_panel)
        info_panel_layout.setContentsMargins(16, 12, 16, 12)
        info_panel_layout.setSpacing(8)
        
        # 标题
        info_title = QLabel("视频信息")
        info_title.setStyleSheet(f"""
            color: {COLORS['text_primary']};
            font-size: 13px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)
        info_panel_layout.addWidget(info_title)
        
        # 信息网格
        info_grid = QWidget()
        info_grid.setStyleSheet("background: transparent; border: none;")
        grid_layout = QVBoxLayout(info_grid)
        grid_layout.setContentsMargins(0, 4, 0, 0)
        grid_layout.setSpacing(6)
        
        # 各项信息
        self.info_filename = self._create_info_row("文件名", "-")
        self.info_resolution = self._create_info_row("分辨率", "-")
        self.info_duration = self._create_info_row("时长", "-")
        self.info_fps = self._create_info_row("帧率", "-")
        self.info_codec = self._create_info_row("编码", "-")
        
        grid_layout.addWidget(self.info_filename)
        grid_layout.addWidget(self.info_resolution)
        grid_layout.addWidget(self.info_duration)
        grid_layout.addWidget(self.info_fps)
        grid_layout.addWidget(self.info_codec)
        
        info_panel_layout.addWidget(info_grid)
        
        layout.addWidget(self.info_panel)
    
    def _create_info_row(self, label: str, value: str) -> QWidget:
        """创建信息行"""
        row = QWidget()
        row.setStyleSheet("background: transparent; border: none;")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(12)
        
        label_widget = QLabel(label + ":")
        label_widget.setFixedWidth(50)
        label_widget.setStyleSheet(f"""
            color: {COLORS['text_tertiary']};
            font-size: 12px;
            background: transparent;
            border: none;
        """)
        row_layout.addWidget(label_widget)
        
        value_widget = QLabel(value)
        value_widget.setObjectName("value")
        value_widget.setStyleSheet(f"""
            color: {COLORS['text_secondary']};
            font-size: 12px;
            font-family: "SF Mono", "Consolas", monospace;
            background: transparent;
            border: none;
        """)
        row_layout.addWidget(value_widget, 1)
        
        return row
    
    def set_video(self, video_path: str, duration: float, video_info: dict = None):
        self._video_path = video_path
        self._duration = duration
        self._current_time = 0.0
        
        self.drop_zone.hide()
        self.preview_label.show()
        self.timeline_widget.show()
        self.info_panel.show()
        
        self.total_time_label.setText(self._format_time_short(duration))
        self.current_time_label.setText("0:00")
        self.timeline_slider.setValue(0)
        
        if video_info:
            import os
            filename = os.path.basename(video_path)
            w = video_info.get('width', 0)
            h = video_info.get('height', 0)
            fps = video_info.get('fps', 0)
            codec = video_info.get('codec', 'unknown')
            
            # 更新信息面板
            self._update_info_value(self.info_filename, filename)
            self._update_info_value(self.info_resolution, f"{w} × {h}")
            self._update_info_value(self.info_duration, self._format_duration(duration))
            self._update_info_value(self.info_fps, f"{fps:.2f} fps")
            self._update_info_value(self.info_codec, codec)
    
    def _update_info_value(self, row: QWidget, value: str):
        """更新信息行的值"""
        value_label = row.findChild(QLabel, "value")
        if value_label:
            value_label.setText(value)
    
    def _format_duration(self, seconds: float) -> str:
        """格式化时长 HH:MM:SS"""
        h, rem = divmod(int(seconds), 3600)
        m, s = divmod(rem, 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"00:{m:02d}:{s:02d}"
    
    def _format_time_short(self, seconds: float) -> str:
        """简短时间格式"""
        m, s = divmod(int(seconds), 60)
        if m >= 60:
            h, m = divmod(m, 60)
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"
    
    def set_preview_image(self, image_path: str):
        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                self.preview_label.setPreviewPixmap(pixmap)
    
    def reset(self):
        self._video_path = None
        self._duration = 0.0
        self._current_time = 0.0
        
        self.drop_zone.show()
        self.preview_label.hide()
        self.preview_label.clearPreview()
        self.timeline_widget.hide()
        self.info_panel.hide()
    
    def get_current_time(self) -> float:
        return self._current_time
    
    def _on_file_dropped(self, file_path: str):
        self.file_selected.emit(file_path)
    
    def _on_click_open(self):
        """点击拖放区域，请求打开文件"""
        self.open_file_requested.emit()
    
    def _on_slider_changed(self, value: int):
        if self._duration > 0:
            self._current_time = (value / 1000.0) * self._duration
            self.current_time_label.setText(self._format_time_short(self._current_time))
            self.time_changed.emit(self._current_time)
