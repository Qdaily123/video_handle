"""
视频处理工具 - 主入口
将竖屏视频转换为横屏(1920x1080)格式

功能特性:
- 支持四种背景模式: 模糊、抽帧、纯色、自选图片
- 明度调节
- 前景缩放和位置调整
- 实时预览
- 硬件加速支持

使用方法:
    python main.py

Author: Video Processing Tool Team
Version: 1.0.0
"""

import sys
import os

# 确保可以导入本地模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ui.main_window import MainWindow


def main():
    """主函数"""
    # 高DPI支持
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("视频处理工具")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("VideoTool")
    
    # 设置默认字体
    font = QFont("Microsoft YaHei UI", 10)
    app.setFont(font)
    
    # 创建并显示主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

