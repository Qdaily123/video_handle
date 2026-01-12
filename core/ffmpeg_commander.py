"""
FFmpeg命令构建器模块
负责根据参数动态构建FFmpeg命令
"""

import os
import sys
from dataclasses import dataclass
from enum import Enum
from typing import Optional, List
import shutil
import subprocess


def get_ffmpeg_path() -> str:
    """
    获取FFmpeg可执行文件路径
    优先级: 便携版目录 > 系统PATH
    """
    # 检查便携版目录 (exe同级的ffmpeg文件夹)
    if getattr(sys, 'frozen', False):
        # PyInstaller打包后的路径
        app_dir = os.path.dirname(sys.executable)
    else:
        # 开发环境
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    portable_ffmpeg = os.path.join(app_dir, 'ffmpeg', 'ffmpeg.exe')
    if os.path.exists(portable_ffmpeg):
        return portable_ffmpeg
    
    # 回退到系统PATH
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    
    return "ffmpeg"  # 默认，可能会失败


def get_ffprobe_path() -> str:
    """获取FFprobe可执行文件路径"""
    if getattr(sys, 'frozen', False):
        app_dir = os.path.dirname(sys.executable)
    else:
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    portable_ffprobe = os.path.join(app_dir, 'ffmpeg', 'ffprobe.exe')
    if os.path.exists(portable_ffprobe):
        return portable_ffprobe
    
    system_ffprobe = shutil.which("ffprobe")
    if system_ffprobe:
        return system_ffprobe
    
    return "ffprobe"


class BackgroundMode(Enum):
    """背景模式枚举"""
    BLUR = "blur"           # 模糊模式
    FRAME = "frame"         # 抽帧图片模式
    SOLID = "solid"         # 纯色模式
    IMAGE = "image"         # 自选图片模式


@dataclass
class ProcessingParams:
    """视频处理参数数据类"""
    # 背景设置
    background_mode: BackgroundMode = BackgroundMode.BLUR
    blur_sigma: float = 20.0            # 模糊程度 (1-100)
    solid_color: str = "#000000"        # 纯色背景色 (hex)
    background_image_path: Optional[str] = None  # 背景图片路径
    frame_timestamp: float = 0.0        # 抽帧时间戳(秒)
    
    # 明度调节 (0-100, 100为原明度)
    brightness: int = 100
    
    # 前景设置
    scale_factor: float = 1.0           # 缩放比例 (0.1-2.0)
    x_offset: int = 0                   # X偏移 (相对于居中位置)
    y_offset: int = 0                   # Y偏移 (相对于居中位置)
    auto_center: bool = True            # 是否自动居中
    
    # 输出设置
    use_hardware_accel: bool = False    # 使用硬件加速
    output_quality: int = 23            # CRF值 (0-28, 越低质量越高，0为无损)
    encoding_speed: str = "fast"        # 编码速度: ultrafast, superfast, veryfast, faster, fast, medium
    output_width: int = 1920            # 输出宽度
    output_height: int = 1080           # 输出高度


