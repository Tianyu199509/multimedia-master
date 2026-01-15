"""
视频转 GIF 界面
将视频片段转换为高质量 GIF/WebP 动图
"""

import os
from typing import List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QProgressBar, 
    QFileDialog, QMessageBox, QGroupBox, QScrollArea, QFrame, 
    QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap

from core.gif_converter import GifConverter, scan_video_files, get_video_duration, GIF_OUTPUT_FORMATS


class GifConverterTab(QWidget):
    """视频转 GIF 标签页"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.converter = GifConverter(self)
        self.source_folder = ""
        self.output_folder = ""
        self.video_files: List[str] = []
        
        self._init_ui()
        self._connect_signals()
    
    def _init_ui(self):
        """初始化界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        content_widget = QWidget()
        content_widget.setObjectName("scrollContent")
        scroll.setWidget(content_widget)
        
        layout = QVBoxLayout(content_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)

        
        # === 源文件选择 ===
        source_group = QGroupBox("选择视频来源")
        source_layout = QVBoxLayout(source_group)
        
        source_row = QHBoxLayout()
        self.browse_folder_btn = QPushButton("选择文件夹...")
        self.browse_folder_btn.setFixedSize(120, 36)
        self.add_files_btn = QPushButton("添加文件...")
        self.add_files_btn.setFixedSize(120, 36)
        self.source_path_label = QLabel("")
        self.source_path_label.setStyleSheet("color: #888;")
        
        source_row.addWidget(self.browse_folder_btn)
        source_row.addWidget(self.add_files_btn)
        source_row.addWidget(self.source_path_label, 1)
        source_layout.addLayout(source_row)
        
        # 文件列表
        self.file_list = QListWidget()
        self.file_list.setMaximumHeight(120)
        self.file_list.setStyleSheet("QListWidget { background-color: #1a1a1a; }")
        source_layout.addWidget(self.file_list)
        
        self.file_count_label = QLabel("未选择文件")
        self.file_count_label.setStyleSheet("color: #888;")
        source_layout.addWidget(self.file_count_label)
        
        layout.addWidget(source_group)
        
        # === 转换参数 ===
        params_group = QGroupBox("转换参数")
        params_layout = QVBoxLayout(params_group)
        
        # 时间范围
        time_row = QHBoxLayout()
        time_row.addWidget(QLabel("起始时间 (秒):"))
        self.start_time_spin = QDoubleSpinBox()
        self.start_time_spin.setRange(0, 9999)
        self.start_time_spin.setValue(0)
        self.start_time_spin.setFixedWidth(100)
        time_row.addWidget(self.start_time_spin)
        
        time_row.addSpacing(20)
        time_row.addWidget(QLabel("持续时间 (秒):"))
        self.duration_spin = QDoubleSpinBox()
        self.duration_spin.setRange(0.1, 60)
        self.duration_spin.setValue(5)
        self.duration_spin.setFixedWidth(100)
        time_row.addWidget(self.duration_spin)
        time_row.addStretch()
        params_layout.addLayout(time_row)
        
        # 尺寸和帧率
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("宽度 (px):"))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(100, 1920)
        self.width_spin.setValue(480)
        self.width_spin.setFixedWidth(100)
        size_row.addWidget(self.width_spin)
        
        size_row.addSpacing(20)
        size_row.addWidget(QLabel("帧率 (FPS):"))
        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(5, 30)
        self.fps_spin.setValue(15)
        self.fps_spin.setFixedWidth(100)
        size_row.addWidget(self.fps_spin)
        size_row.addStretch()
        params_layout.addLayout(size_row)
        
        # 格式选择
        format_row = QHBoxLayout()
        format_row.addWidget(QLabel("输出格式:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(GIF_OUTPUT_FORMATS.keys()))
        self.format_combo.setFixedWidth(120)
        format_row.addWidget(self.format_combo)
        
        format_row.addSpacing(20)
        format_row.addWidget(QLabel("循环次数:"))
        self.loop_spin = QSpinBox()
        self.loop_spin.setRange(0, 100)
        self.loop_spin.setValue(0)
        self.loop_spin.setToolTip("0 = 无限循环")
        self.loop_spin.setFixedWidth(100)
        format_row.addWidget(self.loop_spin)
        format_row.addStretch()
        params_layout.addLayout(format_row)
        
        layout.addWidget(params_group)
        
        # === 输出设置 ===
        output_group = QGroupBox("保存设置")
        output_layout = QHBoxLayout(output_group)
        
        output_layout.addWidget(QLabel("保存到:"))
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setReadOnly(True)
        self.browse_output_btn = QPushButton("浏览...")
        self.open_output_btn = QPushButton("打开")
        self.open_output_btn.setEnabled(False)
        
        output_layout.addWidget(self.output_path_edit, 1)
        output_layout.addWidget(self.browse_output_btn)
        output_layout.addWidget(self.open_output_btn)
        
        layout.addWidget(output_group)
        
        layout.addStretch()
        main_layout.addWidget(scroll)
        
        # 底部栏
        bottom_bar = QWidget()
        bottom_bar.setObjectName("bottomBar")
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(20, 10, 20, 10)
        
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #888;")
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(300)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.setObjectName("dangerButton")
        
        self.start_btn = QPushButton("开始转换")
        self.start_btn.setFixedSize(120, 40)
        self.start_btn.setObjectName("primaryButton")
        
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addWidget(self.progress_bar)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.cancel_btn)
        bottom_layout.addWidget(self.start_btn)
        
        main_layout.addWidget(bottom_bar)
    
    def _connect_signals(self):
        """连接信号"""
        self.browse_folder_btn.clicked.connect(self._on_browse_folder)
        self.add_files_btn.clicked.connect(self._on_add_files)
        self.browse_output_btn.clicked.connect(self._on_browse_output)
        self.open_output_btn.clicked.connect(self._on_open_output)
        
        self.start_btn.clicked.connect(self._on_start)
        self.cancel_btn.clicked.connect(self._on_cancel)


        
        self.converter.progress_updated.connect(self._on_progress)
        self.converter.video_completed.connect(self._on_video_completed)
        self.converter.video_failed.connect(self._on_video_failed)
        self.converter.all_completed.connect(self._on_all_completed)
    
    def _on_browse_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "选择视频文件夹",
            os.path.join(os.path.expanduser("~"), "Desktop")
        )
        if folder:
            self.source_folder = folder
            self.source_path_label.setText(folder)
            videos = scan_video_files(folder)
            self._add_videos(videos)
            
            if not self.output_folder:
                self.output_folder = folder
                self.output_path_edit.setText(folder)
                self.open_output_btn.setEnabled(True)
    
    def _on_add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择视频文件",
            os.path.join(os.path.expanduser("~"), "Desktop"),
            "视频文件 (*.mp4 *.mov *.avi *.mkv *.webm *.flv)"
        )
        if files:
            self._add_videos(files)
    
    def _add_videos(self, videos: List[str]):
        for v in videos:
            if v not in self.video_files:
                self.video_files.append(v)
                item = QListWidgetItem(os.path.basename(v))
                item.setData(Qt.ItemDataRole.UserRole, v)
                self.file_list.addItem(item)
        self.file_count_label.setText(f"已选择 {len(self.video_files)} 个视频")
    
    def _on_browse_output(self):
        folder = QFileDialog.getExistingDirectory(
            self, "选择保存位置",
            self.output_folder or os.path.join(os.path.expanduser("~"), "Desktop")
        )
        if folder:
            self.output_folder = folder
            self.output_path_edit.setText(folder)
            self.open_output_btn.setEnabled(True)
    
    def _on_open_output(self):
        if self.output_folder:
            os.startfile(self.output_folder)
    
    def _on_start(self):
        if not self.video_files:
            QMessageBox.information(self, "提示", "请先添加视频文件")
            return
        if not self.output_folder:
            QMessageBox.information(self, "提示", "请选择保存位置")
            return
        
        self.converter.setup(
            videos=self.video_files,
            output_folder=self.output_folder,
            output_format=self.format_combo.currentText(),
            start_time=self.start_time_spin.value(),
            duration=self.duration_spin.value(),
            fps=self.fps_spin.value(),
            width=self.width_spin.value(),
            loop=self.loop_spin.value()
        )
        self._set_processing_state(True)
        self.converter.start()
    
    def _on_cancel(self):
        self.converter.stop()
        self._set_processing_state(False)
        self.status_label.setText("已取消")
    
    def _set_processing_state(self, processing: bool):
        self.start_btn.setVisible(not processing)
        self.cancel_btn.setVisible(processing)
        self.progress_bar.setVisible(processing)
        self.browse_folder_btn.setEnabled(not processing)
        self.add_files_btn.setEnabled(not processing)
        self.browse_output_btn.setEnabled(not processing)
    
    def _on_progress(self, video_path, progress, msg):
        self.progress_bar.setValue(progress)
        self.status_label.setText(msg)
    
    def _on_video_completed(self, video_path, output_path):
        pass
    
    def _on_video_failed(self, video_path, error):
        print(f"Failed: {video_path} - {error}")
    
    def _on_all_completed(self, success, fail):
        self._set_processing_state(False)
        self.status_label.setText(f"完成! 成功: {success}, 失败: {fail}")
        
        result = QMessageBox.question(
            self, "转换完成",
            f"GIF 转换任务已结束。\n成功: {success}\n失败: {fail}\n\n是否打开输出文件夹?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if result == QMessageBox.StandardButton.Yes:
            self._on_open_output()
