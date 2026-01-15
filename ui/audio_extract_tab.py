"""
音轨提取界面
从视频中提取音轨或导出静音视频
"""

import os
from typing import List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QCheckBox, QProgressBar, QFileDialog, 
    QMessageBox, QGroupBox, QScrollArea, QFrame, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap

from core.audio_extractor import AudioExtractor, scan_video_files, AUDIO_OUTPUT_FORMATS


class AudioExtractTab(QWidget):
    """音轨提取标签页"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.extractor = AudioExtractor(self)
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

        
        # === 源文件夹选择 ===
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
        self.file_list.setMaximumHeight(150)
        self.file_list.setStyleSheet("QListWidget { background-color: #1a1a1a; }")
        source_layout.addWidget(self.file_list)
        
        self.file_count_label = QLabel("未选择文件")
        self.file_count_label.setStyleSheet("color: #888;")
        source_layout.addWidget(self.file_count_label)
        
        layout.addWidget(source_group)
        
        # === 提取模式 ===
        mode_group = QGroupBox("提取模式")
        mode_layout = QVBoxLayout(mode_group)
        
        self.extract_audio_radio = QCheckBox("提取音轨 (从视频中分离音频)")
        self.extract_audio_radio.setChecked(True)
        self.mute_video_radio = QCheckBox("静音视频 (移除音轨，保留画面)")
        
        mode_layout.addWidget(self.extract_audio_radio)
        mode_layout.addWidget(self.mute_video_radio)
        
        # 音频格式选择 (仅提取音轨时可用)
        format_row = QHBoxLayout()
        format_row.addWidget(QLabel("音频格式:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(AUDIO_OUTPUT_FORMATS.keys()))
        self.format_combo.setFixedWidth(160)
        format_row.addWidget(self.format_combo)
        format_row.addStretch()
        mode_layout.addLayout(format_row)
        
        layout.addWidget(mode_group)
        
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
        
        self.start_btn = QPushButton("开始提取")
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
        
        self.extract_audio_radio.toggled.connect(self._on_mode_changed)
        self.mute_video_radio.toggled.connect(self._on_mode_changed)
        
        self.start_btn.clicked.connect(self._on_start)
        self.cancel_btn.clicked.connect(self._on_cancel)

        
        self.extractor.progress_updated.connect(self._on_progress)
        self.extractor.video_completed.connect(self._on_video_completed)
        self.extractor.video_failed.connect(self._on_video_failed)
        self.extractor.all_completed.connect(self._on_all_completed)
    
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
    
    def _on_mode_changed(self):
        # 互斥处理
        if self.sender() == self.extract_audio_radio and self.extract_audio_radio.isChecked():
            self.mute_video_radio.setChecked(False)
            self.format_combo.setEnabled(True)
        elif self.sender() == self.mute_video_radio and self.mute_video_radio.isChecked():
            self.extract_audio_radio.setChecked(False)
            self.format_combo.setEnabled(False)
    
    def _on_start(self):
        if not self.video_files:
            QMessageBox.information(self, "提示", "请先添加视频文件")
            return
        if not self.output_folder:
            QMessageBox.information(self, "提示", "请选择保存位置")
            return
        
        extract_audio = self.extract_audio_radio.isChecked()
        output_format = self.format_combo.currentText()
        
        self.extractor.setup(self.video_files, self.output_folder, output_format, extract_audio)
        self._set_processing_state(True)
        self.extractor.start()
    
    def _on_cancel(self):
        self.extractor.stop()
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
            self, "提取完成",
            f"音轨提取任务已结束。\n成功: {success}\n失败: {fail}\n\n是否打开输出文件夹?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if result == QMessageBox.StandardButton.Yes:
            self._on_open_output()
