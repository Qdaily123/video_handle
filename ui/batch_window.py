"""
批量处理窗口
管理批量视频处理任务
"""

import os
import time
from typing import Optional

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QProgressBar,
    QFileDialog, QMessageBox, QWidget, QAbstractItemView
)
from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtGui import QColor

from .animated_progress import AnimatedProgressBar

from .styles import COLORS, GLOBAL_STYLESHEET
from core.batch_processor import BatchProcessor, BatchTask, TaskStatus, BatchProgress
from core.ffmpeg_commander import ProcessingParams
from utils.helpers import get_video_filter, SUPPORTED_VIDEO_FORMATS


class BatchWindow(QDialog):
    """批量处理窗口"""
    
    def __init__(self, params: ProcessingParams, parent=None):
        super().__init__(parent)
        
        self._params = params
        self._output_dir: Optional[str] = None
        
        # 批量处理器
        self.processor = BatchProcessor(self)
        self.processor.task_started.connect(self._on_task_started)
        self.processor.task_progress.connect(self._on_task_progress)
        self.processor.task_completed.connect(self._on_task_completed)
        self.processor.batch_progress.connect(self._on_batch_progress)
        self.processor.batch_finished.connect(self._on_batch_finished)
        
        self._setup_ui()
        self._update_buttons()
    
    def _setup_ui(self):
        self.setWindowTitle("批量处理")
        self.setMinimumSize(700, 500)
        self.resize(800, 600)
        self.setStyleSheet(GLOBAL_STYLESHEET + f"""
            QDialog {{
                background-color: {COLORS['bg_dark']};
            }}
            QTableWidget {{
                background-color: {COLORS['bg_main']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                gridline-color: {COLORS['border']};
            }}
            QTableWidget::item {{
                padding: 8px;
                border: none;
            }}
            QTableWidget::item:selected {{
                background-color: {COLORS['primary']};
                color: #0A0A0A;
            }}
            QHeaderView::section {{
                background-color: {COLORS['bg_elevated']};
                color: {COLORS['text_secondary']};
                padding: 10px;
                border: none;
                border-bottom: 1px solid {COLORS['border']};
                font-weight: 600;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # ===== 顶部操作栏 =====
        top_bar = QWidget()
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(12)
        
        # 添加文件
        self.add_files_btn = QPushButton("  📄  添加文件")
        self.add_files_btn.setProperty("class", "primary")
        self.add_files_btn.setFixedHeight(36)
        self.add_files_btn.clicked.connect(self._add_files)
        top_layout.addWidget(self.add_files_btn)
        
        # 添加文件夹
        self.add_folder_btn = QPushButton("  📁  添加文件夹")
        self.add_folder_btn.setFixedHeight(36)
        self.add_folder_btn.clicked.connect(self._add_folder)
        top_layout.addWidget(self.add_folder_btn)
        
        # 移除选中
        self.remove_btn = QPushButton("  🗑  移除选中")
        self.remove_btn.setFixedHeight(36)
        self.remove_btn.clicked.connect(self._remove_selected)
        top_layout.addWidget(self.remove_btn)
        
        # 清空列表
        self.clear_btn = QPushButton("清空")
        self.clear_btn.setFixedHeight(36)
        self.clear_btn.clicked.connect(self._clear_all)
        top_layout.addWidget(self.clear_btn)
        
        top_layout.addStretch()
        
        # 任务数量
        self.count_label = QLabel("0 个文件")
        self.count_label.setStyleSheet(f"color: {COLORS['text_tertiary']}; font-size: 13px;")
        top_layout.addWidget(self.count_label)
        
        layout.addWidget(top_bar)
        
        # ===== 任务列表 =====
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["文件名", "状态", "进度", "耗时"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 150)
        self.table.setColumnWidth(3, 80)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table, 1)
        
        # ===== 输出设置 =====
        output_bar = QWidget()
        output_layout = QHBoxLayout(output_bar)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(12)
        
        output_label = QLabel("输出目录:")
        output_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        output_layout.addWidget(output_label)
        
        self.output_path_label = QLabel("未选择")
        self.output_path_label.setStyleSheet(f"""
            color: {COLORS['text_tertiary']};
            padding: 8px 12px;
            background: {COLORS['bg_input']};
            border-radius: 6px;
        """)
        output_layout.addWidget(self.output_path_label, 1)
        
        self.select_output_btn = QPushButton("选择目录")
        self.select_output_btn.setFixedHeight(36)
        self.select_output_btn.clicked.connect(self._select_output_dir)
        output_layout.addWidget(self.select_output_btn)
        
        layout.addWidget(output_bar)
        
        # ===== 整体进度 =====
        progress_bar = QWidget()
        progress_layout = QVBoxLayout(progress_bar)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)
        
        self.overall_progress = AnimatedProgressBar()
        self.overall_progress.setMinimum(0)
        self.overall_progress.setMaximum(100)
        self.overall_progress.setValue(0)
        self.overall_progress.setFixedHeight(8)
        progress_layout.addWidget(self.overall_progress)
        
        self.progress_label = QLabel("就绪")
        self.progress_label.setStyleSheet(f"color: {COLORS['text_tertiary']}; font-size: 12px;")
        progress_layout.addWidget(self.progress_label)
        
        layout.addWidget(progress_bar)
        
        # ===== 底部按钮 =====
        bottom_bar = QWidget()
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(12)
        
        bottom_layout.addStretch()
        
        # 取消按钮
        self.cancel_btn = QPushButton("取消处理")
        self.cancel_btn.setFixedHeight(40)
        self.cancel_btn.setFixedWidth(100)
        self.cancel_btn.clicked.connect(self._cancel)
        self.cancel_btn.hide()
        bottom_layout.addWidget(self.cancel_btn)
        
        # 关闭按钮
        self.close_btn = QPushButton("关闭")
        self.close_btn.setFixedHeight(40)
        self.close_btn.setFixedWidth(100)
        self.close_btn.clicked.connect(self.close)
        bottom_layout.addWidget(self.close_btn)
        
        # 开始按钮
        self.start_btn = QPushButton("  ▶  开始处理")
        self.start_btn.setProperty("class", "success")
        self.start_btn.setFixedHeight(40)
        self.start_btn.setFixedWidth(140)
        self.start_btn.clicked.connect(self._start)
        bottom_layout.addWidget(self.start_btn)
        
        layout.addWidget(bottom_bar)
    
    def _add_files(self):
        """添加文件"""
        if not self._ensure_output_dir():
            return
        
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择视频文件", "", get_video_filter()
        )
        
        for file_path in files:
            task = self.processor.add_task(file_path, self._output_dir)
            self._add_task_row(task)
        
        self._update_count()
        self._update_buttons()
    
    def _add_folder(self):
        """添加文件夹"""
        if not self._ensure_output_dir():
            return
        
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if folder:
            tasks = self.processor.add_tasks_from_folder(folder, self._output_dir)
            for task in tasks:
                self._add_task_row(task)
            
            self._update_count()
            self._update_buttons()
    
    def _ensure_output_dir(self) -> bool:
        """确保已选择输出目录"""
        if not self._output_dir:
            QMessageBox.information(self, "提示", "请先选择输出目录")
            self._select_output_dir()
        return self._output_dir is not None
    
    def _select_output_dir(self):
        """选择输出目录"""
        folder = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if folder:
            self._output_dir = folder
            # 显示缩短的路径
            display = folder if len(folder) <= 50 else "..." + folder[-47:]
            self.output_path_label.setText(display)
            self.output_path_label.setStyleSheet(f"""
                color: {COLORS['text_primary']};
                padding: 8px 12px;
                background: {COLORS['bg_input']};
                border-radius: 6px;
            """)
    
    def _remove_selected(self):
        """移除选中项"""
        rows = set()
        for item in self.table.selectedItems():
            rows.add(item.row())
        
        # 获取要移除的任务ID
        task_ids = []
        for row in rows:
            task_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
            task_ids.append(task_id)
        
        # 移除任务
        for task_id in task_ids:
            self.processor.remove_task(task_id)
        
        # 刷新表格
        self._refresh_table()
        self._update_count()
        self._update_buttons()
    
    def _clear_all(self):
        """清空所有"""
        if self.processor.task_count > 0:
            reply = QMessageBox.question(
                self, "确认", "确定要清空所有任务吗？"
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.processor.clear_tasks()
                self.table.setRowCount(0)
                self._update_count()
                self._update_buttons()
    
    def _start(self):
        """开始处理"""
        if self.processor.task_count == 0:
            QMessageBox.warning(self, "提示", "请先添加要处理的视频")
            return
        
        if not self._output_dir:
            QMessageBox.warning(self, "提示", "请选择输出目录")
            return
        
        # 禁用控件
        self._set_ui_running(True)
        
        # 开始处理
        self.processor.start(self._params)
    
    def _cancel(self):
        """取消处理"""
        self.processor.cancel()
        self.progress_label.setText("正在取消...")
    
    def _add_task_row(self, task: BatchTask):
        """添加任务行"""
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        # 文件名
        name_item = QTableWidgetItem(task.filename)
        name_item.setData(Qt.ItemDataRole.UserRole, task.id)
        name_item.setFlags(name_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 0, name_item)
        
        # 状态
        status_item = QTableWidgetItem("等待中")
        status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        status_item.setForeground(QColor(COLORS['text_tertiary']))
        self.table.setItem(row, 1, status_item)
        
        # 进度条
        progress_bar = QProgressBar()
        progress_bar.setMinimum(0)
        progress_bar.setMaximum(100)
        progress_bar.setValue(0)
        progress_bar.setTextVisible(True)
        progress_bar.setFormat("%p%")
        progress_bar.setFixedHeight(20)
        self.table.setCellWidget(row, 2, progress_bar)
        
        # 耗时
        time_item = QTableWidgetItem("-")
        time_item.setFlags(time_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        time_item.setForeground(QColor(COLORS['text_tertiary']))
        self.table.setItem(row, 3, time_item)
    
    def _refresh_table(self):
        """刷新表格"""
        self.table.setRowCount(0)
        for task in self.processor.get_tasks():
            self._add_task_row(task)
    
    def _update_count(self):
        """更新数量显示"""
        count = self.processor.task_count
        self.count_label.setText(f"{count} 个文件")
    
    def _update_buttons(self):
        """更新按钮状态"""
        has_tasks = self.processor.task_count > 0
        self.start_btn.setEnabled(has_tasks and not self.processor.is_running)
        self.remove_btn.setEnabled(has_tasks and not self.processor.is_running)
        self.clear_btn.setEnabled(has_tasks and not self.processor.is_running)
    
    def _set_ui_running(self, running: bool):
        """设置运行状态UI"""
        self.add_files_btn.setEnabled(not running)
        self.add_folder_btn.setEnabled(not running)
        self.remove_btn.setEnabled(not running)
        self.clear_btn.setEnabled(not running)
        self.select_output_btn.setEnabled(not running)
        self.start_btn.setVisible(not running)
        self.cancel_btn.setVisible(running)
        self.close_btn.setEnabled(not running)
    
    def _find_row_by_task_id(self, task_id: int) -> int:
        """通过任务ID找到行号"""
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == task_id:
                return row
        return -1
    
    @pyqtSlot(int)
    def _on_task_started(self, task_id: int):
        """任务开始"""
        row = self._find_row_by_task_id(task_id)
        if row >= 0:
            status_item = self.table.item(row, 1)
            status_item.setText("处理中")
            status_item.setForeground(QColor(COLORS['primary']))
    
    @pyqtSlot(int, float)
    def _on_task_progress(self, task_id: int, progress: float):
        """任务进度"""
        row = self._find_row_by_task_id(task_id)
        if row >= 0:
            progress_bar = self.table.cellWidget(row, 2)
            if progress_bar:
                progress_bar.setValue(int(progress))
    
    @pyqtSlot(int, bool, str)
    def _on_task_completed(self, task_id: int, success: bool, message: str):
        """任务完成"""
        row = self._find_row_by_task_id(task_id)
        if row >= 0:
            status_item = self.table.item(row, 1)
            time_item = self.table.item(row, 3)
            progress_bar = self.table.cellWidget(row, 2)
            
            if success:
                status_item.setText("完成")
                status_item.setForeground(QColor(COLORS['success']))
                if progress_bar:
                    progress_bar.setValue(100)
            else:
                status_item.setText("失败" if "取消" not in message else "已取消")
                status_item.setForeground(QColor(COLORS['error']))
            
            # 更新耗时
            task = None
            for t in self.processor.get_tasks():
                if t.id == task_id:
                    task = t
                    break
            
            if task and task.elapsed_time > 0:
                time_item.setText(self._format_time(task.elapsed_time))
    
    @pyqtSlot(object)
    def _on_batch_progress(self, progress: BatchProgress):
        """整体进度"""
        self.overall_progress.setValue(int(progress.overall_progress))
        
        if progress.is_running:
            self.progress_label.setText(
                f"正在处理 {progress.current_task_index + 1}/{progress.total_tasks} "
                f"({progress.completed_tasks} 完成, {progress.failed_tasks} 失败)"
            )
    
    @pyqtSlot(int, int, float, bool)
    def _on_batch_finished(self, success: int, failed: int, total_time: float, was_cancelled: bool):
        """批量完成"""
        self._set_ui_running(False)
        
        time_str = self._format_time(total_time)
        
        if was_cancelled:
            # 取消状态
            self.progress_label.setText(
                f"已取消: {success} 已完成, {failed} 失败"
            )
            QMessageBox.warning(
                self, "已取消",
                f"批量处理已取消\n\n"
                f"已完成: {success}\n"
                f"失败: {failed}\n"
                f"耗时: {time_str}"
            )
        else:
            # 正常完成
            self.progress_label.setText(
                f"处理完成: {success} 成功, {failed} 失败, 总耗时 {time_str}"
            )
            
            if failed > 0:
                QMessageBox.warning(
                    self, "完成",
                    f"批量处理完成（部分失败）\n\n"
                    f"成功: {success}\n"
                    f"失败: {failed}\n"
                    f"总耗时: {time_str}"
                )
            else:
                QMessageBox.information(
                    self, "完成",
                    f"批量处理完成！\n\n"
                    f"成功: {success}\n"
                    f"总耗时: {time_str}"
                )
    
    def _format_time(self, seconds: float) -> str:
        """格式化时间"""
        if seconds < 60:
            return f"{seconds:.1f}秒"
        m, s = divmod(int(seconds), 60)
        if m < 60:
            return f"{m}分{s}秒"
        h, m = divmod(m, 60)
        return f"{h}时{m}分{s}秒"
    
    def closeEvent(self, event):
        """关闭事件"""
        if self.processor.is_running:
            reply = QMessageBox.question(
                self, "确认", "正在处理中，确定要关闭吗？"
            )
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.processor.cancel()
        
        event.accept()

