from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QWidget, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QColor, QIcon
import os

from core.video_processor import VideoInfo, format_file_size, format_duration
from core.resource_utils import get_resource_path

# 卡片尺寸常量 (极简版)
CARD_WIDTH = 190
THUMB_HEIGHT = 107
FOOTER_HEIGHT = 56
CARD_HEIGHT = THUMB_HEIGHT + FOOTER_HEIGHT

class VideoGridItem(QFrame):
    """视频网格卡片项 - V2 最终极简版"""
    
    action_clicked = pyqtSignal(str, str)
    selection_changed = pyqtSignal(str, bool)
    
    def __init__(self, video: VideoInfo, parent=None):
        super().__init__(parent)
        self.video = video
        self._selected = False
        self.setFixedSize(CARD_WIDTH + 4, CARD_HEIGHT + 4) # 增加 4px 以容纳 2px 的全边距
        
        self.setStyleSheet("""
            VideoGridItem {
                background-color: #2b2b2b;
                border-radius: 6px;
            }
        """)
        
        self._init_ui()
        self._update_style()
        self.update_info(video)
        
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3) # 增加到 3px 确保完全不遮挡 2px 的 border
        layout.setSpacing(0)
        
        # === 缩略图区 ===
        self.thumb_container = QWidget() # 不在构造时设 parent，由 layout 管理
        self.thumb_container.setFixedHeight(THUMB_HEIGHT) # 只设高度，宽度由 layout 伸缩
        self.thumb_container.setObjectName("thumbContainer")
        self.thumb_container.setStyleSheet("""
            #thumbContainer {
                background-color: #000; 
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
        """)
        
        self.thumb_label = QLabel(self.thumb_container)
        # 不使用 resize，使用布局或在 update_info 中设置
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet("background: transparent;")
        
        # 配置标记 (左上角)
        self.config_badge = QLabel("🔧", self.thumb_container)
        self.config_badge.setGeometry(6, 6, 20, 20)
        self.config_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.config_badge.setVisible(False)
        self.config_badge.setStyleSheet("""
            background-color: rgba(255, 152, 0, 0.9);
            color: white;
            font-size: 12px;
            border-radius: 10px;
        """)
        
        # 状态标记 (右上角 - 新位置)
        self.status_badge = QLabel("", self.thumb_container)
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_badge.setVisible(False)
        # 样式在 set_status 中设置
        
        # 时长 (右下角)
        self.duration_label = QLabel("00:00", self.thumb_container)
        self.duration_label.setStyleSheet("""
            background-color: rgba(0, 0, 0, 0.7);
            color: white;
            padding: 1px 4px;
            border-radius: 3px;
            font-size: 9px;
        """)
        # 动态位置
        
        layout.addWidget(self.thumb_container)
        
        # === 信息区 ===
        self.footer = QWidget(self)
        self.footer.setFixedHeight(FOOTER_HEIGHT)
        self.footer.setStyleSheet("""
            background-color: #2b2b2b;
            border-bottom-left-radius: 6px;
            border-bottom-right-radius: 6px;
        """)
        
        footer_layout = QVBoxLayout(self.footer)
        footer_layout.setContentsMargins(8, 4, 4, 4)
        footer_layout.setSpacing(2)
        
        # 标题行
        self.title_label = QLabel("Video")
        self.title_label.setStyleSheet("color: #ddd; font-weight: bold; font-size: 11px;")
        self.title_label.setFixedHeight(16)
        
        # 第二行：分辨率 ... 按钮
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(0) # 按钮紧挨着，靠 hover 背景区分
        
        self.meta_label = QLabel("?")
        self.meta_label.setStyleSheet("color: #888; font-size: 10px;")
        
        # 究极极简按钮 (图标版)
        btn_style = """
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 4px;
                padding: 0;
                margin: 0;
                min-width: 28px;
                max-width: 28px;
                min-height: 28px;
                max-height: 28px;
            }
            QPushButton:hover {
                background: rgba(255,255,255,0.12);
            }
        """
        
        icon_dir = os.path.join("resources", "icons")
        
        self.settings_btn = QPushButton()
        self.settings_btn.setFixedSize(28, 28)
        self.settings_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.settings_btn.setIcon(QIcon(get_resource_path("resources/icons/settings.ico")))
        self.settings_btn.setIconSize(QSize(16, 16))
        self.settings_btn.setToolTip("独立配置")
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setStyleSheet(btn_style)
        
        self.remove_btn = QPushButton()
        self.remove_btn.setFixedSize(28, 28)
        self.remove_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.remove_btn.setIcon(QIcon(get_resource_path("resources/icons/delete.ico")))
        self.remove_btn.setIconSize(QSize(16, 16))
        self.remove_btn.setToolTip("移除")
        self.remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_btn.setStyleSheet(btn_style)
        
        row2.addWidget(self.meta_label)
        row2.addStretch()
        # 依靠前面的 stretch 实现右对齐，不再对按钮单独设置 Alignment，防止布局单元拉伸
        row2.addWidget(self.settings_btn)
        row2.addWidget(self.remove_btn)
        
        footer_layout.addWidget(self.title_label)
        footer_layout.addLayout(row2)
        
        layout.addWidget(self.footer)

        self.settings_btn.clicked.connect(lambda: self.action_clicked.emit(self.video.path, 'settings'))
        self.remove_btn.clicked.connect(lambda: self.action_clicked.emit(self.video.path, 'remove'))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_selected(not self._selected)
            self.selection_changed.emit(self.video.path, self._selected)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool):
        self._selected = selected
        self.video.selected = selected
        self._update_style()
        self.update() # 调用标准的 QWidget.update()
        
    def is_selected(self):
        return self._selected

    def update_info(self, video: VideoInfo):
        self.video = video
        self._selected = getattr(video, 'selected', False)
        
        name = video.name
        if len(name) > 18:
            name = name[:16] + "..."
        self.title_label.setText(name)
        self.title_label.setToolTip(video.name)
        
        self.duration_label.setText(format_duration(video.duration))
        self.duration_label.adjustSize()
        self.duration_label.move(CARD_WIDTH - self.duration_label.width() - 4, THUMB_HEIGHT - self.duration_label.height() - 4)
        
        res = f"{video.width}x{video.height}" if video.width else "?"
        self.meta_label.setText(res) 
        
        self.config_badge.setVisible(bool(video.config))

        if video.thumbnail_path and video.thumbnail_path != "loading":
            pixmap = QPixmap(video.thumbnail_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(CARD_WIDTH, THUMB_HEIGHT,
                                       Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                self.thumb_label.setPixmap(scaled)
            else:
                self.thumb_label.setText("No Image")
        elif video.thumbnail_path == "loading":
            self.thumb_label.setText("...")
            self.thumb_label.setStyleSheet("color:#555; background: transparent;")
        else:
            self.thumb_label.setText("")
            
        self.set_status(video.status, video.progress)
        self._update_style()

    def set_status(self, status, progress=0):
        # 状态显示在右上角 Badge，不再挤占底部空间
        if status == 'pending':
            self.status_badge.setVisible(False)
        elif status == 'processing':
            self.status_badge.setVisible(True)
            self.status_badge.setText(f"{progress}%")
            self.status_badge.setStyleSheet("""
                background-color: rgba(33, 150, 243, 0.9);
                color: white;
                font-size: 10px;
                padding: 2px 4px;
                border-radius: 4px;
            """)
            self.status_badge.adjustSize()
            self.status_badge.move(CARD_WIDTH - self.status_badge.width() - 6, 6)
        elif status == 'completed':
            self.status_badge.setVisible(True)
            self.status_badge.setText("✓")
            self.status_badge.setStyleSheet("""
                background-color: rgba(76, 175, 80, 0.9);
                color: white;
                font-size: 11px;
                padding: 2px 4px;
                border-radius: 4px;
            """)
            self.status_badge.adjustSize()
            self.status_badge.move(CARD_WIDTH - self.status_badge.width() - 6, 6)
        elif status == 'failed':
            self.status_badge.setVisible(True)
            self.status_badge.setText("!")
            self.status_badge.setStyleSheet("""
                background-color: rgba(244, 67, 54, 0.9);
                color: white;
                font-size: 11px;
                padding: 2px 6px;
                border-radius: 4px;
            """)
            self.status_badge.adjustSize()
            self.status_badge.move(CARD_WIDTH - self.status_badge.width() - 6, 6)
        else:
            self.status_badge.setVisible(False)

    def _update_style(self):
        if self._selected:
            self.setStyleSheet("""
                VideoGridItem {
                    background-color: #2b2b2b;
                    border-radius: 6px;
                    border: 2px solid #2196F3;
                }
            """)
        else:
            self.setStyleSheet("""
                VideoGridItem {
                    background-color: #2b2b2b;
                    border-radius: 6px;
                    border: 2px solid transparent; 
                }
                VideoGridItem:hover {
                    background-color: #323232;
                    border: 2px solid rgba(255,255,255,0.2);
                }
            """)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 确保 thumb_label 填满容器
        self.thumb_label.resize(self.thumb_container.size())
        # 重新定位时长
        self.duration_label.move(self.thumb_container.width() - self.duration_label.width() - 4, 
                                 self.thumb_container.height() - self.duration_label.height() - 4)
