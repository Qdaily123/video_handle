"""
批量处理器模块
管理多视频批量处理队列
"""

import os
import time
import threading
from typing import List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from PyQt6.QtCore import QObject, pyqtSignal

from .ffmpeg_commander import FFmpegCommander, ProcessingParams
from .video_processor import VideoProcessor


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"       # 等待中
    PROCESSING = "processing" # 处理中
    COMPLETED = "completed"   # 已完成
    FAILED = "failed"         # 失败
    CANCELLED = "cancelled"   # 已取消


@dataclass
class BatchTask:
    """批量任务项"""
    id: int
    input_path: str
    output_path: str
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0
    error_message: str = ""
    start_time: float = 0.0
    end_time: float = 0.0
    
    @property
    def filename(self) -> str:
        return os.path.basename(self.input_path)
    
    @property
    def elapsed_time(self) -> float:
        if self.end_time > 0:
            return self.end_time - self.start_time
        elif self.start_time > 0:
            return time.time() - self.start_time
        return 0.0


@dataclass
class BatchProgress:
    """批量处理进度"""
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    current_task_index: int = 0
    current_task_progress: float = 0.0
    is_running: bool = False
    is_finished: bool = False
    
    @property
    def overall_progress(self) -> float:
        if self.total_tasks == 0:
            return 0.0
        base = (self.completed_tasks / self.total_tasks) * 100
        current = (self.current_task_progress / self.total_tasks)
        return min(100.0, base + current)