class FFmpegCommander:
    """
    FFmpeg命令构建器
    使用Builder模式组装复杂的filter_complex命令
    """
    
    def __init__(self):
        self.inputs: List[str] = []
        self.filter_complex: List[str] = []
        self.output_options: List[str] = []
        self._video_info: Optional[dict] = None
        self.canvas_w = 1920
        self.canvas_h = 1080
        
    @staticmethod
    def check_ffmpeg_available() -> bool:
        """检查FFmpeg是否可用"""
        ffmpeg = get_ffmpeg_path()
        if os.path.exists(ffmpeg):
            return True
        return shutil.which("ffmpeg") is not None
    
    @staticmethod
    def check_hardware_accel() -> bool:
        """检查是否支持NVIDIA硬件加速"""
        try:
            ffmpeg = get_ffmpeg_path()
            result = subprocess.run(
                [ffmpeg, "-hide_banner", "-encoders"],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            # 使用UTF-8解码，忽略错误
            stdout = result.stdout.decode('utf-8', errors='ignore')
            return "h264_nvenc" in stdout
        except Exception:
            return False
    
    @staticmethod
    def get_video_info(video_path: str) -> dict:
        """
        获取视频信息
        返回: {"width": int, "height": int, "duration": float, "fps": float}
        """
        try:
            # 使用ffprobe获取视频信息
            ffprobe = get_ffprobe_path()
            cmd = [
                ffprobe,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                video_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            # 使用UTF-8解码，忽略错误
            stdout = result.stdout.decode('utf-8', errors='ignore')
            
            import json
            data = json.loads(stdout)
            
            # 查找视频流
            video_stream = None
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_stream = stream
                    break
            
            if not video_stream:
                raise ValueError("未找到视频流")
            
            # 解析帧率
            fps_str = video_stream.get("r_frame_rate", "30/1")
            fps_parts = fps_str.split("/")
            fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else float(fps_parts[0])
            
            return {
                "width": int(video_stream.get("width", 0)),
                "height": int(video_stream.get("height", 0)),
                "duration": float(data.get("format", {}).get("duration", 0)),
                "fps": fps,
                "codec": video_stream.get("codec_name", "unknown")
            }
        except Exception as e:
            print(f"获取视频信息失败: {e}")
            return {"width": 0, "height": 0, "duration": 0, "fps": 30, "codec": "unknown"}
    
    def build_command(
        self,
        input_video: str,
        output_path: str,
        params: ProcessingParams,
        preview_mode: bool = False,
        preview_frame: int = 0
    ) -> List[str]:
        """
        构建完整的FFmpeg命令
        
        Args:
            input_video: 输入视频路径
            output_path: 输出路径
            params: 处理参数
            preview_mode: 是否为预览模式(只输出一帧)
            preview_frame: 预览帧位置(秒)
            
        Returns:
            完整的FFmpeg命令列表
        """
        self._reset()
        
        # 获取视频信息
        self._video_info = self.get_video_info(input_video)
        video_duration = self._video_info.get("duration", 0)
        video_fps = self._video_info.get("fps", 30)

        # 设置输出画布尺寸
        self.canvas_w = params.output_width
        self.canvas_h = params.output_height
        
        # 构建输入
        ffmpeg = get_ffmpeg_path()
        cmd = [ffmpeg, "-hide_banner", "-y"]
        
        # 使用所有CPU核心
        cmd.extend(["-threads", "0"])
        
        # 预览模式：跳转到指定位置
        if preview_mode:
            cmd.extend(["-ss", str(preview_frame)])
        
        # 主视频输入
        cmd.extend(["-i", input_video])
        
        # 根据背景模式添加额外输入
        # 对于图片输入：限制时长、设置帧率，避免无限循环
        if params.background_mode == BackgroundMode.IMAGE and params.background_image_path:
            # 图片作为背景：设置帧率和时长限制
            cmd.extend([
                "-loop", "1",
                "-framerate", str(video_fps),
                "-t", str(video_duration + 1),  # 比视频稍长
                "-i", params.background_image_path
            ])
        elif params.background_mode == BackgroundMode.FRAME and params.background_image_path:
            # 抽帧模式：同样限制时长
            cmd.extend([
                "-loop", "1",
                "-framerate", str(video_fps),
                "-t", str(video_duration + 1),
                "-i", params.background_image_path
            ])
        
        # 构建filter_complex
        filter_str = self._build_filter_complex(params)
        cmd.extend(["-filter_complex", filter_str])
        
        # 映射输出
        cmd.extend(["-map", "[out]"])
        
        # 预览模式只输出一帧（不需要音频）
        if preview_mode:
            cmd.extend(["-vframes", "1"])
            cmd.extend(["-q:v", "2"])  # JPEG质量
        else:
            # 正常模式映射音频
            cmd.extend(["-map", "0:a?"])
            
            # 限制输出时长（与源视频一致）
            cmd.extend(["-t", str(video_duration)])
            
            # 完整输出设置
            if params.use_hardware_accel and self.check_hardware_accel():
                # NVIDIA硬件加速 - 映射preset
                nvenc_preset_map = {
                    "ultrafast": "p1", "superfast": "p2", "veryfast": "p3",
                    "faster": "p4", "fast": "p5", "medium": "p6"
                }
                nvenc_preset = nvenc_preset_map.get(params.encoding_speed, "p4")
                cmd.extend(["-c:v", "h264_nvenc", "-preset", nvenc_preset, "-cq", str(params.output_quality)])
            else:
                # CPU编码 - 使用用户选择的preset
                cmd.extend(["-c:v", "libx264", "-crf", str(params.output_quality), "-preset", params.encoding_speed])
            
            cmd.extend(["-pix_fmt", "yuv420p"])
            cmd.extend(["-c:a", "copy"])
        
        cmd.append(output_path)
        
        return cmd
    
    def _reset(self):
        """重置构建器状态"""
        self.inputs = []
        self.filter_complex = []
        self.output_options = []
    
    def _build_filter_complex(self, params: ProcessingParams) -> str:
        """
        构建filter_complex字符串
        结构: 背景层 -> 明度遮罩层 -> 前景层 -> 合成
        """
        filters = []
        
        # ===== 1. 背景层构建 =====
        bg_filter = self._build_background_filter(params)
        filters.append(bg_filter)
        
        # ===== 2. 明度调节层 =====
        if params.brightness < 100:
            dim_filter = self._build_dimming_filter(params.brightness)
            filters.append(dim_filter)
        else:
            # 不需要明度调节时，直接重命名
            filters.append("[bg_base]copy[bg_final]")
        
        # ===== 3. 前景层处理 =====
        fg_filter = self._build_foreground_filter(params)
        filters.append(fg_filter)
        
        # ===== 4. 最终合成 =====
        overlay_filter = self._build_overlay_filter(params)
        filters.append(overlay_filter)
        
        return ";".join(filters)
    
    def _build_background_filter(self, params: ProcessingParams) -> str:
        """构建背景层滤镜"""
        cw = self.canvas_w
        ch = self.canvas_h
        
        if params.background_mode == BackgroundMode.BLUR:
            # 模糊模式：分流 -> 放大 -> 裁切 -> 模糊
            return (
                f"[0:v]split=2[fg_raw][bg_raw];"
                f"[bg_raw]scale={cw}:{ch}:"
                f"force_original_aspect_ratio=increase,"
                f"crop={cw}:{ch},"
                f"gblur=sigma={params.blur_sigma}[bg_base]"
            )
        
        elif params.background_mode == BackgroundMode.FRAME:
            # 抽帧模式：使用第二个输入(预提取的帧)
            return (
                f"[0:v]copy[fg_raw];"
                f"[1:v]scale={cw}:{ch}:"
                f"force_original_aspect_ratio=increase,"
                f"crop={cw}:{ch},"
                f"gblur=sigma={params.blur_sigma}[bg_base]"
            )
        
        elif params.background_mode == BackgroundMode.SOLID:
            # 纯色模式：使用color源
            # 移除#号，使用trim滤镜配合视频时长
            color = params.solid_color.lstrip('#')
            return (
                f"[0:v]copy[fg_raw];"
                f"color=c=0x{color}:s={cw}x{ch}:r=30[bg_base]"
            )
        
        elif params.background_mode == BackgroundMode.IMAGE:
            # 自选图片模式：使用第二个输入
            return (
                f"[0:v]copy[fg_raw];"
                f"[1:v]scale={cw}:{ch}:"
                f"force_original_aspect_ratio=increase,"
                f"crop={cw}:{ch}[bg_base]"
            )
        
        cw = self.canvas_w
        ch = self.canvas_h
        return f"[0:v]copy[fg_raw];color=c=black:s={cw}x{ch}[bg_base]"
    
    def _build_dimming_filter(self, brightness: int) -> str:
        """
        构建明度调节滤镜
        brightness: 0-100, 100为原亮度, 0为纯黑
        
        优化方案：直接在背景上应用亮度调节，避免额外的overlay操作
        """
        # 使用eq滤镜直接调节亮度，更高效
        # brightness参数转换为eq的brightness参数 (-1.0 到 1.0)
        # 100% -> 0 (原始), 0% -> -1.0 (纯黑)
        eq_brightness = (brightness / 100.0) - 1.0
        
        return (
            f"[bg_base]eq=brightness={eq_brightness:.2f}[bg_final]"
        )
    
    def _build_foreground_filter(self, params: ProcessingParams) -> str:
        """构建前景层滤镜"""
        # 等比缩放前景
        if params.scale_factor != 1.0:
            return f"[fg_raw]scale=iw*{params.scale_factor}:-1[fg_scaled]"
        else:
            return "[fg_raw]copy[fg_scaled]"
    
    def _build_overlay_filter(self, params: ProcessingParams) -> str:
        """构建overlay合成滤镜"""
        cw = self.canvas_w
        ch = self.canvas_h
        
        if self._video_info and params.auto_center:
            # 计算居中位置
            src_width = self._video_info.get("width", 1080)
            src_height = self._video_info.get("height", 1920)
            
            scaled_width = src_width * params.scale_factor
            scaled_height = src_height * params.scale_factor
            
            x_center = (cw - scaled_width) / 2
            y_center = (ch - scaled_height) / 2
            
            x_pos = int(x_center + params.x_offset)
            y_pos = int(y_center + params.y_offset)
        else:
            x_pos = params.x_offset
            y_pos = params.y_offset
        
        # 使用eof_action=repeat确保背景持续，以前景视频长度为准
        # 对于图片背景模式，背景会循环；对于模糊模式，两者长度相同
        return f"[bg_final][fg_scaled]overlay=x={x_pos}:y={y_pos}:eof_action=repeat[out]"
    
    def build_extract_frame_command(
        self,
        input_video: str,
        timestamp: float,
        output_path: str
    ) -> List[str]:
        """
        构建抽帧命令
        
        Args:
            input_video: 输入视频路径
            timestamp: 时间戳(秒)
            output_path: 输出图片路径
            
        Returns:
            FFmpeg命令列表
        """
        ffmpeg = get_ffmpeg_path()
        return [
            ffmpeg,
            "-hide_banner",
            "-y",
            "-ss", str(timestamp),
            "-i", input_video,
            "-vframes", "1",
            "-q:v", "2",
            output_path
        ]


# 模块测试
if __name__ == "__main__":
    commander = FFmpegCommander()
    
    # 检查FFmpeg
    print(f"FFmpeg可用: {commander.check_ffmpeg_available()}")
    print(f"硬件加速支持: {commander.check_hardware_accel()}")
    
    # 测试命令构建
    params = ProcessingParams(
        background_mode=BackgroundMode.BLUR,
        blur_sigma=20,
        brightness=80,
        scale_factor=0.8
    )
    
    cmd = commander.build_command(
        "test_input.mp4",
        "test_output.mp4",
        params
    )
    
    print("\n生成的命令:")
    print(" ".join(cmd))

