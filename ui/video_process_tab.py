"""
视频批处理功能页面
支持批量选择、独立配置、处理队列、进度显示
"""

import os
from typing import List, Dict
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QProgressBar, QFileDialog, QMessageBox, 
    QGroupBox, QCheckBox, QSlider, QSpinBox, QDoubleSpinBox, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QMutex, QWaitCondition
from PyQt6.QtGui import QIcon, QPixmap
import json

from core.video_processor import (
    VideoProcessor, VideoInfo, ProcessConfig, 
    scan_video_files, get_video_info, format_duration, format_file_size,
    get_crf_description, RESOLUTION_PRESETS, VIDEO_OUTPUT_FORMATS,
    SUPPORTED_VIDEO_FORMATS
)
from core.gpu_utils import detect_gpu, get_gpu_status_text
from ui.flow_layout import FlowLayout
from ui.video_grid_item import VideoGridItem
from ui.video_settings_dialog import VideoSettingsDialog


class VideoLoaderThread(QThread):
    """异步加载视频文件线程"""
    video_found = pyqtSignal(VideoInfo)
    finished_scan = pyqtSignal()
    
    def __init__(self, folder):
        super().__init__()
        self.folder = folder
        self._is_running = True
        
    def run(self):
        if not self.folder or not os.path.exists(self.folder):
            self.finished_scan.emit()
            return
            
        try:
            files = []
            for root, _, filenames in os.walk(self.folder):
                if not self._is_running: break
                for filename in filenames:
                    ext = os.path.splitext(filename)[1].lower()
                    if ext in SUPPORTED_VIDEO_FORMATS:
                        files.append(os.path.join(root, filename))
                        
            for f in files:
                if not self._is_running: break
                try:
                    info = get_video_info(f)
                    info.thumbnail_path = "loading"
                    self.video_found.emit(info)
                except Exception as e:
                    print(f"Error loading {f}: {e}")
        except Exception as e:
            print(f"Scan error: {e}")
        finally:
            self.finished_scan.emit()
            
    def stop(self):
        self._is_running = False
        self.wait()


class ThumbnailGeneratorThread(QThread):
    """异步生成缩略图线程"""
    thumbnail_ready = pyqtSignal(str, str) # video_path, thumb_path
    
    def __init__(self):
        super().__init__()
        self.queue = []
        self.mutex = QMutex()
        self.condition = QWaitCondition()
        self._is_running = True
        
    def add_video(self, video_path):
        self.mutex.lock()
        if video_path not in self.queue:
            self.queue.append(video_path)
            self.condition.wakeOne()
        self.mutex.unlock()
        
    def run(self):
        while self._is_running:
            self.mutex.lock()
            if not self.queue:
                self.condition.wait(self.mutex)
            if not self._is_running:
                self.mutex.unlock()
                break
            video_path = self.queue.pop(0) if self.queue else None
            self.mutex.unlock()
            
            if video_path:
                thumb_path = self._generate_thumbnail(video_path)
                if thumb_path:
                    self.thumbnail_ready.emit(video_path, thumb_path)
                    
    def _generate_thumbnail(self, video_path):
        import tempfile
        import subprocess
        try:
            temp_dir = os.path.join(tempfile.gettempdir(), "audiohebing_thumbs")
            if not os.path.exists(temp_dir):
                os.makedirs(temp_dir)
                
            thumb_name = f"{hash(video_path)}_v2.jpg"
            thumb_path = os.path.join(temp_dir, thumb_name)
            
            if os.path.exists(thumb_path):
                return thumb_path
                
            cmd = [
                'ffmpeg', '-y',
                '-ss', '00:00:01',
                '-i', video_path,
                '-vframes', '1',
                '-q:v', '2',
                '-vf', 'scale=320:-1',
                thumb_path
            ]
            
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, 
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            
            return thumb_path if os.path.exists(thumb_path) else None
        except:
            return None

    def stop(self):
        self._is_running = False
        self.mutex.lock()
        self.condition.wakeAll()
        self.mutex.unlock()
        self.wait()