class BatchProcessor(QObject):
    """
    批量处理器
    管理视频处理队列，顺序执行
    """
    
    # 信号
    task_started = pyqtSignal(int)           # 任务开始 (task_id)
    task_progress = pyqtSignal(int, float)   # 任务进度 (task_id, progress)
    task_completed = pyqtSignal(int, bool, str)  # 任务完成 (task_id, success, message)
    batch_progress = pyqtSignal(object)      # 整体进度 (BatchProgress)
    batch_finished = pyqtSignal(int, int, float, bool)  # 批量完成 (success, fail, time, cancelled)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._tasks: List[BatchTask] = []
        self._params: Optional[ProcessingParams] = None
        self._is_running = False
        self._is_cancelled = False
        self._current_task_id = -1
        self._task_id_counter = 0
        
        self._commander = FFmpegCommander()
        self._processor = VideoProcessor()
        self._processor.progress_updated.connect(self._on_task_progress)
        self._processor.processing_finished.connect(self._on_task_finished)
        
        self._batch_start_time = 0.0
        self._lock = threading.Lock()
    
    @property
    def is_running(self) -> bool:
        return self._is_running
    
    @property
    def task_count(self) -> int:
        return len(self._tasks)
    
    def get_tasks(self) -> List[BatchTask]:
        """获取所有任务"""
        return self._tasks.copy()
    
    def add_task(self, input_path: str, output_dir: str) -> BatchTask:
        """
        添加任务
        
        Args:
            input_path: 输入视频路径
            output_dir: 输出目录
            
        Returns:
            创建的任务
        """
        # 生成输出路径
        filename = os.path.basename(input_path)
        name, _ = os.path.splitext(filename)
        output_path = os.path.join(output_dir, f"{name}_processed.mp4")
        
        # 处理重名
        counter = 1
        while os.path.exists(output_path):
            output_path = os.path.join(output_dir, f"{name}_processed_{counter}.mp4")
            counter += 1
        
        task = BatchTask(
            id=self._task_id_counter,
            input_path=input_path,
            output_path=output_path
        )
        
        self._task_id_counter += 1
        self._tasks.append(task)
        
        return task
    
    def add_tasks_from_folder(self, folder_path: str, output_dir: str) -> List[BatchTask]:
        """
        从文件夹添加所有视频
        
        Args:
            folder_path: 输入文件夹
            output_dir: 输出目录
            
        Returns:
            添加的任务列表
        """
        from utils.helpers import SUPPORTED_VIDEO_FORMATS
        
        added = []
        for filename in os.listdir(folder_path):
            ext = os.path.splitext(filename)[1].lower()
            if ext in SUPPORTED_VIDEO_FORMATS:
                input_path = os.path.join(folder_path, filename)
                task = self.add_task(input_path, output_dir)
                added.append(task)
        
        return added
    
    def remove_task(self, task_id: int) -> bool:
        """移除任务"""
        if self._is_running:
            return False
        
        self._tasks = [t for t in self._tasks if t.id != task_id]
        return True
    
    def clear_tasks(self):
        """清空所有任务"""
        if not self._is_running:
            self._tasks.clear()
    
    def start(self, params: ProcessingParams):
        """
        开始批量处理
        
        Args:
            params: 处理参数
        """
        if self._is_running or not self._tasks:
            return
        
        self._params = params
        self._is_running = True
        self._is_cancelled = False
        self._batch_start_time = time.time()
        
        # 重置所有任务状态
        for task in self._tasks:
            if task.status != TaskStatus.COMPLETED:
                task.status = TaskStatus.PENDING
                task.progress = 0.0
                task.error_message = ""
        
        # 开始处理第一个任务
        self._process_next()
    
    def cancel(self):
        """
        取消批量处理
        立即终止当前任务并停止队列
        """
        self._is_cancelled = True
        
        # 标记当前任务为取消
        if self._current_task_id >= 0:
            task = self._get_task(self._current_task_id)
            if task:
                task.status = TaskStatus.CANCELLED
        
        # 立即终止正在处理的任务
        if self._processor.is_processing:
            self._processor.cancel()
    
    def _process_next(self):
        """处理下一个任务"""
        if self._is_cancelled:
            self._finish_batch()
            return
        
        # 找到下一个待处理任务
        next_task = None
        for task in self._tasks:
            if task.status == TaskStatus.PENDING:
                next_task = task
                break
        
        if not next_task:
            self._finish_batch()
            return
        
        # 开始处理
        self._current_task_id = next_task.id
        next_task.status = TaskStatus.PROCESSING
        next_task.start_time = time.time()
        
        self.task_started.emit(next_task.id)
        self._emit_batch_progress()
        
        # 处理抽帧模式的背景
        params = ProcessingParams(**vars(self._params))
        if params.background_mode.value == "frame":
            from .preview_generator import PreviewGenerator
            gen = PreviewGenerator()
            frame_path = gen.extract_frame_for_background(
                next_task.input_path, params.frame_timestamp
            )
            if frame_path:
                params.background_image_path = frame_path
        
        # 启动处理
        self._processor.process_video(
            next_task.input_path,
            next_task.output_path,
            params
        )
    
    def _on_task_progress(self, progress):
        """任务进度回调"""
        if self._current_task_id >= 0:
            task = self._get_task(self._current_task_id)
            if task:
                task.progress = progress.percentage
                self.task_progress.emit(task.id, progress.percentage)
                self._emit_batch_progress()
    
    def _on_task_finished(self, success: bool, message: str):
        """任务完成回调"""
        task = self._get_task(self._current_task_id)
        if task:
            task.end_time = time.time()
            if success:
                task.status = TaskStatus.COMPLETED
                task.progress = 100.0
            else:
                task.status = TaskStatus.FAILED if "取消" not in message else TaskStatus.CANCELLED
                task.error_message = message
            
            self.task_completed.emit(task.id, success, message)
        
        self._current_task_id = -1
        
        # 处理下一个
        if not self._is_cancelled:
            self._process_next()
        else:
            self._finish_batch()
    
    def _finish_batch(self):
        """完成批量处理"""
        self._is_running = False
        
        total_time = time.time() - self._batch_start_time
        success_count = sum(1 for t in self._tasks if t.status == TaskStatus.COMPLETED)
        fail_count = sum(1 for t in self._tasks if t.status == TaskStatus.FAILED)
        cancelled_count = sum(1 for t in self._tasks if t.status == TaskStatus.CANCELLED)
        
        self._emit_batch_progress(finished=True)
        
        # 传递是否为取消状态
        was_cancelled = self._is_cancelled
        self.batch_finished.emit(success_count, fail_count, total_time, was_cancelled)
    
    def _get_task(self, task_id: int) -> Optional[BatchTask]:
        """获取任务"""
        for task in self._tasks:
            if task.id == task_id:
                return task
        return None
    
    def _emit_batch_progress(self, finished: bool = False):
        """发送整体进度"""
        completed = sum(1 for t in self._tasks if t.status == TaskStatus.COMPLETED)
        failed = sum(1 for t in self._tasks if t.status == TaskStatus.FAILED)
        
        current_idx = 0
        current_progress = 0.0
        for i, task in enumerate(self._tasks):
            if task.status == TaskStatus.PROCESSING:
                current_idx = i
                current_progress = task.progress
                break
        
        progress = BatchProgress(
            total_tasks=len(self._tasks),
            completed_tasks=completed,
            failed_tasks=failed,
            current_task_index=current_idx,
            current_task_progress=current_progress,
            is_running=self._is_running,
            is_finished=finished
        )
        
        self.batch_progress.emit(progress)

