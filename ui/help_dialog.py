"""
重构后的统一帮助说明对话框
使用 QListWidget + QStackedWidget 实现侧边导航，彻底解决文字旋转问题，并优化间距。
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QWidget, QScrollArea, QFrame, QListWidget, QStackedWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap
from core.resource_utils import get_resource_path


class HelpDialog(QDialog):
    """侧边导航式帮助说明对话框"""
    
    def __init__(self, initial_index=0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("功能使用指南")
        self.setMinimumSize(850, 550)
        self.setObjectName("helpDialog")
        
        self.setStyleSheet("""
            QDialog { background-color: #1a1a1a; }
        """)
        
        self._init_ui(initial_index)
        
    def _init_ui(self, initial_index):
        # 主布局
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # --- 左侧导航栏 ---
        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(180)
        self.nav_list.setFrameShape(QFrame.Shape.NoFrame)
        self.nav_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nav_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # 优化导航样式：去掉文字旋转，减小间距
        self.nav_list.setStyleSheet("""
            QListWidget {
                background-color: #222;
                border-right: 1px solid #333;
                padding-top: 10px;
            }
            QListWidget::item {
                color: #888;
                padding: 12px 20px;
                border-left: 3px solid transparent;
                margin-bottom: 2px;
            }
            QListWidget::item:selected {
                background-color: #2a2a2a;
                color: #0078d4;
                border-left: 3px solid #0078d4;
                font-weight: bold;
            }
            QListWidget::item:hover:!selected {
                background-color: #2d2d2d;
                color: #aaa;
            }
        """)
        
        # --- 右侧内容区域 ---
        self.content_stack = QStackedWidget()
        self.content_stack.setStyleSheet("background-color: #1a1a1a;")
        
        # 定义帮助数据
        help_data = [
            ("🔊 音频合并", (
                "<h2 style='color:#0078d4; margin-bottom: 10px;'>音频合并功能说明</h2>"
                "1. <b>添加文件</b>：选择包含音频的文件夹后，程序会自动扫描支持的格式。<br><br>"
                "2. <b>调整顺序</b>：在列表中可以通过鼠标拖拽来调整各个音轨的合并先后顺序。<br><br>"
                "3. <b>选项设置</b>：支持设置淡入淡出效果，让多条音频之间的衔接更加平滑。<br><br>"
                "4. <b>导出格式</b>：支持合并为 MP3, WAV, FLAC, AAC 等主流音频格式。"
            )),
            ("🎬 视频批处理", (
                "<h2 style='color:#0078d4; margin-bottom: 10px;'>视频批处理功能说明</h2>"
                "1. <b>批量处理</b>：支持同时添加多个视频文件或整个目录，提供统一配置或独立配置选项。<br><br>"
                "2. <b>参数调整</b>：可自由设置 CRF 压缩率、目标分辨率及输出格式（如 MP4, MKV）。<br><br>"
                "3. <b>高级功能</b>：支持画面 90/180/270 度旋转、水平/垂直镜像、黑白灰度转换及静音处理。<br><br>"
                "4. <b>性能优化</b>：自动检测并利用 NVIDIA GPU (NVENC) 硬件加速，大幅提升处理速度。"
            )),
            ("📁 文件提取", (
                "<h2 style='color:#0078d4; margin-bottom: 10px;'>文件提取功能说明</h2>"
                "1. <b>智能分类</b>：根据文件后缀自动归类。选择源文件夹后，程序会统计所有文件类型及数量。<br><br>"
                "2. <b>提取模式</b>：<br>"
                "   - 「分类提取」：将选中的文件类型分别放入对应的文件夹中（如 .mp4 放入 mp4/ 目录）。<br>"
                "   - 「提取所有」：不进行分类，将所有选中的文件提取到目标根目录。<br><br>"
                "3. <b>选项说明</b>：<br>"
                "   - 「按目录名存放」：提取的同时，在目标路径保留源文件的直接父级文件夹名作为前缀。<br>"
                "   - 「排除子目录」：仅扫描当前层级文件，不递归子文件夹。"
            )),
            ("🎵 音轨提取", (
                "<h2 style='color:#0078d4; margin-bottom: 10px;'>音轨提取功能说明</h2>"
                "1. <b>功能选择</b>：支持从视频中「提取音轨」或生成「无声视频」。<br><br>"
                "2. <b>提取音轨</b>：支持将视频中的音频轨道提取并转换为 MP3, AAC, WAV, FLAC 等格式。<br><br>"
                "3. <b>静音视频</b>：删除视频中的所有音频流，保留原始内容并输出为无声视频。<br><br>"
                "4. <b>批量模式</b>：支持同时添加多个视频文件，一键执行队列处理。"
            )),
            ("🎞️ 视频转动图", (
                "<h2 style='color:#0078d4; margin-bottom: 10px;'>视频转动图功能说明</h2>"
                "1. <b>范围裁剪</b>：支持设置起始时间（秒）和持续时间，仅转换视频的精彩片段。<br><br>"
                "2. <b>参数优化</b>：可调节动图宽度、帧率（FPS）及循环次数（0 为无限循环）。<br><br>"
                "3. <b>格式支持</b>：支持输出标准的 GIF 格式或体积更小的 WebP 动态图格式。<br><br>"
                "4. <b>调色板优化</b>：内置调色板生成算法，显著减少 GIF 的色彩损失和噪点。"
            )),
            ("🗃️ 全能压缩", (
                "<h2 style='color:#0078d4; margin-bottom: 10px;'>全能压缩功能说明</h2>"
                "1. <b>智能识别</b>：一次性扫描文件夹，自动对其中的图片、视频、音频和 GIF 进行分类。<br><br>"
                "2. <b>专项配置</b>：针对不同格式提供最解方案（如：图片采用 Pillow 智能缩放、视频采用 H.264 编码）。<br><br>"
                "3. <b>实时预估</b>：调整参数时，即刻计算各类型的预估文件大小及总计节省的磁盘空间。<br><br>"
                "4. <b>批量导出</b>：一键处理所有选中的媒体类型，并支持保留原文件夹结构或增加压缩后缀。"
            ))
        ]
        
        for i, (title, content) in enumerate(help_data):
            # 添加导航项
            item = QListWidgetItem(title)
            item.setSizeHint(QSize(0, 45)) # 统一高度
            self.nav_list.addItem(item)
            
            # 添加内容页
            self.content_stack.addWidget(self._create_help_page(content))
            
        # 连接导航信号
        self.nav_list.currentRowChanged.connect(self.content_stack.setCurrentIndex)
        
        # 设置初始页
        index = min(initial_index, self.nav_list.count() - 1)
        self.nav_list.setCurrentRow(index)
        self.content_stack.setCurrentIndex(index)
        
        main_layout.addWidget(self.nav_list)
        main_layout.addWidget(self.content_stack)
        
    def _create_help_page(self, text):
        """创建一个带滚动条的内容详情页"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: transparent;")
        
        container = QWidget()
        container.setStyleSheet("background-color: transparent;")
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(40, 35, 40, 35)
        
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet("""
            font-size: 14px; 
            color: #ccc; 
            line-height: 1.8; 
            background: transparent;
        """)
        label.setTextFormat(Qt.TextFormat.RichText)
        
        container_layout.addWidget(label)
        container_layout.addStretch()
        
        scroll.setWidget(container)
        return scroll
