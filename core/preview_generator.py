"""
预览生成器模块
负责生成实时预览，支持防抖机制
使用Qt信号槽机制确保线程安全的UI更新
"""

import os
import tempfile
import threading
import time
from typing import Optional, Callable
from dataclasses import dataclass

from PyQt6.QtCore import QObject, pyqtSignal

from .ffmpeg_commander import FFmpegCommander, ProcessingParams
from .video_processor import VideoProcessorSync


@dataclass
class PreviewResult:
    """预览结果"""
    success: bool
    image_path: Optional[str] = None
    error_message: str = ""


class PreviewGenerator(QObject):
    """
    预览生成器
    支持防抖机制，避免频繁调用
    使用Qt信号确保线程安全
    """
    
    # Qt信号 - 预览生成完成
    preview_ready = pyqtSignal(object)  # 发送PreviewResult对象
    
    # 防抖延迟(秒)
    DEBOUNCE_DELAY = 0.5
    
    def __init__(self, temp_dir: Optional[str] = None, parent=None):
        """
        初始化预览生成器
        
        Args:
            temp_dir: 临时文件目录，默认使用系统临时目录
            parent: 父QObject
        """
        super().__init__(parent)
        self.temp_dir = temp_dir or tempfile.gettempdir()
        self.processor = VideoProcessorSync()
        
        self._preview_path: Optional[str] = None
        self._frame_path: Optional[str] = None
        
        # 防抖相关
        self._debounce_timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()
    
    def get_preview_path(self) -> str:
        """获取预览图片路径"""
        if not self._preview_path:
            self._preview_path = os.path.join(self.temp_dir, "video_tool_preview.jpg")
        return self._preview_path
    
    def get_frame_path(self) -> str:
        """获取抽帧图片路径"""
        if not self._frame_path:
            self._frame_path = os.path.join(self.temp_dir, "video_tool_frame.jpg")
        return self._frame_path
    
    def request_preview(
        self,
        input_video: str,
        params: ProcessingParams,
        timestamp: float = 0.0,
        immediate: bool = False
    ):
        """
        请求生成预览(支持防抖)
        
        Args:
            input_video: 输入视频路径
            params: 处理参数
            timestamp: 预览时间点
            immediate: 是否立即执行(跳过防抖)
        """
        with self._lock:
            # 取消之前的延时任务
            if self._debounce_timer:
                self._debounce_timer.cancel()
            
            if immediate:
                # 立即执行
                self._generate_preview_async(input_video, params, timestamp)
            else:
                # 设置新的延时任务
                self._debounce_timer = threading.Timer(
                    self.DEBOUNCE_DELAY,
                    self._generate_preview_async,
                    args=(input_video, params, timestamp)
                )
                self._debounce_timer.start()
    
    def _generate_preview_async(
        self,
        input_video: str,
        params: ProcessingParams,
        timestamp: float
    ):
        """在后台线程生成预览"""
        thread = threading.Thread(
            target=self._do_generate_preview,
            args=(input_video, params, timestamp),
            daemon=True
        )
        thread.start()
    
    def _do_generate_preview(
        self,
        input_video: str,
        params: ProcessingParams,
        timestamp: float
    ):
        """执行预览生成，完成后通过信号通知"""
        preview_path = self.get_preview_path()
        
        # 如果是抽帧模式，需要先提取背景帧
        if params.background_mode.value == "frame":
            frame_path = self.get_frame_path()
            if self.processor.extract_frame(input_video, params.frame_timestamp, frame_path):
                params.background_image_path = frame_path
            else:
                # 通过信号发送错误结果
                self.preview_ready.emit(PreviewResult(
                    success=False,
                    error_message="提取背景帧失败"
                ))
                return
        
        # 生成预览
        success = self.processor.generate_preview(
            input_video, preview_path, params, timestamp
        )
        
        # 通过信号发送结果（线程安全）
        if success:
            self.preview_ready.emit(PreviewResult(
                success=True,
                image_path=preview_path
            ))
        else:
            self.preview_ready.emit(PreviewResult(
                success=False,
                error_message="预览生成失败"
            ))
    
    def extract_frame_for_background(
        self,
        input_video: str,
        timestamp: float
    ) -> Optional[str]:
        """
        同步提取帧用于背景预览
        
        Args:
            input_video: 输入视频路径
            timestamp: 时间戳
            
        Returns:
            提取的帧图片路径，失败返回None
        """
        frame_path = self.get_frame_path()
        
        if self.processor.extract_frame(input_video, timestamp, frame_path):
            return frame_path
        return None
    
    def cleanup(self):
        """清理临时文件"""
        with self._lock:
            if self._debounce_timer:
                self._debounce_timer.cancel()
                self._debounce_timer = None
        
        try:
            if self._preview_path and os.path.exists(self._preview_path):
                os.remove(self._preview_path)
        except Exception:
            pass
        
        try:
            if self._frame_path and os.path.exists(self._frame_path):
                os.remove(self._frame_path)
        except Exception:
            pass


class FrameExtractor:
    """
    帧提取器
    用于预览视频中的各个帧，支持快速导航
    """
    
    def __init__(self, temp_dir: Optional[str] = None):
        self.temp_dir = temp_dir or tempfile.gettempdir()
        self.commander = FFmpegCommander()
        self._cache: dict[float, str] = {}  # 缓存已提取的帧
        self._max_cache_size = 10
    
    def extract_frame(
        self,
        input_video: str,
        timestamp: float,
        use_cache: bool = True
    ) -> Optional[str]:
        """
        提取指定时间戳的帧
        
        Args:
            input_video: 输入视频路径
            timestamp: 时间戳(秒)
            use_cache: 是否使用缓存
            
        Returns:
            提取的帧图片路径
        """
        # 检查缓存
        if use_cache and timestamp in self._cache:
            cache_path = self._cache[timestamp]
            if os.path.exists(cache_path):
                return cache_path
        
        # 生成唯一文件名
        output_path = os.path.join(
            self.temp_dir,
            f"video_frame_{timestamp:.2f}_{time.time():.0f}.jpg"
        )
        
        # 执行提取
        cmd = self.commander.build_extract_frame_command(
            input_video, timestamp, output_path
        )
        
        try:
            import subprocess
            result = subprocess.run(
                cmd,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            if result.returncode == 0 and os.path.exists(output_path):
                # 更新缓存
                self._update_cache(timestamp, output_path)
                return output_path
            
        except Exception as e:
            print(f"帧提取失败: {e}")
        
        return None
    
    def _update_cache(self, timestamp: float, path: str):
        """更新缓存"""
        # 如果缓存已满，删除最旧的
        if len(self._cache) >= self._max_cache_size:
            oldest_key = next(iter(self._cache))
            oldest_path = self._cache.pop(oldest_key)
            try:
                if os.path.exists(oldest_path):
                    os.remove(oldest_path)
            except Exception:
                pass
        
        self._cache[timestamp] = path
    
    def clear_cache(self):
        """清理缓存"""
        for path in self._cache.values():
            try:
                if os.path.exists(path):
                    os.remove(path)
            except Exception:
                pass
        self._cache.clear()


# 测试
if __name__ == "__main__":
    generator = PreviewGenerator()
    print(f"预览路径: {generator.get_preview_path()}")
    print(f"帧路径: {generator.get_frame_path()}")