class GPUBackgroundDetector(QThread):
    """后台GPU检测线程"""
    detected = pyqtSignal(str)
    
    def run(self):
        try:
            gpu_info = detect_gpu()
            status_text = get_gpu_status_text(gpu_info)
            self.detected.emit(status_text)
        except Exception as e:
            self.detected.emit(f"检测失败: {e}")


class VideoProcessTab(QWidget):
    """视频处理标签页"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.videos: List[VideoInfo] = []
        self.video_items: Dict[str, VideoGridItem] = {}
        self.processor = VideoProcessor(self)
        self.source_folder = ""
        self.output_folder = ""
        
        self.loader_thread = None
        self.thumb_thread = ThumbnailGeneratorThread()
        self.thumb_thread.thumbnail_ready.connect(self._on_thumbnail_ready)
        self.thumb_thread.start()
        
        # 启动GPU背景检测
        self.gpu_detector = GPUBackgroundDetector()
        self.gpu_detector.detected.connect(self._on_gpu_detected)
        self.gpu_detector.start()
        
        self._init_ui()
        self._connect_signals()
        self._load_saved_config()  # 加载上次配置
        self.last_errors = []  # 存储最近一次处理的错误
    
    def _get_config_path(self) -> str:
        """获取配置文件路径"""
        return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'video_config.json')
    
    def _load_saved_config(self):
        """加载保存的配置"""
        try:
            cfg_path = self._get_config_path()
            if os.path.exists(cfg_path):
                with open(cfg_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                self.crf_slider.setValue(cfg.get('crf', 23))
                self.resolution_combo.setCurrentText(cfg.get('resolution', '保持原始'))
                self.format_combo.setCurrentText(cfg.get('format', 'MP4 (H.264)'))
                self.mute_check.setChecked(cfg.get('mute', False))
                self.cover_check.setChecked(cfg.get('cover', True))
                if cfg.get('output_folder'):
                    self.output_folder = cfg['output_folder']
                    self.output_path_edit.setText(self.output_folder)
                    self.open_output_btn.setEnabled(True)
        except Exception as e:
            print(f"加载配置失败: {e}")
    
    def _save_current_config(self):
        """保存当前配置"""
        try:
            cfg = {
                'crf': self.crf_slider.value(),
                'resolution': self.resolution_combo.currentText(),
                'format': self.format_combo.currentText(),
                'mute': self.mute_check.isChecked(),
                'cover': self.cover_check.isChecked(),
                'output_folder': self.output_folder
            }
            with open(self._get_config_path(), 'w', encoding='utf-8') as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def _init_ui(self):
        """初始化界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 顶部固定栏
        top_bar = QWidget()
        top_bar.setStyleSheet("background-color: #1e1e1e; border-bottom: 1px solid #333;")
        top_layout = QVBoxLayout(top_bar)
        top_layout.setContentsMargins(20, 10, 20, 10)

        
        file_row = QHBoxLayout()
        self.browse_folder_btn = QPushButton("选择文件夹...")
        self.browse_folder_btn.setFixedSize(120, 36)
        self.add_files_btn = QPushButton("添加文件...")
        self.add_files_btn.setFixedSize(120, 36)
        self.source_path_label = QLabel("")
        self.source_path_label.setStyleSheet("color: #888;")
        
        file_row.addWidget(self.browse_folder_btn)
        file_row.addWidget(self.add_files_btn)
        file_row.addWidget(self.source_path_label, 1)
        top_layout.addLayout(file_row)
        
        batch_row = QHBoxLayout()
        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.setFixedSize(70, 38)
        self.deselect_all_btn = QPushButton("取消")
        self.deselect_all_btn.setFixedSize(70, 38)
        self.inverse_btn = QPushButton("反选")
        self.inverse_btn.setFixedSize(70, 38)
        self.clear_btn = QPushButton("清空")
        self.clear_btn.setFixedSize(70, 38)
        
        self.select_count_label = QLabel("已选: 0/0")
        self.select_count_label.setStyleSheet("color: #aaa;")
        
        self.loading_label = QLabel("")
        self.loading_label.setStyleSheet("color: #2196F3; font-weight: bold;")
        
        batch_row.addWidget(self.select_all_btn)
        batch_row.addWidget(self.deselect_all_btn)
        batch_row.addWidget(self.inverse_btn)
        batch_row.addWidget(self.clear_btn)
        batch_row.addWidget(self.loading_label)
        batch_row.addStretch()
        batch_row.addWidget(self.select_count_label)
        top_layout.addLayout(batch_row)
        
        main_layout.addWidget(top_bar)
        
        # 滚动区域
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        self.content_widget = QWidget()
        self.content_widget.setObjectName("scrollContent")
        layout = QVBoxLayout(self.content_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 网格卡片区 (初始隐藏，添加视频后显示)
        self.video_group = QGroupBox("视频处理列表")
        self.video_group.setVisible(False)
        video_layout = QVBoxLayout(self.video_group)
        self.video_grid_layout = FlowLayout(margin=0, spacing=15)
        video_layout.addLayout(self.video_grid_layout)
        layout.addWidget(self.video_group)
        
        # 全局参数区
        params_group = QGroupBox("全局批量设置")
        params_layout = QVBoxLayout(params_group)
        
        # CRF
        crf_row = QHBoxLayout()
        crf_row.addWidget(QLabel("压缩率 (CRF):"))
        self.crf_slider = QSlider(Qt.Orientation.Horizontal)
        self.crf_slider.setRange(0, 51)
        self.crf_slider.setValue(23)
        self.crf_slider.setFixedWidth(200)
        self.crf_value_label = QLabel("23")
        self.crf_desc_label = QLabel("(标准)")
        self.crf_desc_label.setStyleSheet("color: #888;")
        crf_row.addWidget(self.crf_slider)
        crf_row.addWidget(self.crf_value_label)
        crf_row.addWidget(self.crf_desc_label)
        crf_row.addStretch()
        params_layout.addLayout(crf_row)
        
        # 分辨率
        res_row = QHBoxLayout()
        res_row.addWidget(QLabel("目标分辨率:"))
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(list(RESOLUTION_PRESETS.keys()))
        self.resolution_combo.setFixedSize(160, 38)
        self.res_w_label = QLabel("宽:")
        self.res_w_label.setVisible(False)
        self.custom_width = QSpinBox()
        self.custom_width.setRange(100, 7680)
        self.custom_width.setFixedWidth(160)
        self.custom_width.setVisible(False)
        self.res_h_label = QLabel("高:")
        self.res_h_label.setVisible(False)
        self.custom_height = QSpinBox()
        self.custom_height.setRange(100, 4320)
        self.custom_height.setFixedWidth(160)
        self.custom_height.setVisible(False)
        res_row.addWidget(self.resolution_combo)
        res_row.addWidget(self.res_w_label)
        res_row.addWidget(self.custom_width)
        res_row.addWidget(self.res_h_label)
        res_row.addWidget(self.custom_height)
        res_row.addStretch()
        params_layout.addLayout(res_row)
        
        # 格式 & 静音 & 封面
        opt_row = QHBoxLayout()
        opt_row.addWidget(QLabel("输出格式:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(VIDEO_OUTPUT_FORMATS.keys()))
        opt_row.addWidget(self.format_combo)
        opt_row.addSpacing(20)
        self.mute_check = QCheckBox("静音")
        self.cover_check = QCheckBox("导出封面")
        self.cover_check.setChecked(True)
        opt_row.addWidget(self.mute_check)
        opt_row.addWidget(self.cover_check)
        opt_row.addStretch()
        params_layout.addLayout(opt_row)
        
        # 时长裁剪
        trim_row = QHBoxLayout()
        self.trim_check = QCheckBox("启用时长裁剪")
        self.trim_check.setToolTip("只保留指定时间范围内的视频片段")
        trim_row.addWidget(self.trim_check)
        trim_row.addSpacing(10)
        trim_row.addWidget(QLabel("起始(秒):"))
        self.trim_start = QDoubleSpinBox()
        self.trim_start.setRange(0, 9999)
        self.trim_start.setDecimals(1)
        self.trim_start.setFixedWidth(160)
        self.trim_start.setEnabled(False)
        trim_row.addWidget(self.trim_start)
        trim_row.addSpacing(10)
        trim_row.addWidget(QLabel("结束(秒):"))
        self.trim_end = QDoubleSpinBox()
        self.trim_end.setRange(0, 9999)
        self.trim_end.setDecimals(1)
        self.trim_end.setFixedWidth(160)
        self.trim_end.setEnabled(False)
        trim_row.addWidget(self.trim_end)
        trim_row.addStretch()
        params_layout.addLayout(trim_row)
        
        # 连接 trim_check 信号
        self.trim_check.toggled.connect(lambda checked: (
            self.trim_start.setEnabled(checked),
            self.trim_end.setEnabled(checked)
        ))
        
        layout.addWidget(params_group)
        
        # 输出路径
        out_group = QGroupBox("保存设置")
        out_layout = QHBoxLayout(out_group)
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setReadOnly(True)
        self.browse_output_btn = QPushButton("浏览...")
        self.open_output_btn = QPushButton("打开")
        self.open_output_btn.setEnabled(False)
        out_layout.addWidget(QLabel("保存到:"))
        out_layout.addWidget(self.output_path_edit, 1)
        out_layout.addWidget(self.browse_output_btn)
        out_layout.addWidget(self.open_output_btn)
        layout.addWidget(out_group)
        
        layout.addStretch()
        self.scroll.setWidget(self.content_widget)
        main_layout.addWidget(self.scroll)
        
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
        
        self.gpu_label = QLabel("GPU: 检测中...")
        self.gpu_label.setStyleSheet("color: #888; font-size: 12px;")
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.setObjectName("dangerButton")
        
        self.start_btn = QPushButton("开始处理")
        self.start_btn.setFixedSize(120, 40)
        self.start_btn.setObjectName("primaryButton")
        self.start_btn.setEnabled(True)
        
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addWidget(self.progress_bar)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.gpu_label)
        bottom_layout.addSpacing(20)
        bottom_layout.addWidget(self.cancel_btn)
        bottom_layout.addWidget(self.start_btn)
        main_layout.addWidget(bottom_bar)

    def _connect_signals(self):
        self.browse_folder_btn.clicked.connect(self._on_browse_folder)
        self.add_files_btn.clicked.connect(self._on_add_files)
        self.browse_output_btn.clicked.connect(self._on_browse_output)
        self.open_output_btn.clicked.connect(self._on_open_output)
        
        self.select_all_btn.clicked.connect(self._on_select_all)
        self.deselect_all_btn.clicked.connect(self._on_deselect_all)
        self.inverse_btn.clicked.connect(self._on_invert_select)
        self.clear_btn.clicked.connect(self._on_clear_videos)
        
        self.crf_slider.valueChanged.connect(self._on_crf_changed)
        self.resolution_combo.currentTextChanged.connect(self._on_resolution_changed)
        self.start_btn.clicked.connect(self._on_start_process)
        self.cancel_btn.clicked.connect(self._on_cancel)
        
        # 配置变更时自动保存
        self.crf_slider.valueChanged.connect(self._save_current_config)
        self.resolution_combo.currentTextChanged.connect(self._save_current_config)
        self.format_combo.currentTextChanged.connect(self._save_current_config)
        self.mute_check.toggled.connect(self._save_current_config)
        self.cover_check.toggled.connect(self._save_current_config)
        
        self.processor.progress_updated.connect(self._on_progress_updated)
        self.processor.video_completed.connect(self._on_video_completed)
        self.processor.video_failed.connect(self._on_video_failed)
        self.processor.all_completed.connect(self._on_all_completed)

        self.processor.gpu_detected.connect(self._on_gpu_detected)

    def _on_browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹", self.source_folder or os.path.join(os.path.expanduser("~"), "Desktop"))
        if folder:
            self.source_folder = folder
            self.source_path_label.setText(folder)
            self._start_scan(folder)
            if not self.output_folder:
                self.output_folder = folder
                self.output_path_edit.setText(folder)
                self.open_output_btn.setEnabled(True)

    def _start_scan(self, folder):
        self._on_clear_videos()
        self.loading_label.setText("正在扫描视频...")
        self.loader_thread = VideoLoaderThread(folder)
        self.loader_thread.video_found.connect(self._on_video_found)
        self.loader_thread.finished_scan.connect(self._on_scan_finished)
        self.loader_thread.start()

    def _on_video_found(self, info: VideoInfo):
        if info.path not in self.video_items:
            self.videos.append(info)
            self._add_video_item(info)
            self.thumb_thread.add_video(info.path)

    def _on_scan_finished(self):
        self.loading_label.setText("")
        self._update_select_count()

    def _on_thumbnail_ready(self, video_path, thumb_path):
        if video_path in self.video_items:
            for v in self.videos:
                if v.path == video_path:
                    v.thumbnail_path = thumb_path
                    self.video_items[video_path].update_info(v)
                    break

    def _on_add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择文件", self.source_folder or os.path.join(os.path.expanduser("~"), "Desktop"), 
                                               "视频文件 (*.mp4 *.mov *.avi *.mkv *.webm *.flv *.wmv)")
        if files:
            for f in files:
                if f not in self.video_items:
                    info = get_video_info(f)
                    info.thumbnail_path = "loading"
                    self.videos.append(info)
                    self._add_video_item(info)
                    self.thumb_thread.add_video(f)
            self._update_select_count()

    def _on_browse_output(self):
        folder = QFileDialog.getExistingDirectory(self, "选择保存位置", self.output_folder or os.path.join(os.path.expanduser("~"), "Desktop"))
        if folder:
            self.output_folder = folder
            self.output_path_edit.setText(folder)
            self.open_output_btn.setEnabled(True)

    def _on_open_output(self):
        if self.output_folder: os.startfile(self.output_folder)

    def _add_video_item(self, video: VideoInfo):
        item = VideoGridItem(video)
        item.action_clicked.connect(self._on_item_action)
        item.selection_changed.connect(lambda p, s: self._update_select_count())
        self.video_grid_layout.addWidget(item)
        self.video_items[video.path] = item
        self.video_group.setVisible(True)  # 显示列表区域

    def _on_item_action(self, path, action):
        if action == 'remove':
            self._remove_video(path)
        elif action == 'settings':
            self._open_video_settings(path)

    def _remove_video(self, path):
        if path in self.video_items:
            it = self.video_items.pop(path)
            it.deleteLater()
            self.video_grid_layout.removeWidget(it)
            self.videos = [v for v in self.videos if v.path != path]
            self._update_select_count()
            # 如果删空了，隐藏列表区域并强制布局重算
            if not self.videos:
                self.video_group.setVisible(False)
            self.content_widget.adjustSize()

    def _open_video_settings(self, path):
        video = next((v for v in self.videos if v.path == path), None)
        if not video: return
        cfg = video.config if video.config else self._get_config()
        dlg = VideoSettingsDialog(video.name, cfg, self)
        if dlg.exec() == 1:
            video.config = dlg.get_config()
            self.video_items[path].update_info(video)
        elif dlg.result() == 2:
            video.config = None
            self.video_items[path].update_info(video)

    def _on_clear_videos(self):
        while self.video_grid_layout.count():
            wi = self.video_grid_layout.takeAt(0).widget()
            if wi: wi.deleteLater()
        self.video_items.clear()
        self.videos.clear()
        self._update_select_count()
        # 隐藏列表区域并强制布局重算
        self.video_group.setVisible(False)
        self.content_widget.adjustSize()

    def _update_select_count(self):
        sel = sum(1 for it in self.video_items.values() if it.is_selected())
        self.select_count_label.setText(f"已选: {sel}/{len(self.videos)}")

    def _on_select_all(self):
        for it in self.video_items.values(): it.set_selected(True)
        self._update_select_count()

    def _on_deselect_all(self):
        for it in self.video_items.values(): it.set_selected(False)
        self._update_select_count()

    def _on_invert_select(self):
        for it in self.video_items.values(): it.set_selected(not it.is_selected())
        self._update_select_count()

    def _on_crf_changed(self, val):
        self.crf_value_label.setText(str(val))
        self.crf_desc_label.setText(f"({get_crf_description(val)})")

    def _on_resolution_changed(self, txt):
        is_custom = txt == '自定义'
        self.res_w_label.setVisible(is_custom)
        self.custom_width.setVisible(is_custom)
        self.res_h_label.setVisible(is_custom)
        self.custom_height.setVisible(is_custom)

    def _on_start_process(self):
        """开始处理 (包含前置检查和提示)"""
        # 1. 检查是否有视频
        if not self.videos:
            QMessageBox.information(self, "提示", "请先添加要处理的视频文件")
            return
            
        # 2. 检查是否有选中的任务
        selected_videos = [v for v in self.videos if self.video_items[v.path].is_selected()]
        if not selected_videos:
            QMessageBox.information(self, "提示", "请先勾选需要处理的视频任务")
            return
            
        # 3. 检查输出目录
        if not self.output_folder:
            QMessageBox.information(self, "提示", "请先设置处理后视频的保存位置")
            return
            
        # 进入处理逻辑
        self._set_ui_state(True)
        self.status_label.setText("准备处理...")
        self.last_errors = []  # 清空错误列表
        
        # 配置全局
        global_cfg = self._get_config()
        self.processor.setup(selected_videos, global_cfg)
        
        self.processor.start()

    def _on_cancel(self):
        self.processor.cancel()
        self._set_ui_state(False)
        self.status_label.setText("已取消任务")

    def _set_ui_state(self, processing):
        self.start_btn.setVisible(not processing)
        self.cancel_btn.setVisible(processing)
        self.progress_bar.setVisible(processing)
        self.browse_folder_btn.setEnabled(not processing)
        self.add_files_btn.setEnabled(not processing)
        self.browse_output_btn.setEnabled(not processing)

    def _on_progress_updated(self, path, progress, msg):
        if path in self.video_items:
            self.video_items[path].set_status('processing', progress)
        self.status_label.setText(msg)
        self.progress_bar.setValue(progress)

    def _on_video_completed(self, path, out, cover):
        if path in self.video_items:
            self.video_items[path].set_status('completed', 100)

    def _on_video_failed(self, path, err):
        if path in self.video_items:
            self.video_items[path].set_status('failed', 0)
        self.last_errors.append(f"{os.path.basename(path)}: {err}")
        print(f"[ERROR] {path}: {err}")  # 日志输出

    def _on_all_completed(self, success, fail):
        self._set_ui_state(False)
        self.status_label.setText(f"处理完成! 成功: {success} 失败: {fail}")
        
        # 显示详细错误信息
        if self.last_errors:
            error_detail = "\n".join(self.last_errors[:5])  # 最多显示5条
            if len(self.last_errors) > 5:
                error_detail += f"\n... 及其他 {len(self.last_errors) - 5} 个错误"
            QMessageBox.warning(self, "任务完成", f"视频批处理任务已结束。\n成功: {success}\n失败: {fail}\n\n错误详情:\n{error_detail}")
        else:
            QMessageBox.information(self, "任务完成", f"视频批处理任务已结束。\n成功: {success}\n失败: {fail}")

    def _on_gpu_detected(self, info):
        if isinstance(info, str):
            self.gpu_label.setText(info)
            # 如果包含 "(硬件加速" 则显示绿色
            is_nvidia = "硬件加速" in info or "NVIDIA" in info
            self.gpu_label.setStyleSheet("color: #4CAF50;" if is_nvidia else "color: #888;")
        elif isinstance(info, dict):
            # 兼容旧的 dict 格式（如果以后改回来）
            name = info.get('gpu_name') or info.get('name') or "未知"
            available = info.get('nvenc_available') or info.get('available', False)
            self.gpu_label.setText(f"GPU: {name}")
            self.gpu_label.setStyleSheet("color: #4CAF50;" if available else "color: #888;")

    def _get_config(self) -> ProcessConfig:
        cfg = ProcessConfig()
        cfg.crf = self.crf_slider.value()
        rt = self.resolution_combo.currentText()
        cfg.resolution = RESOLUTION_PRESETS.get(rt)
        if cfg.resolution == 'custom':
            cfg.custom_width = self.custom_width.value()
            cfg.custom_height = self.custom_height.value()
        cfg.output_format = self.format_combo.currentText()
        cfg.mute = self.mute_check.isChecked()
        cfg.export_cover = self.cover_check.isChecked()
        cfg.output_folder = self.output_folder
        # 时长裁剪
        cfg.trim_enabled = self.trim_check.isChecked()
        cfg.trim_start = self.trim_start.value()
        cfg.trim_end = self.trim_end.value()
        return cfg
