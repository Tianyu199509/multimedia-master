"""
音频合并功能页面
"""

import os
from typing import List, Dict
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QListWidget, QListWidgetItem, QProgressBar,
    QFileDialog, QMessageBox, QGroupBox, QSizePolicy, QScrollArea, QFrame, QCheckBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon, QPixmap

from core.audio_merger import (
    AudioMerger, scan_audio_files, format_file_size, 
    OUTPUT_FORMATS, SUPPORTED_AUDIO_FORMATS
)

# 用于预览播放
import subprocess
import sys


class AudioMergeTab(QWidget):
    """音频合并标签页"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.audio_files: List[Dict] = []
        self.merger = AudioMerger(self)
        self.source_folder = ""
        self.output_dir = ""  # Explicitly initialize to avoid attribute errors
        
        self._init_ui()
        self._connect_signals()
    
    def _init_ui(self):
        """初始化界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background-color: transparent; }")
        
        content_widget = QWidget()
        content_widget.setObjectName("scrollContent") # Match style.py
        scroll.setWidget(content_widget)
        
        layout = QVBoxLayout(content_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)

        layout.setContentsMargins(20, 20, 20, 20)
        
        # === 源文件夹选择 ===
        source_group = QGroupBox("选择音频文件夹")
        source_layout = QHBoxLayout(source_group)
        
        self.source_path_edit = QLineEdit()
        self.source_path_edit.setPlaceholderText("点击右侧按钮选择包含音频文件的文件夹...")
        self.source_path_edit.setReadOnly(True)
        
        self.browse_source_btn = QPushButton("浏览...")
        self.browse_source_btn.setFixedWidth(100)
        
        source_layout.addWidget(self.source_path_edit)
        source_layout.addWidget(self.browse_source_btn)
        
        layout.addWidget(source_group)
        
        # === 音频文件列表 ===
        list_group = QGroupBox("找到的音频文件")
        list_layout = QVBoxLayout(list_group)
        
        self.file_list = QListWidget()
        self.file_list.setMinimumHeight(200)
        
        self.file_count_label = QLabel("请先选择文件夹")
        self.file_count_label.setObjectName("subtitleLabel")
        
        list_layout.addWidget(self.file_list)
        list_layout.addWidget(self.file_count_label)
        
        layout.addWidget(list_group)
        
        # === 输出设置 ===
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)
        
        # 格式和质量选择行
        format_row = QHBoxLayout()
        
        format_label = QLabel("输出格式:")
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(OUTPUT_FORMATS.keys()))
        
        quality_label = QLabel("编码质量:")
        self.quality_combo = QComboBox()
        self._update_quality_options()
        
        format_row.addWidget(format_label)
        format_row.addWidget(self.format_combo)
        format_row.addSpacing(30)
        format_row.addWidget(quality_label)
        format_row.addWidget(self.quality_combo)
        format_row.addStretch()
        
        output_layout.addLayout(format_row)
        
        # 淡入淡出选项
        fade_row = QHBoxLayout()
        self.fade_check = QCheckBox("启用淡入淡出 (交叉淡化)")
        self.fade_check.setToolTip("在音频片段之间添加平滑过渡效果")
        fade_row.addWidget(self.fade_check)
        fade_row.addStretch()
        output_layout.addLayout(fade_row)
        
        # 输出文件名行
        filename_row = QHBoxLayout()
        
        filename_label = QLabel("输出文件名:")
        self.output_name_edit = QLineEdit()
        self.output_name_edit.setPlaceholderText("merged_audio")
        self.output_name_edit.setText("merged_audio")
        
        self.browse_output_btn = QPushButton("保存位置...")
        self.browse_output_btn.setFixedWidth(100)
        
        self.output_path_label = QLabel("")
        self.output_path_label.setObjectName("subtitleLabel")
        self.output_path_label.setWordWrap(True)
        
        filename_row.addWidget(filename_label)
        filename_row.addWidget(self.output_name_edit, 1)
        filename_row.addWidget(self.browse_output_btn)
        
        output_layout.addLayout(filename_row)
        output_layout.addWidget(self.output_path_label)
        
        layout.addWidget(output_group)
        
        # === GPU状态 ===
        self.gpu_label = QLabel("")
        self.gpu_label.setObjectName("subtitleLabel")
        self.gpu_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.gpu_label)
        
        layout.addStretch() # 内容区底部填充
        
        main_layout.addWidget(scroll)

        # === 底部操作栏 (固定在底部) ===
        bottom_bar = QWidget()
        bottom_bar.setObjectName("bottomBar")
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(20, 10, 20, 10)
        
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #888;")
        
        # 进度条 (移到底部栏上方一点 或者 集成在底部栏)
        # 这里为了保持一致，我们把进度条放在底部栏的上方 (通过VBox) 或者是底部栏内部
        # 参照VideoTab: 进度条在底部栏内
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(300) # 限制宽度

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.setObjectName("dangerButton")
        
        self.start_btn = QPushButton("开始合并")
        self.start_btn.setFixedSize(120, 40)
        self.start_btn.setObjectName("primaryButton")
        # 始终开启，点击时进行条件检查并提示
        self.start_btn.setEnabled(True) 
        
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addWidget(self.progress_bar)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.cancel_btn)
        bottom_layout.addWidget(self.start_btn)
        
        # 预览播放按钮 (初始隐藏)
        self.play_btn = QPushButton("▶ 播放预览")
        self.play_btn.setFixedSize(100, 40)
        self.play_btn.setVisible(False)
        self.play_btn.setToolTip("使用系统默认播放器打开合并后的音频")
        bottom_layout.addWidget(self.play_btn)
        
        self.last_output_path = None  # 记录最后一次输出
        
        main_layout.addWidget(bottom_bar)
    
    def _connect_signals(self):
        """连接信号"""
        self.browse_source_btn.clicked.connect(self._on_browse_source)
        self.browse_output_btn.clicked.connect(self._on_browse_output)
        self.format_combo.currentTextChanged.connect(self._update_quality_options)
        self.start_btn.clicked.connect(self._on_start_merge)
        self.cancel_btn.clicked.connect(self._on_cancel)
        
        # 合并器信号
        self.merger.progress_updated.connect(self._on_progress_updated)
        self.merger.merge_completed.connect(self._on_merge_completed)
        self.merger.merge_failed.connect(self._on_merge_failed)
        self.merger.gpu_detected.connect(self._on_gpu_detected)
        
        # 预览播放
        self.play_btn.clicked.connect(self._on_play_preview)

    
    def _on_gpu_detected(self, gpu_status: str):
        """显示GPU检测结果"""
        self.gpu_label.setText(gpu_status)
    
    def _update_quality_options(self):
        """更新质量选项"""
        format_name = self.format_combo.currentText()
        if format_name in OUTPUT_FORMATS:
            self.quality_combo.clear()
            qualities = list(OUTPUT_FORMATS[format_name]['qualities'].keys())
            self.quality_combo.addItems(qualities)
    
    def _on_browse_source(self):
        """选择源文件夹"""
        folder = QFileDialog.getExistingDirectory(
            self, "选择包含音频文件的文件夹", 
            self.source_folder or os.path.join(os.path.expanduser("~"), "Desktop")
        )
        
        if folder:
            self.source_folder = folder
            self.source_path_edit.setText(folder)
            self._scan_audio_files()
            
            # 默认输出目录设为源目录
            if not self.output_dir:
                self.output_dir = folder
                self._update_output_path_label()
    
    def _on_browse_output(self):
        """选择输出位置"""
        folder = QFileDialog.getExistingDirectory(
            self, "选择输出文件保存位置",
            self.output_dir or self.source_folder or os.path.join(os.path.expanduser("~"), "Desktop")
        )
        
        if folder:
            self.output_dir = folder
            self._update_output_path_label()
    
    def _update_output_path_label(self):
        """更新输出路径显示"""
        if self.output_dir:
            format_name = self.format_combo.currentText()
            ext = OUTPUT_FORMATS[format_name]['extension']
            filename = self.output_name_edit.text() or "merged_audio"
            full_path = os.path.join(self.output_dir, filename + ext)
            self.output_path_label.setText(f"保存至: {full_path}")
    
    def _scan_audio_files(self):
        """扫描音频文件"""
        self.file_list.clear()
        self.audio_files = scan_audio_files(self.source_folder)
        
        if not self.audio_files:
            self.file_count_label.setText("未找到支持的音频文件")
            return
        
        # 添加到列表
        total_size = 0
        for audio in self.audio_files:
            item_text = f"{audio['name']}  |  {audio['format']}  |  {format_file_size(audio['size'])}"
            item = QListWidgetItem(item_text)
            self.file_list.addItem(item)
            total_size += audio['size']
        
        self.file_count_label.setText(
            f"共 {len(self.audio_files)} 个文件，总大小: {format_file_size(total_size)}"
        )
    
    def _on_start_merge(self):
        """开始合并"""
        if not self.source_folder:
            QMessageBox.information(self, "提示", "请先选择包含音频文件的文件夹")
            return
            
        if not self.audio_files:
            QMessageBox.information(self, "提示", "该文件夹内未找到支持的音频文件\n目前支持: " + ", ".join(SUPPORTED_AUDIO_FORMATS))
            return
        
        if not self.output_dir:
            self.output_dir = self.source_folder
        
        # 构建输出路径
        format_name = self.format_combo.currentText()
        ext = OUTPUT_FORMATS[format_name]['extension']
        filename = self.output_name_edit.text() or "merged_audio"
        output_path = os.path.join(self.output_dir, filename + ext)
        
        # 检查是否覆盖
        if os.path.exists(output_path):
            reply = QMessageBox.question(
                self, "确认覆盖",
                f"文件 {filename}{ext} 已存在，是否覆盖？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        # 配置并启动合并
        audio_paths = [f['path'] for f in self.audio_files]
        quality = self.quality_combo.currentText()
        
        self.merger.setup(audio_paths, output_path, format_name, quality)
        
        # 更新UI状态
        self._set_processing_state(True)
        self.merger.start()
    
    def _on_cancel(self):
        """取消合并"""
        self.merger.cancel()
        self._set_processing_state(False)
        self.status_label.setText("已取消")
        self.progress_bar.setValue(0)
    
    def _set_processing_state(self, processing: bool):
        """设置处理状态"""
        self.start_btn.setVisible(not processing)
        self.cancel_btn.setVisible(processing)
        self.progress_bar.setVisible(processing)
        self.browse_source_btn.setEnabled(not processing)
        self.browse_output_btn.setEnabled(not processing)
        self.format_combo.setEnabled(not processing)
        self.quality_combo.setEnabled(not processing)
        self.output_name_edit.setEnabled(not processing)
    
    def _on_progress_updated(self, progress: int, status: str):
        """进度更新"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(status)
    
    def _on_merge_completed(self, output_path: str):
        """合并完成"""
        self._set_processing_state(False)
        self.progress_bar.setValue(100)
        self.status_label.setText(f"合并完成: {os.path.basename(output_path)}")
        
        QMessageBox.information(
            self, "完成",
            f"音频合并成功！\n\n保存至: {output_path}"
        )
        
        # 显示播放按钮
        self.last_output_path = output_path
        self.play_btn.setVisible(True)
    
    def _on_play_preview(self):
        """使用系统默认播放器打开音频"""
        if self.last_output_path and os.path.exists(self.last_output_path):
            os.startfile(self.last_output_path)
    
    def _on_merge_failed(self, error: str):
        """合并失败"""
        self._set_processing_state(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("合并失败")
        
        QMessageBox.critical(self, "错误", error)
