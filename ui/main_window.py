"""
主窗口模块
极简设计 - 沉浸预览、精致交互
"""

import os
import time
from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QMessageBox, QFrame, QStatusBar
)
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QAction, QKeySequence

from .styles import GLOBAL_STYLESHEET, COLORS
from .preview_widget import PreviewWidget
from .control_panel import ControlPanel
from .batch_window import BatchWindow
from .animated_progress import AnimatedProgressBar
from core.ffmpeg_commander import FFmpegCommander, BackgroundMode
from core.video_processor import VideoProcessor, ProcessingProgress
from core.preview_generator import PreviewGenerator
from utils.config import get_config, save_config
from utils.helpers import get_video_filter, generate_output_path, validate_video_file


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        self._video_path: Optional[str] = None
        self._video_info: Optional[dict] = None
        self._is_processing = False
        self._start_time: float = 0.0
        
        self.commander = FFmpegCommander()
        self.processor = VideoProcessor(self)
        self.preview_gen = PreviewGenerator(parent=self)
        
        self.processor.progress_updated.connect(self._on_progress)
        self.processor.processing_finished.connect(self._on_complete)
        self.preview_gen.preview_ready.connect(self._on_preview)
        
        self._debounce = QTimer()
        self._debounce.setSingleShot(True)
        self._debounce.timeout.connect(self._gen_preview)
        
        self._setup_ui()
        self._setup_menu()
        self._check_ffmpeg()
        
        # 加载上次的参数设置
        self.controls.load_settings()
    
    def _setup_ui(self):
        self.setWindowTitle("视频处理")
        self.setMinimumSize(1100, 700)
        
        cfg = get_config()
        self.resize(cfg.window_width, cfg.window_height)
        self.setStyleSheet(GLOBAL_STYLESHEET)
        
        central = QWidget()
        central.setStyleSheet(f"background: {COLORS['bg_dark']};")
        self.setCentralWidget(central)
        
        main = QVBoxLayout(central)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        
        # 顶栏
        main.addWidget(self._make_topbar())
        
        # 内容
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        # 预览
        self.preview = PreviewWidget()
        self.preview.file_selected.connect(self._on_file)
        self.preview.time_changed.connect(lambda _: self._debounce.start(300))
        self.preview.open_file_requested.connect(self._open_file)  # 点击打开文件
        content_layout.addWidget(self.preview, 1)
        
        # 控制
        self.controls = ControlPanel()
        self.controls.settings_changed.connect(lambda: self._debounce.start(500))
        content_layout.addWidget(self.controls)
        
        main.addWidget(content, 1)
        
        # 底栏
        main.addWidget(self._make_bottombar())
        
        # 状态栏
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self._status("就绪")
    
    def _make_topbar(self):
        bar = QWidget()
        bar.setFixedHeight(56)
        bar.setStyleSheet(f"background: {COLORS['bg_main']}; border-bottom: 1px solid {COLORS['border_subtle']};")
        
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(16)
        
        # 打开按钮 - 图标 + 文字
        self.open_btn = QPushButton("  📂  打开视频")
        self.open_btn.setProperty("class", "primary")
        self.open_btn.setFixedHeight(36)
        self.open_btn.setMinimumWidth(120)
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn.clicked.connect(self._open_file)
        layout.addWidget(self.open_btn)
        
        # 文件名显示区
        self.filename = QLabel("  未选择文件")
        self.filename.setStyleSheet(f"""
            color: #808080;
            font-size: 13px;
            padding: 0 12px;
        """)
        
        layout.addWidget(self.filename)
        layout.addStretch()
        
        # 批量处理按钮
        self.batch_btn = QPushButton("  📋  批量处理")
        self.batch_btn.setFixedHeight(36)
        self.batch_btn.setMinimumWidth(110)
        self.batch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.batch_btn.clicked.connect(self._open_batch)
        layout.addWidget(self.batch_btn)
        
        # 刷新预览按钮 - 图标 + 文字
        self.refresh_btn = QPushButton("  🔄  刷新")
        self.refresh_btn.setFixedHeight(36)
        self.refresh_btn.setMinimumWidth(90)
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.clicked.connect(self._gen_preview)
        self.refresh_btn.setEnabled(False)
        layout.addWidget(self.refresh_btn)
        
        return bar
    
    def _make_bottombar(self):
        bar = QWidget()
        bar.setFixedHeight(56)
        bar.setStyleSheet(f"background: {COLORS['bg_main']}; border-top: 1px solid {COLORS['border_subtle']};")
        
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(16)
        
        # 进度条 (带流动动画)
        self.progress = AnimatedProgressBar()
        self.progress.setMinimum(0)
        self.progress.setMaximum(100)
        self.progress.setFixedHeight(6)
        self.progress.hide()
        layout.addWidget(self.progress, 1)
        
        # 进度文字
        self.progress_text = QLabel("")
        self.progress_text.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        self.progress_text.hide()
        layout.addWidget(self.progress_text)
        
        layout.addStretch()
        
        # 取消
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setFixedHeight(34)
        self.cancel_btn.setFixedWidth(72)
        self.cancel_btn.clicked.connect(self._cancel)
        self.cancel_btn.hide()
        layout.addWidget(self.cancel_btn)
        
        # 导出按钮 - 图标 + 文字
        self.export_btn = QPushButton("  ▶  导出视频")
        self.export_btn.setProperty("class", "success")
        self.export_btn.setFixedHeight(38)
        self.export_btn.setMinimumWidth(120)
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.clicked.connect(self._export)
        self.export_btn.setEnabled(False)
        layout.addWidget(self.export_btn)
        
        return bar
    
    def _setup_menu(self):
        mb = self.menuBar()
        
        fm = mb.addMenu("文件(&F)")
        
        open_act = QAction("打开(&O)", self)
        open_act.setShortcut(QKeySequence.StandardKey.Open)
        open_act.triggered.connect(self._open_file)
        fm.addAction(open_act)
        
        batch_act = QAction("批量处理(&B)", self)
        batch_act.setShortcut("Ctrl+B")
        batch_act.triggered.connect(self._open_batch)
        fm.addAction(batch_act)
        
        fm.addSeparator()
        
        quit_act = QAction("退出(&Q)", self)
        quit_act.setShortcut(QKeySequence.StandardKey.Quit)
        quit_act.triggered.connect(self.close)
        fm.addAction(quit_act)
        
        hm = mb.addMenu("帮助(&H)")
        
        about_act = QAction("关于(&A)", self)
        about_act.triggered.connect(self._about)
        hm.addAction(about_act)
    
    def _check_ffmpeg(self):
        if not self.commander.check_ffmpeg_available():
            QMessageBox.warning(self, "FFmpeg", "未检测到 FFmpeg\n请安装后添加到系统 PATH")
            self._status("⚠ FFmpeg 未找到")
        else:
            hw = " · GPU" if self.commander.check_hardware_accel() else ""
            self._status(f"就绪{hw}")
    
    def _open_file(self):
        cfg = get_config()
        path, _ = QFileDialog.getOpenFileName(self, "选择视频", cfg.last_input_dir, get_video_filter())
        if path:
            self._on_file(path)
    
    @pyqtSlot(str)
    def _on_file(self, path: str):
        ok, err = validate_video_file(path)
        if not ok:
            QMessageBox.warning(self, "错误", err)
            return
        
        self._video_path = path
        
        cfg = get_config()
        cfg.last_input_dir = os.path.dirname(path)
        save_config()
        
        self._video_info = self.commander.get_video_info(path)
        
        name = os.path.basename(path)
        # 截断过长的文件名
        display_name = name if len(name) <= 30 else name[:27] + "..."
        self.filename.setText(f"  📄  {display_name}")
        self.filename.setStyleSheet(f"""
            color: #E0E0E0;
            font-size: 13px;
            font-weight: 500;
            padding: 0 12px;
        """)
        
        self.preview.set_video(path, self._video_info.get('duration', 0), self._video_info)
        
        self.refresh_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        
        self._gen_preview()
        self._status(f"已加载: {name}")
    
    def _gen_preview(self):
        if not self._video_path:
            return
        
        params = self.controls.get_params()
        t = self.preview.get_current_time()
        
        if params.background_mode == BackgroundMode.FRAME:
            fp = self.preview_gen.extract_frame_for_background(self._video_path, params.frame_timestamp)
            if fp:
                params.background_image_path = fp
        
        self.preview_gen.request_preview(self._video_path, params, t, True)
        self._status("生成预览...")
    
    @pyqtSlot(object)
    def _on_preview(self, r):
        if r.success and r.image_path:
            self.preview.set_preview_image(r.image_path)
            self._status("预览已更新")
        else:
            self._status(f"预览失败")
    
    def _export(self):
        if not self._video_path:
            return
        
        out, _ = QFileDialog.getSaveFileName(self, "保存", generate_output_path(self._video_path), "MP4 (*.mp4)")
        if not out:
            return
        
        params = self.controls.get_params()
        
        if params.background_mode == BackgroundMode.FRAME:
            fp = self.preview_gen.extract_frame_for_background(self._video_path, params.frame_timestamp)
            if fp:
                params.background_image_path = fp
        
        self._is_processing = True
        self._start_time = time.time()
        self._ui_processing(True)
        
        if not self.processor.process_video(self._video_path, out, params):
            self._is_processing = False
            self._ui_processing(False)
            QMessageBox.warning(self, "错误", "无法启动处理")
    
    def _cancel(self):
        if self._is_processing:
            self.processor.cancel()
            self._status("取消中...")
    
    @pyqtSlot(object)
    def _on_progress(self, p: ProcessingProgress):
        self.progress.setValue(int(p.percentage))
        
        parts = [f"{p.percentage:.0f}%"]
        if p.speed:
            parts.append(p.speed)
        
        self.progress_text.setText(" · ".join(parts))
    
    @pyqtSlot(bool, str)
    def _on_complete(self, ok: bool, msg: str):
        self._is_processing = False
        self._ui_processing(False)
        
        elapsed = time.time() - self._start_time
        ts = self._fmt_time(elapsed)
        
        if ok:
            self._status(f"✓ 完成 · {ts}")
            QMessageBox.information(self, "完成", f"处理完成\n耗时: {ts}")
        else:
            self._status(f"✗ {msg}")
            if "取消" not in msg:
                QMessageBox.warning(self, "错误", msg)
    
    def _fmt_time(self, s: float) -> str:
        if s < 60:
            return f"{s:.1f}秒"
        m, sec = divmod(int(s), 60)
        if m < 60:
            return f"{m}分{sec}秒"
        h, m = divmod(m, 60)
        return f"{h}时{m}分{sec}秒"
    
    def _ui_processing(self, on: bool):
        self.open_btn.setEnabled(not on)
        self.refresh_btn.setEnabled(not on)
        self.export_btn.setEnabled(not on)
        self.controls.setEnabled(not on)
        
        self.progress.setVisible(on)
        self.progress_text.setVisible(on)
        self.cancel_btn.setVisible(on)
        
        if on:
            self.progress.setValue(0)
            self._status("处理中...")
    
    def _status(self, msg: str):
        self.statusbar.showMessage(msg)
    
    def _about(self):
        QMessageBox.about(self, "关于", "视频处理工具 v1.0\n\n竖屏转横屏 1920×1080\nPython · PyQt6 · FFmpeg")
    
    def _open_batch(self):
        """打开批量处理窗口"""
        params = self.controls.get_params()
        window = BatchWindow(params, self)
        window.exec()
    
    def closeEvent(self, e):
        if self._is_processing:
            r = QMessageBox.question(self, "退出", "正在处理，确定退出？")
            if r != QMessageBox.StandardButton.Yes:
                e.ignore()
                return
            self.processor.cancel()
        
        # 保存窗口大小
        cfg = get_config()
        cfg.window_width = self.width()
        cfg.window_height = self.height()
        
        # 保存参数设置
        self.controls.save_settings()
        
        save_config()
        
        self.preview_gen.cleanup()
        e.accept()
