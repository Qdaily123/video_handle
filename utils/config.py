"""
配置管理模块
"""

import os
import json
from typing import Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class Config:
    """应用配置"""
    
    # 窗口设置
    window_width: int = 1400
    window_height: int = 900
    
    # 默认参数
    default_blur_sigma: float = 20.0
    default_brightness: int = 100
    default_scale: float = 1.0
    default_quality: int = 23
    
    # 输出设置
    use_hardware_accel: bool = False
    last_output_dir: str = ""
    last_input_dir: str = ""
    
    # 预览设置
    preview_debounce_ms: int = 500
    auto_preview: bool = True
    
    # ===== 处理参数设置 (持久化) =====
    # 背景模式: blur, frame, solid, image
    background_mode: str = "blur"
    
    # 模糊设置
    blur_sigma: int = 20
    
    # 抽帧设置
    frame_time: str = "0:00"
    
    # 纯色设置
    solid_color: str = "#000000"
    
    # 自定义图片路径
    custom_image_path: str = ""
    
    # 明度设置 (0-100)
    brightness: int = 100
    
    # 前景设置
    foreground_scale: float = 1.15
    foreground_x: int = 0
    foreground_y: int = 0
    
    # 编码速度预设
    encoding_preset: str = "medium"

    # 输出分辨率
    output_width: int = 1920
    output_height: int = 1080
    
    @classmethod
    def get_config_path(cls) -> str:
        """获取配置文件路径"""
        app_data = os.environ.get('APPDATA', os.path.expanduser('~'))
        config_dir = os.path.join(app_data, 'VideoProcessingTool')
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, 'config.json')
    
    @classmethod
    def load(cls) -> 'Config':
        """加载配置"""
        config_path = cls.get_config_path()
        
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return cls(**data)
            except Exception as e:
                print(f"加载配置失败: {e}")
        
        return cls()
    
    def save(self):
        """保存配置"""
        config_path = self.get_config_path()
        
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(self), f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return getattr(self, key, default)
    
    def set(self, key: str, value: Any):
        """设置配置值"""
        if hasattr(self, key):
            setattr(self, key, value)


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置"""
    global _config
    if _config is None:
        _config = Config.load()
    return _config


def save_config():
    """保存全局配置"""
    if _config:
        _config.save()

