from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QCheckBox, QComboBox, QSlider, QSpinBox,
    QDoubleSpinBox, QGroupBox, QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal
from core.video_processor import ProcessConfig, RESOLUTION_PRESETS, VIDEO_OUTPUT_FORMATS, get_crf_description

class VideoSettingsDialog(QDialog):
    """单个视频设置对话框"""
    
    def __init__(self, video_name: str, config: ProcessConfig, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"设置 - {video_name}")
        self.setFixedWidth(500)
        self.config = config
        
        self._init_ui()
        self._load_config()
        self._connect_signals()
        
        # 应用样式
        self.setStyleSheet("""
            QDialog { background-color: #1e1e1e; color: #e0e0e0; }
            QLabel { color: #e0e0e0; }
            QGroupBox { 
                border: 1px solid #3a3a3a; 
                border-radius: 6px; 
                margin-top: 12px; 
                padding-top: 10px;
                color: #aaa;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
        """)
        
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # === 压缩率 ===
        crf_group = QGroupBox("压缩率 (CRF)")
        crf_layout = QHBoxLayout(crf_group)
        
        self.crf_slider = QSlider(Qt.Orientation.Horizontal)
        self.crf_slider.setRange(0, 51)
        self.crf_slider.setValue(23)
        
        self.crf_value_label = QLabel("23")
        self.crf_value_label.setFixedWidth(30)
        self.crf_desc_label = QLabel("(标准)")
        self.crf_desc_label.setStyleSheet("color: #888;")
        
        crf_layout.addWidget(self.crf_slider)
        crf_layout.addWidget(self.crf_value_label)
        crf_layout.addWidget(self.crf_desc_label)
        
        layout.addWidget(crf_group)
        
        # === 分辨率与格式 ===
        format_group = QGroupBox("格式与分辨率")
        format_layout = QVBoxLayout(format_group)
        format_layout.setSpacing(15)
        
        # 分辨率行
        res_row = QHBoxLayout()
        res_label = QLabel("分辨率:")
        res_label.setFixedWidth(70)
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(list(RESOLUTION_PRESETS.keys()))
        self.resolution_combo.setFixedSize(160, 32)
        
        res_row.addWidget(res_label)
        res_row.addWidget(self.resolution_combo)
        res_row.addStretch()

        # 自定义分辨率行 (默认隐藏)
        self.custom_res_widget = QWidget()
        custom_res_layout = QHBoxLayout(self.custom_res_widget)
        custom_res_layout.setContentsMargins(0, 0, 0, 0)
        
        custom_res_layout.addWidget(QLabel("宽度:"))
        self.custom_width_spin = QSpinBox()
        self.custom_width_spin.setRange(100, 7680)
        self.custom_width_spin.setFixedSize(140, 28)
        custom_res_layout.addWidget(self.custom_width_spin)
        
        custom_res_layout.addSpacing(10)
        
        custom_res_layout.addWidget(QLabel("高度:"))
        self.custom_height_spin = QSpinBox()
        self.custom_height_spin.setRange(100, 4320)
        self.custom_height_spin.setFixedSize(140, 28)
        custom_res_layout.addWidget(self.custom_height_spin)
        
        custom_res_layout.addStretch()
        
        self.custom_res_widget.setVisible(False)
        
        # 格式行
        fmt_row = QHBoxLayout()
        fmt_label = QLabel("输出格式:")
        fmt_label.setFixedWidth(70)
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(VIDEO_OUTPUT_FORMATS.keys()))
        self.format_combo.setFixedSize(100, 32)
        
        fmt_row.addWidget(fmt_label)
        fmt_row.addWidget(self.format_combo)
        fmt_row.addStretch()
        
        format_layout.addLayout(res_row)
        format_layout.addWidget(self.custom_res_widget)
        format_layout.addLayout(fmt_row)
        
        layout.addWidget(format_group)
        
        # === 裁剪与选项 ===
        opt_group = QGroupBox("高级选项")
        opt_layout = QVBoxLayout(opt_group)
        opt_layout.setSpacing(10)
        
        # 裁剪
        trim_row = QHBoxLayout()
        self.trim_check = QCheckBox("时长裁剪")
        
        self.trim_start_spin = QDoubleSpinBox()
        self.trim_start_spin.setRange(0, 36000)
        self.trim_start_spin.setSuffix("s")
        self.trim_start_spin.setFixedSize(140, 28)
        self.trim_start_spin.setEnabled(False)
        
        trim_label = QLabel("-")
        
        self.trim_end_spin = QDoubleSpinBox()
        self.trim_end_spin.setRange(0, 36000)
        self.trim_end_spin.setSuffix("s")
        self.trim_end_spin.setFixedSize(140, 28)
        self.trim_end_spin.setEnabled(False)
        
        trim_row.addWidget(self.trim_check)
        trim_row.addWidget(self.trim_start_spin)
        trim_row.addWidget(trim_label)
        trim_row.addWidget(self.trim_end_spin)
        trim_row.addStretch()
        
        # 其他选项
        other_row = QHBoxLayout()
        self.mute_check = QCheckBox("静音")
        self.loop_check = QCheckBox("循环播放")
        
        other_row.addWidget(self.mute_check)
        other_row.addSpacing(15)
        other_row.addWidget(self.loop_check)
        other_row.addStretch()
        
        opt_layout.addLayout(trim_row)
        opt_layout.addLayout(other_row)
        
        layout.addWidget(opt_group)
        
        # === 按钮 ===
        btn_layout = QHBoxLayout()
        
        self.reset_btn = QPushButton("重置为默认")
        self.reset_btn.setStyleSheet("background-color: #333; border: 1px solid #555;")
        self.reset_btn.setFixedSize(100, 36)
        
        btn_layout.addWidget(self.reset_btn)
        btn_layout.addStretch()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setFixedSize(80, 36)
        
        self.save_btn = QPushButton("保存设置")
        self.save_btn.setObjectName("primaryButton")
        self.save_btn.setFixedSize(100, 36)
        self.save_btn.setStyleSheet("""
            QPushButton#primaryButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 4px;
            }
            QPushButton#primaryButton:hover { background-color: #1976D2; }
        """)
        
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.save_btn)
        
        layout.addStretch()
        layout.addLayout(btn_layout)
        
    def _connect_signals(self):
        self.crf_slider.valueChanged.connect(self._update_crf_label)
        self.resolution_combo.currentTextChanged.connect(self._on_res_changed)
        self.trim_check.toggled.connect(lambda c: (
            self.trim_start_spin.setEnabled(c),
            self.trim_end_spin.setEnabled(c)
        ))
        
        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        self.reset_btn.clicked.connect(self.reset_config)
        
    def _update_crf_label(self, val):
        self.crf_value_label.setText(str(val))
        self.crf_desc_label.setText(f"({get_crf_description(val)})")
        
    def _on_res_changed(self, text):
        is_custom = text == '自定义'
        is_custom = text == '自定义'
        self.custom_res_widget.setVisible(is_custom)
        
    def _load_config(self):
        """加载配置到UI"""
        c = self.config
        
        self.crf_slider.setValue(c.crf)
        
        # 分辨率
        if c.resolution is None and c.custom_width == 0:
            self.resolution_combo.setCurrentText('原始分辨率')
        elif c.resolution == 'custom' or (c.custom_width > 0):
            self.resolution_combo.setCurrentText('自定义')
            self.custom_width_spin.setValue(c.custom_width)
            self.custom_height_spin.setValue(c.custom_height)
        else:
            # 查找预设
            found = False
            for name, val in RESOLUTION_PRESETS.items():
                if val == c.resolution:
                    self.resolution_combo.setCurrentText(name)
                    found = True
                    break
            if not found:
                self.resolution_combo.setCurrentText('自定义')
                self.custom_width_spin.setValue(c.resolution[0])
                self.custom_height_spin.setValue(c.resolution[1])
                
        self.format_combo.setCurrentText(c.output_format)
        
        self.trim_check.setChecked(c.trim_enabled)
        self.trim_start_spin.setValue(c.trim_start)
        self.trim_end_spin.setValue(c.trim_end)
        
        self.mute_check.setChecked(c.mute)
        self.loop_check.setChecked(c.loop_enabled)
        
    def get_config(self) -> ProcessConfig:
        """获取当前UI的配置"""
        res_text = self.resolution_combo.currentText()
        resolution = RESOLUTION_PRESETS.get(res_text)
        
        custom_w = 0
        custom_h = 0
        if res_text == '自定义':
            custom_w = self.custom_width_spin.value()
            custom_h = self.custom_height_spin.value()
            resolution = 'custom'
            
        return ProcessConfig(
            crf=self.crf_slider.value(),
            resolution=resolution,
            custom_width=custom_w,
            custom_height=custom_h,
            output_format=self.format_combo.currentText(),
            mute=self.mute_check.isChecked(),
            trim_enabled=self.trim_check.isChecked(),
            trim_start=self.trim_start_spin.value(),
            trim_end=self.trim_end_spin.value(),
            loop_enabled=self.loop_check.isChecked(),
            # 保持全局默认的
            export_cover=True, 
            cover_format='PNG'
        )
        
    def reset_config(self):
        """重置结果为None，表示移除独立配置"""
        self.done(2)  # Return code 2 for reset

