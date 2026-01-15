"""
主窗口
"""

from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel, QHBoxLayout, QPushButton
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QIcon, QPixmap

from ui.styles import DARK_THEME
from ui.audio_merge_tab import AudioMergeTab
from ui.file_extract_tab import FileExtractTab
from ui.video_process_tab import VideoProcessTab
from ui.audio_extract_tab import AudioExtractTab
from ui.gif_converter_tab import GifConverterTab
from ui.universal_compress_tab import UniversalCompressTab
from ui.help_dialog import HelpDialog
from core.resource_utils import get_resource_path


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self._init_ui()
    
    def _init_ui(self):
        """初始化界面"""
        self.setWindowTitle("多功能媒体工具")
        self.setWindowIcon(QIcon(get_resource_path("logo.ico")))
        self.setMinimumSize(1000, 800)
        self.resize(1100, 850)
        
        # 应用深色主题 (处理资源路径)
        theme_css = DARK_THEME.replace("resources/icons/", get_resource_path("resources/icons/").replace("\\", "/"))
        self.setStyleSheet(theme_css)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(0)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # === 标题区域 ===
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)
        
        # Logo 展示
        logo_label = QLabel()
        logo_pixmap = QPixmap(get_resource_path("logo.ico")).scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        logo_label.setPixmap(logo_pixmap)
        header_layout.addWidget(logo_label)
        
        title_label = QLabel("多功能媒体工具")
        title_label.setObjectName("titleLabel")
        
        version_label = QLabel("v1.0")
        version_label.setObjectName("subtitleLabel")
        version_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        
        header_layout.addWidget(title_label)

        # 统一帮助按钮 - 移动到标题后面
        self.help_btn = QPushButton()
        self.help_btn.setObjectName("helpButton")
        self.help_btn.setIcon(QIcon(get_resource_path("resources/icons/问.ico")))
        self.help_btn.setIconSize(QSize(20, 20)) # 缩小图标
        self.help_btn.setToolTip("查看功能使用说明")
        self.help_btn.clicked.connect(self._on_show_help)
        
        header_layout.addSpacing(10)
        header_layout.addWidget(self.help_btn)
        
        header_layout.addStretch()
        header_layout.addWidget(version_label)
        
        layout.addLayout(header_layout)
        layout.addSpacing(20)
        
        # === 标签页 ===
        self.tab_widget = QTabWidget()
        
        # 音频合并标签页
        self.audio_merge_tab = AudioMergeTab()
        self.tab_widget.addTab(self.audio_merge_tab, "🔊 音频合并")
        
        # 视频处理标签页
        self.video_process_tab = VideoProcessTab()
        self.tab_widget.addTab(self.video_process_tab, "🎬 视频处理")
        
        # 文件提取标签页
        self.file_extract_tab = FileExtractTab()
        self.tab_widget.addTab(self.file_extract_tab, "📁 文件提取")
        
        # 音轨提取标签页 (新)
        self.audio_extract_tab = AudioExtractTab()
        self.tab_widget.addTab(self.audio_extract_tab, "🎵 音轨提取")
        
        # 视频转 GIF 标签页 (新)
        self.gif_converter_tab = GifConverterTab()
        self.tab_widget.addTab(self.gif_converter_tab, "🖼️ 视频转 GIF")
        
        # 全能压缩标签页 (新)
        self.universal_compress_tab = UniversalCompressTab()
        self.tab_widget.addTab(self.universal_compress_tab, "🗃️ 全能压缩")
        
        layout.addWidget(self.tab_widget)

    def _on_show_help(self):
        """打开全局帮助对话框"""
        current_index = self.tab_widget.currentIndex()
        dlg = HelpDialog(initial_index=current_index, parent=self)
        dlg.exec()
