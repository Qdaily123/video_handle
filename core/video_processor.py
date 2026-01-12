"""
视频处理器模块
负责执行FFmpeg命令、管理处理进度
使用Qt信号槽机制确保线程安全的UI更新
"""

import subprocess
import threading
import re
import os
from typing import Optional, Callable
from dataclasses import dataclass

from PyQt6.QtCore import QObject, pyqtSignal

from .ffmpeg_commander import FFmpegCommander, ProcessingParams


@dataclass
class ProcessingProgress:
    """处理进度数据类"""
    current_time: float = 0.0       # 当前处理时间(秒)
    total_duration: float = 0.0     # 总时长(秒)
    percentage: float = 0.0         # 百分比(0-100)
    fps: float = 0.0                # 当前处理帧率
    bitrate: str = ""               # 当前码率
    speed: str = ""                 # 处理速度
    is_finished: bool = False       # 是否完成
    is_error: bool = False          # 是否出错
    error_message: str = ""         # 错误信息


class VideoProcessor(QObject):
    """
    视频处理器
    负责执行FFmpeg处理命令并监控进度
    使用Qt信号确保线程安全
    """
    
    # Qt信号 - 用于线程安全的UI更新
    progress_updated = pyqtSignal(object)  # 发送ProcessingProgress对象
    processing_finished = pyqtSignal(bool, str)  # 发送(success, message)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.commander = FFmpegCommander()
        self._process: Optional[subprocess.Popen] = None
        self._is_processing = False
        self._is_cancelled = False
    
    @property
    def is_processing(self) -> bool:
        """是否正在处理中"""
        return self._is_processing
    
    def process_video(
        self,
        input_path: str,
        output_path: str,
        params: ProcessingParams
    ) -> bool:
        """
        开始处理视频(异步)
        
        Args:
            input_path: 输入视频路径
            output_path: 输出视频路径
            params: 处理参数
            
        Returns:
            是否成功启动处理
        """
        if self._is_processing:
            print("已有处理任务在进行中")
            return False
        
        # 验证输入文件
        if not os.path.exists(input_path):
            self.processing_finished.emit(False, f"输入文件不存在: {input_path}")
            return False
        
        # 验证FFmpeg
        if not self.commander.check_ffmpeg_available():
            self.processing_finished.emit(False, "FFmpeg未安装或不在系统PATH中")
            return False
        
        # 获取视频信息
        video_info = self.commander.get_video_info(input_path)
        total_duration = video_info.get("duration", 0)
        
        # 构建命令
        cmd = self.commander.build_command(input_path, output_path, params)
        
        print(f"执行命令: {' '.join(cmd)}")
        
        # 在新线程中执行
        self._is_processing = True
        self._is_cancelled = False
        
        thread = threading.Thread(
            target=self._run_ffmpeg,
            args=(cmd, total_duration),
            daemon=True
        )
        thread.start()
        
        return True
    
    def cancel(self):
        """
        取消当前处理 - 强制终止FFmpeg进程
        使用多重终止策略确保快速响应
        """
        self._is_cancelled = True
        if self._process:
            try:
                import os
                import signal
                
                pid = self._process.pid
                
                # Windows: 使用taskkill强制终止进程树
                if os.name == 'nt':
                    # /F 强制终止, /T 终止子进程树, /PID 进程ID
                    os.system(f'taskkill /F /T /PID {pid} >nul 2>&1')
                else:
                    # Unix: 发送SIGKILL信号
                    try:
                        os.killpg(os.getpgid(pid), signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        pass
                    
                # 备用方案：直接kill
                try:
                    self._process.kill()
                except Exception:
                    pass
                    
            except Exception:
                # 最后手段
                try:
                    self._process.kill()
                except Exception:
                    pass
    
    def _run_ffmpeg(self, cmd: list, total_duration: float):
        """
        在后台线程执行FFmpeg命令
        使用Qt信号发送进度更新（线程安全）
        """
        try:
            # 启动FFmpeg进程
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            # 读取stderr获取进度信息
            progress = ProcessingProgress(total_duration=total_duration)
            
            # FFmpeg的进度信息输出到stderr，使用UTF-8解码
            try:
                for line_bytes in self._process.stderr:
                    if self._is_cancelled:
                        break
                    line = line_bytes.decode('utf-8', errors='ignore')
                    
                    # 解析进度信息
                    self._parse_progress(line, progress)
                    
                    # 通过信号发送进度（线程安全）
                    self.progress_updated.emit(progress)
            except (IOError, OSError):
                # 进程被终止时，读取可能失败
                pass
            
            # 等待进程完成（带超时）
            try:
                self._process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                # 超时则强制终止
                try:
                    self._process.kill()
                    self._process.wait(timeout=1)
                except Exception:
                    pass
            
            # 检查结果
            if self._is_cancelled:
                progress.is_finished = True
                progress.is_error = True
                progress.error_message = "处理已取消"
            elif self._process.returncode != 0:
                progress.is_finished = True
                progress.is_error = True
                progress.error_message = f"FFmpeg错误 (返回码: {self._process.returncode})"
            else:
                progress.is_finished = True
                progress.percentage = 100.0
            
            # 发送最终进度
            self.progress_updated.emit(progress)
            
            # 发送完成信号
            if progress.is_error:
                self.processing_finished.emit(False, progress.error_message)
            else:
                self.processing_finished.emit(True, "处理完成")
                    
        except Exception as e:
            self.processing_finished.emit(False, f"处理异常: {str(e)}")
        finally:
            self._is_processing = False
            self._process = None
    
    def _parse_progress(self, line: str, progress: ProcessingProgress):
        """
        解析FFmpeg输出行，提取进度信息
        FFmpeg输出格式示例:
        frame= 1234 fps= 30 q=28.0 size=   10240kB time=00:00:41.23 bitrate= 2034.5kbits/s speed=1.00x
        """
        # 提取时间
        time_match = re.search(r'time=(\d{2}):(\d{2}):(\d{2})\.(\d{2})', line)
        if time_match:
            hours = int(time_match.group(1))
            minutes = int(time_match.group(2))
            seconds = int(time_match.group(3))
            centiseconds = int(time_match.group(4))
            
            progress.current_time = hours * 3600 + minutes * 60 + seconds + centiseconds / 100.0
            
            if progress.total_duration > 0:
                progress.percentage = min(100.0, (progress.current_time / progress.total_duration) * 100)
        
        # 提取FPS
        fps_match = re.search(r'fps=\s*([\d.]+)', line)
        if fps_match:
            progress.fps = float(fps_match.group(1))
        
        # 提取码率
        bitrate_match = re.search(r'bitrate=\s*([\d.]+\s*\w+/s)', line)
        if bitrate_match:
            progress.bitrate = bitrate_match.group(1)
        
        # 提取速度
        speed_match = re.search(r'speed=\s*([\d.]+x)', line)
        if speed_match:
            progress.speed = speed_match.group(1)


class VideoProcessorSync:
    """
    同步视频处理器
    用于预览生成等需要同步等待的场景
    """
    
    def __init__(self):
        self.commander = FFmpegCommander()
    
    def extract_frame(
        self,
        input_path: str,
        timestamp: float,
        output_path: str
    ) -> bool:
        """
        同步提取视频帧
        
        Args:
            input_path: 输入视频路径
            timestamp: 时间戳(秒)
            output_path: 输出图片路径
            
        Returns:
            是否成功
        """
        cmd = self.commander.build_extract_frame_command(
            input_path, timestamp, output_path
        )
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            return result.returncode == 0
        except Exception as e:
            print(f"提取帧失败: {e}")
            return False
    
    def generate_preview(
        self,
        input_path: str,
        output_path: str,
        params: ProcessingParams,
        timestamp: float = 0.0
    ) -> bool:
        """
        同步生成预览图片
        
        Args:
            input_path: 输入视频路径
            output_path: 输出图片路径
            params: 处理参数
            timestamp: 预览时间点
            
        Returns:
            是否成功
        """
        cmd = self.commander.build_command(
            input_path, output_path, params,
            preview_mode=True,
            preview_frame=timestamp
        )
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            if result.returncode != 0:
                stderr = result.stderr.decode('utf-8', errors='ignore')
                print(f"预览生成失败: {stderr}")
                return False
            
            return os.path.exists(output_path)
        except Exception as e:
            print(f"预览生成异常: {e}")
            return False


# 测试
if __name__ == "__main__":
    processor = VideoProcessorSync()
    
    print("同步处理器已创建")
    print(f"FFmpeg可用: {processor.commander.check_ffmpeg_available()}")

