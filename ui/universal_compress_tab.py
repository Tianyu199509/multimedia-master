"""
全能压缩界面
支持图片、视频、GIF 的智能压缩
"""

import os
from typing import List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QSpinBox, QSlider, QCheckBox, QProgressBar, 
    QFileDialog, QMessageBox, QGroupBox, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap

from core.universal_compressor import (
    UniversalCompressor, CompressionConfig, FileInfo,
    scan_files, estimate_compressed_size, format_size,
    IMAGE_FORMATS, VIDEO_FORMATS, GIF_FORMATS, AUDIO_FORMATS
)


class UniversalCompressTab(QWidget):
    """全能压缩标签页"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.compressor = UniversalCompressor(self)
        self.source_folder = ""
        self.output_folder = ""
        self.files: List[FileInfo] = []
        self.last_errors = []
        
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
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        
        # === 来源选择 ===
        source_group = QGroupBox("选择来源")
        source_layout = QVBoxLayout(source_group)
        
        btn_row = QHBoxLayout()
        self.browse_folder_btn = QPushButton("选择文件夹...")
        self.browse_folder_btn.setFixedSize(120, 36)
        self.add_files_btn = QPushButton("添加文件...")
        self.add_files_btn.setFixedSize(120, 36)
        self.clear_btn = QPushButton("清空")
        self.clear_btn.setFixedSize(80, 36)
        self.source_path_label = QLabel("")
        self.source_path_label.setStyleSheet("color: #888;")
        
        btn_row.addWidget(self.browse_folder_btn)
        btn_row.addWidget(self.add_files_btn)
        btn_row.addWidget(self.clear_btn)
        btn_row.addWidget(self.source_path_label, 1)
        source_layout.addLayout(btn_row)
        
        self.recursive_check = QCheckBox("递归扫描子文件夹")
        self.recursive_check.setChecked(True)
        source_layout.addWidget(self.recursive_check)
        
        # 文件统计 + 类型选择 (合并在一行)
        type_row = QHBoxLayout()
        self.stats_total_label = QLabel("未选择文件")
        self.stats_total_label.setStyleSheet("color: #888;")
        type_row.addWidget(self.stats_total_label)
        type_row.addSpacing(15)
        
        self.compress_image_check = QCheckBox("🖼️ 图片 0")
        self.compress_image_check.setChecked(True)
        self.compress_image_check.hide()
        
        self.compress_video_check = QCheckBox("📹 视频 0")
        self.compress_video_check.setChecked(True)
        self.compress_video_check.hide()
        
        self.compress_gif_check = QCheckBox("🎞️ GIF 0")
        self.compress_gif_check.setChecked(True)
        self.compress_gif_check.hide()
        
        self.compress_audio_check = QCheckBox("🎵 音频 0")
        self.compress_audio_check.setChecked(True)
        self.compress_audio_check.hide()
        
        type_row.addWidget(self.compress_image_check)
        type_row.addWidget(self.compress_video_check)
        type_row.addWidget(self.compress_gif_check)
        type_row.addWidget(self.compress_audio_check)
        type_row.addStretch()
        source_layout.addLayout(type_row)
        
        # 预估大小
        self.estimate_label = QLabel("")
        self.estimate_label.setStyleSheet("color: #4CAF50;")
        self.estimate_label.setWordWrap(True)
        source_layout.addWidget(self.estimate_label)
        
        layout.addWidget(source_group)
        
        # === 图片压缩设置 ===
        self.image_group = QGroupBox("🖼️ 图片压缩设置")
        image_layout = QVBoxLayout(self.image_group)
        
        img_row1 = QHBoxLayout()
        img_row1.addWidget(QLabel("质量:"))
        self.image_quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.image_quality_slider.setRange(10, 100)
        self.image_quality_slider.setValue(80)
        self.image_quality_slider.setFixedWidth(150)
        self.image_quality_label = QLabel("80%")
        img_row1.addWidget(self.image_quality_slider)
        img_row1.addWidget(self.image_quality_label)
        img_row1.addSpacing(20)
        img_row1.addWidget(QLabel("最大宽度:"))
        self.image_max_width = QSpinBox()
        self.image_max_width.setRange(100, 7680)
        self.image_max_width.setValue(1920)
        self.image_max_width.setFixedWidth(100)
        img_row1.addWidget(self.image_max_width)
        img_row1.addWidget(QLabel("px"))
        img_row1.addStretch()
        image_layout.addLayout(img_row1)
        
        img_row2 = QHBoxLayout()
        img_row2.addWidget(QLabel("输出格式:"))
        self.image_format_combo = QComboBox()
        self.image_format_combo.addItems(["保持原格式", "WebP", "JPG"])
        self.image_format_combo.setFixedWidth(120)
        img_row2.addWidget(self.image_format_combo)
        img_row2.addStretch()
        image_layout.addLayout(img_row2)
        
        layout.addWidget(self.image_group)
        self.image_group.hide()
        
        # === 视频压缩设置 ===
        self.video_group = QGroupBox("📹 视频压缩设置")
        video_layout = QVBoxLayout(self.video_group)
        
        vid_row = QHBoxLayout()
        vid_row.addWidget(QLabel("压缩率 (CRF):"))
        self.video_crf_slider = QSlider(Qt.Orientation.Horizontal)
        self.video_crf_slider.setRange(0, 51)
        self.video_crf_slider.setValue(28)
        self.video_crf_slider.setFixedWidth(150)
        self.video_crf_label = QLabel("28 (标准)")
        vid_row.addWidget(self.video_crf_slider)
        vid_row.addWidget(self.video_crf_label)
        vid_row.addSpacing(20)
        vid_row.addWidget(QLabel("分辨率:"))
        self.video_res_combo = QComboBox()
        self.video_res_combo.addItems(["保持原始", "1080P", "720P", "480P"])
        self.video_res_combo.setFixedWidth(120)
        vid_row.addWidget(self.video_res_combo)
        vid_row.addStretch()
        video_layout.addLayout(vid_row)
        
        layout.addWidget(self.video_group)
        self.video_group.hide()
        
        # === GIF 压缩设置 ===
        self.gif_group = QGroupBox("🎞️ GIF 压缩设置")
        gif_layout = QVBoxLayout(self.gif_group)
        
        gif_row1 = QHBoxLayout()
        gif_row1.addWidget(QLabel("帧率:"))
        self.gif_fps = QSpinBox()
        self.gif_fps.setRange(5, 30)
        self.gif_fps.setValue(10)
        self.gif_fps.setFixedWidth(100)
        gif_row1.addWidget(self.gif_fps)
        gif_row1.addWidget(QLabel("FPS"))
        gif_row1.addSpacing(20)
        gif_row1.addWidget(QLabel("最大宽度:"))
        self.gif_max_width = QSpinBox()
        self.gif_max_width.setRange(100, 1920)
        self.gif_max_width.setValue(480)
        self.gif_max_width.setFixedWidth(100)
        gif_row1.addWidget(self.gif_max_width)
        gif_row1.addWidget(QLabel("px"))
        gif_row1.addSpacing(20)
        gif_row1.addWidget(QLabel("颜色数:"))
        self.gif_colors = QSpinBox()
        self.gif_colors.setRange(32, 256)
        self.gif_colors.setValue(128)
        self.gif_colors.setFixedWidth(100)
        gif_row1.addWidget(self.gif_colors)
        gif_row1.addStretch()
        gif_layout.addLayout(gif_row1)
        
        gif_row2 = QHBoxLayout()
        self.gif_to_webp_check = QCheckBox("转换为 WebP 动图 (体积更小)")
        gif_row2.addWidget(self.gif_to_webp_check)
        gif_row2.addStretch()
        gif_layout.addLayout(gif_row2)
        
        layout.addWidget(self.gif_group)
        self.gif_group.hide()
        
        # === 音频压缩设置 ===
        self.audio_group = QGroupBox("🎵 音频压缩设置")
        audio_layout = QVBoxLayout(self.audio_group)
        
        audio_row = QHBoxLayout()
        audio_row.addWidget(QLabel("码率:"))
        self.audio_bitrate_combo = QComboBox()
        self.audio_bitrate_combo.addItems(["64", "96", "128", "192", "256", "320"])
        self.audio_bitrate_combo.setCurrentText("128")
        self.audio_bitrate_combo.setFixedWidth(100)
        audio_row.addWidget(self.audio_bitrate_combo)
        audio_row.addWidget(QLabel("kbps"))
        
        audio_row.addSpacing(30)
        audio_row.addWidget(QLabel("输出格式:"))
        self.audio_format_combo = QComboBox()
        self.audio_format_combo.addItems(["MP3", "AAC", "保持原格式"])
        self.audio_format_combo.setFixedWidth(120)
        audio_row.addWidget(self.audio_format_combo)
        audio_row.addStretch()
        audio_layout.addLayout(audio_row)
        
        layout.addWidget(self.audio_group)
        self.audio_group.hide()
        
        # === 保存设置 ===
        output_group = QGroupBox("保存设置")
        output_layout = QVBoxLayout(output_group)
        
        out_row = QHBoxLayout()
        out_row.addWidget(QLabel("保存到:"))
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setReadOnly(True)
        self.browse_output_btn = QPushButton("浏览...")
        self.open_output_btn = QPushButton("打开")
        self.open_output_btn.setEnabled(False)
        out_row.addWidget(self.output_path_edit, 1)
        out_row.addWidget(self.browse_output_btn)
        out_row.addWidget(self.open_output_btn)
        output_layout.addLayout(out_row)
        
        self.add_suffix_check = QCheckBox("添加 _compressed 后缀")
        self.add_suffix_check.setChecked(True)
        output_layout.addWidget(self.add_suffix_check)
        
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
        
        self.start_btn = QPushButton("开始压缩")
        self.start_btn.setFixedSize(120, 40)
        self.start_btn.setObjectName("primaryButton")
        
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addWidget(self.progress_bar)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.cancel_btn)
        bottom_layout.addWidget(self.start_btn)
        
        main_layout.addWidget(bottom_bar)
        
        # 初始隐藏各类型设置
        self.image_group.setVisible(False)
        self.video_group.setVisible(False)
        self.gif_group.setVisible(False)
    
    def _connect_signals(self):
        """连接信号"""
        self.browse_folder_btn.clicked.connect(self._on_browse_folder)
        self.add_files_btn.clicked.connect(self._on_add_files)
        self.clear_btn.clicked.connect(self._on_clear)
        self.browse_output_btn.clicked.connect(self._on_browse_output)
        self.open_output_btn.clicked.connect(self._on_open_output)
        
        self.start_btn.clicked.connect(self._on_start)
        self.cancel_btn.clicked.connect(self._on_cancel)


        # 参数变化时更新预估
        self.image_quality_slider.valueChanged.connect(self._on_params_changed)
        self.video_crf_slider.valueChanged.connect(self._on_params_changed)
        self.gif_fps.valueChanged.connect(self._on_params_changed)
        self.gif_colors.valueChanged.connect(self._on_params_changed)
        self.audio_bitrate_combo.currentTextChanged.connect(self._on_params_changed)
        self.audio_format_combo.currentTextChanged.connect(self._on_params_changed)
        
        # 标签更新
        self.image_quality_slider.valueChanged.connect(
            lambda v: self.image_quality_label.setText(f"{v}%")
        )
        self.video_crf_slider.valueChanged.connect(
            lambda v: self.video_crf_label.setText(f"{v} ({'高质量' if v <= 23 else '标准' if v <= 28 else '压缩'})")
        )
        
        # 压缩器信号
        self.compressor.progress_updated.connect(self._on_progress)
        self.compressor.file_completed.connect(self._on_file_completed)
        self.compressor.file_failed.connect(self._on_file_failed)
        self.compressor.all_completed.connect(self._on_all_completed)
        
        # 类型勾选切换时显示/隐藏对应设置
        self.compress_image_check.toggled.connect(self._on_type_toggle)
        self.compress_video_check.toggled.connect(self._on_type_toggle)
        self.compress_gif_check.toggled.connect(self._on_type_toggle)
        self.compress_audio_check.toggled.connect(self._on_type_toggle)
    
    def _on_browse_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "选择文件夹",
            os.path.join(os.path.expanduser("~"), "Desktop")
        )
        if folder:
            self.source_folder = folder
            self.source_path_label.setText(folder)
            files = scan_files(folder, self.recursive_check.isChecked())
            
            if not files:
                QMessageBox.warning(self, "提示", "所选文件夹内未检测到支持的图片、视频、GIF 或音频文件")
                return
                
            self._add_files(files)
            
            if not self.output_folder:
                self.output_folder = folder
                self.output_path_edit.setText(folder)
                self.open_output_btn.setEnabled(True)
    
    def _on_add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择文件",
            os.path.join(os.path.expanduser("~"), "Desktop"),
            "媒体文件 (*.jpg *.jpeg *.png *.webp *.bmp *.mp4 *.mov *.avi *.mkv *.gif *.wav *.mp3 *.flac *.aac *.m4a *.ogg *.wma)"
        )
        if files:
            file_infos = []
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                from core.universal_compressor import get_file_type
                file_infos.append(FileInfo(
                    path=f,
                    name=os.path.basename(f),
                    size=os.path.getsize(f),
                    file_type=get_file_type(ext)
                ))
            
            if not file_infos:
                QMessageBox.warning(self, "提示", "所选文件不受支持")
                return
                
            self._add_files(file_infos)
    
    def _add_files(self, new_files: List[FileInfo]):
        existing_paths = {f.path for f in self.files}
        for f in new_files:
            if f.path not in existing_paths:
                self.files.append(f)
        self._update_stats()
    
    def _on_clear(self):
        self.files.clear()
        self._update_stats()
    
    def _update_stats(self):
        """更新统计信息"""
        image_count = sum(1 for f in self.files if f.file_type == 'image')
        video_count = sum(1 for f in self.files if f.file_type == 'video')
        gif_count = sum(1 for f in self.files if f.file_type == 'gif')
        audio_count = sum(1 for f in self.files if f.file_type == 'audio')
        
        total_size = sum(f.size for f in self.files)
        
        if self.files:
            self.stats_total_label.setText(f"共 {len(self.files)} 个文件 ({format_size(total_size)})")
            # 更新复选框文本和可见性
            self.compress_image_check.setText(f"🖼️ 图片 {image_count}")
            self.compress_image_check.setVisible(image_count > 0)
            
            self.compress_video_check.setText(f"📹 视频 {video_count}")
            self.compress_video_check.setVisible(video_count > 0)
            
            self.compress_gif_check.setText(f"🎞️ GIF {gif_count}")
            self.compress_gif_check.setVisible(gif_count > 0)
            
            self.compress_audio_check.setText(f"🎵 音频 {audio_count}")
            self.compress_audio_check.setVisible(audio_count > 0)
        else:
            self.stats_total_label.setText("未选择文件")
            self.compress_image_check.setVisible(False)
            self.compress_video_check.setVisible(False)
            self.compress_gif_check.setVisible(False)
            self.compress_audio_check.setVisible(False)
        
        self._on_type_toggle()  # 更新设置区可见性
        self._update_estimate()
    
    def _on_type_toggle(self):
        """类型勾选切换时更新设置区可见性"""
        image_count = sum(1 for f in self.files if f.file_type == 'image')
        video_count = sum(1 for f in self.files if f.file_type == 'video')
        gif_count = sum(1 for f in self.files if f.file_type == 'gif')
        audio_count = sum(1 for f in self.files if f.file_type == 'audio')
        
        self.image_group.setVisible(image_count > 0 and self.compress_image_check.isChecked())
        self.video_group.setVisible(video_count > 0 and self.compress_video_check.isChecked())
        self.gif_group.setVisible(gif_count > 0 and self.compress_gif_check.isChecked())
        self.audio_group.setVisible(audio_count > 0 and self.compress_audio_check.isChecked())
        
        self._update_estimate()
    
    def _on_params_changed(self):
        self._update_estimate()
    
    def _update_estimate(self):
        """更新预估大小"""
        if not self.files:
            self.estimate_label.setText("")
            return
        
        config = self._get_config()
        
        # 分类型统计
        estimates = []
        total_original, total_estimated = 0, 0
        
        for file_type, check, label in [
            ('image', self.compress_image_check, '图片'),
            ('video', self.compress_video_check, '视频'),
            ('gif', self.compress_gif_check, 'GIF'),
            ('audio', self.compress_audio_check, '音频')
        ]:
            if check.isChecked():
                type_files = [f for f in self.files if f.file_type == file_type]
                if type_files:
                    orig = sum(f.size for f in type_files)
                    est = sum(estimate_compressed_size(f, config) for f in type_files)
                    total_original += orig
                    total_estimated += est
                    estimates.append(f"{label}: {format_size(orig)}→{format_size(est)}")
        
        if total_original > 0:
            saved = total_original - total_estimated
            ratio = int(saved / total_original * 100)
            summary = f"总计: {format_size(total_original)} → {format_size(total_estimated)} (节省 {format_size(saved)}, {ratio}%)"
            self.estimate_label.setText(f"{' | '.join(estimates)}\n{summary}")
        else:
            self.estimate_label.setText("")
    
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
    
    def _get_config(self) -> CompressionConfig:
        return CompressionConfig(
            image_quality=self.image_quality_slider.value(),
            image_max_width=self.image_max_width.value(),
            image_output_format=self.image_format_combo.currentText(),
            video_crf=self.video_crf_slider.value(),
            video_resolution=self.video_res_combo.currentText(),
            gif_fps=self.gif_fps.value(),
            gif_max_width=self.gif_max_width.value(),
            gif_colors=self.gif_colors.value(),
            gif_to_webp=self.gif_to_webp_check.isChecked(),
            audio_bitrate=int(self.audio_bitrate_combo.currentText()),
            audio_output_format=self.audio_format_combo.currentText(),
            output_folder=self.output_folder,
            add_suffix=self.add_suffix_check.isChecked()
        )
    
    def _on_start(self):
        if not self.files:
            QMessageBox.information(self, "提示", "请先添加要压缩的文件")
            return
        if not self.output_folder:
            QMessageBox.information(self, "提示", "请选择保存位置")
            return
        
        # 根据选中的类型过滤文件
        files_to_compress = []
        for f in self.files:
            if f.file_type == 'image' and self.compress_image_check.isChecked():
                files_to_compress.append(f)
            elif f.file_type == 'video' and self.compress_video_check.isChecked():
                files_to_compress.append(f)
            elif f.file_type == 'gif' and self.compress_gif_check.isChecked():
                files_to_compress.append(f)
            elif f.file_type == 'audio' and self.compress_audio_check.isChecked():
                files_to_compress.append(f)
        
        if not files_to_compress:
            QMessageBox.information(self, "提示", "没有选中任何要压缩的文件类型")
            return
        
        self.last_errors = []
        config = self._get_config()
        self.compressor.setup(files_to_compress, config)
        self._set_processing_state(True)
        self.compressor.start()
    
    def _on_cancel(self):
        self.compressor.stop()
        self._set_processing_state(False)
        self.status_label.setText("已取消")
    
    def _set_processing_state(self, processing: bool):
        self.start_btn.setVisible(not processing)
        self.cancel_btn.setVisible(processing)
        self.progress_bar.setVisible(processing)
        self.browse_folder_btn.setEnabled(not processing)
        self.add_files_btn.setEnabled(not processing)
        self.browse_output_btn.setEnabled(not processing)
    
    def _on_progress(self, path, progress, msg):
        self.progress_bar.setValue(progress)
        self.status_label.setText(msg)
    
    def _on_file_completed(self, path, output_path, old_size, new_size):
        pass
    
    def _on_file_failed(self, path, error):
        self.last_errors.append(f"{os.path.basename(path)}: {error}")
    
    def _on_all_completed(self, success, fail, saved_bytes, total_original):
        self._set_processing_state(False)
        
        if self.last_errors:
            error_detail = "\n".join(self.last_errors[:5])
            if len(self.last_errors) > 5:
                error_detail += f"\n... 及其他 {len(self.last_errors) - 5} 个错误"
            QMessageBox.warning(
                self, "压缩完成",
                f"压缩任务已结束。\n成功: {success}\n失败: {fail}\n节省空间: {format_size(saved_bytes)}\n\n错误详情:\n{error_detail}"
            )
        else:
            ratio = int(saved_bytes / total_original * 100) if total_original > 0 else 0
            result = QMessageBox.question(
                self, "压缩完成",
                f"全部压缩成功！\n\n成功: {success}\n节省空间: {format_size(saved_bytes)} ({ratio}%)\n\n是否打开输出文件夹？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if result == QMessageBox.StandardButton.Yes:
                self._on_open_output()
        
        self.status_label.setText(f"完成! 成功: {success}, 失败: {fail}, 节省: {format_size(saved_bytes)}")
