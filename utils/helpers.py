"""
辅助函数模块
"""

import os
from typing import Tuple, Optional


# 支持的视频格式
SUPPORTED_VIDEO_FORMATS = {
    '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', 
    '.webm', '.m4v', '.mpeg', '.mpg', '.3gp'
}

# 支持的图片格式
SUPPORTED_IMAGE_FORMATS = {
    '.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp', '.tiff'
}


def format_time(seconds: float) -> str:
    """
    将秒数格式化为时:分:秒格式
    
    Args:
        seconds: 秒数
        
    Returns:
        格式化的时间字符串
    """
    if seconds < 0:
        return "00:00:00"
    
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_time_ms(seconds: float) -> str:
    """
    将秒数格式化为时:分:秒.毫秒格式
    
    Args:
        seconds: 秒数
        
    Returns:
        格式化的时间字符串
    """
    if seconds < 0:
        return "00:00:00.000"
    
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"


def parse_time(time_str: str) -> float:
    """
    解析时间字符串为秒数
    支持格式: HH:MM:SS, MM:SS, SS
    
    Args:
        time_str: 时间字符串
        
    Returns:
        秒数
    """
    try:
        parts = time_str.strip().split(':')
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        else:
            return float(parts[0])
    except (ValueError, IndexError):
        return 0.0


def format_size(bytes_size: int) -> str:
    """
    格式化文件大小
    
    Args:
        bytes_size: 字节数
        
    Returns:
        格式化的大小字符串
    """
    if bytes_size < 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(bytes_size)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    return f"{size:.2f} {units[unit_index]}"


def validate_video_file(file_path: str) -> Tuple[bool, str]:
    """
    验证视频文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        (是否有效, 错误信息)
    """
    if not file_path:
        return False, "未选择文件"
    
    if not os.path.exists(file_path):
        return False, "文件不存在"
    
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in SUPPORTED_VIDEO_FORMATS:
        return False, f"不支持的视频格式: {ext}"
    
    return True, ""


def validate_image_file(file_path: str) -> Tuple[bool, str]:
    """
    验证图片文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        (是否有效, 错误信息)
    """
    if not file_path:
        return False, "未选择文件"
    
    if not os.path.exists(file_path):
        return False, "文件不存在"
    
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in SUPPORTED_IMAGE_FORMATS:
        return False, f"不支持的图片格式: {ext}"
    
    return True, ""


def get_video_filter() -> str:
    """获取视频文件过滤器(用于文件选择对话框)"""
    formats = ' '.join(f'*{ext}' for ext in sorted(SUPPORTED_VIDEO_FORMATS))
    return f"视频文件 ({formats});;所有文件 (*.*)"


def get_image_filter() -> str:
    """获取图片文件过滤器"""
    formats = ' '.join(f'*{ext}' for ext in sorted(SUPPORTED_IMAGE_FORMATS))
    return f"图片文件 ({formats});;所有文件 (*.*)"


def generate_output_path(input_path: str, suffix: str = "_processed") -> str:
    """
    根据输入路径生成输出路径
    
    Args:
        input_path: 输入文件路径
        suffix: 文件名后缀
        
    Returns:
        输出文件路径
    """
    dir_path = os.path.dirname(input_path)
    filename = os.path.basename(input_path)
    name, ext = os.path.splitext(filename)
    
    output_name = f"{name}{suffix}.mp4"
    output_path = os.path.join(dir_path, output_name)
    
    # 如果文件已存在，添加序号
    counter = 1
    while os.path.exists(output_path):
        output_name = f"{name}{suffix}_{counter}.mp4"
        output_path = os.path.join(dir_path, output_name)
        counter += 1
    
    return output_path


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """
    将16进制颜色转换为RGB
    
    Args:
        hex_color: 16进制颜色 (如 #FF0000 或 FF0000)
        
    Returns:
        (R, G, B) 元组
    """
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """
    将RGB转换为16进制颜色
    
    Args:
        r: 红色分量 (0-255)
        g: 绿色分量 (0-255)
        b: 蓝色分量 (0-255)
        
    Returns:
        16进制颜色字符串
    """
    return f"#{r:02x}{g:02x}{b:02x}"


def clamp(value: float, min_val: float, max_val: float) -> float:
    """
    限制数值在指定范围内
    
    Args:
        value: 输入值
        min_val: 最小值
        max_val: 最大值
        
    Returns:
        限制后的值
    """
    return max(min_val, min(value, max_val))

