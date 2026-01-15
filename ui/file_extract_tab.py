"""
文件提取功能页面
"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QCheckBox, QProgressBar, QFileDialog, QMessageBox,
    QGroupBox, QScrollArea, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap

from core.file_extractor import FileExtractor, count_files_in_folder


class FileExtractTab(QWidget):
    """文件提取标签页"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.extractor = FileExtractor(self)
        self.source_folder = ""
        self.target_folder = ""
        self.selected_formats = set()
        self.available_formats = {} # ext -> count
        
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

        
        # === 源文件夹选择 ===
        source_group = QGroupBox("选择源文件夹")
        source_layout = QVBoxLayout(source_group)
        
        source_row = QHBoxLayout()
        self.source_path_edit = QLineEdit()
        self.source_path_edit.setPlaceholderText("选择要提取文件的文件夹（将递归扫描所有子文件夹）...")
        self.source_path_edit.setReadOnly(True)
        
        self.browse_source_btn = QPushButton("浏览...")
        self.browse_source_btn.setFixedWidth(100)
        
        source_row.addWidget(self.source_path_edit)
        source_row.addWidget(self.browse_source_btn)
        
        self.source_info_label = QLabel("")
        self.source_info_label.setObjectName("subtitleLabel")
        self.source_info_label.setWordWrap(True)
        
        source_layout.addLayout(source_row)
        source_layout.addWidget(self.source_info_label)
        
        layout.addWidget(source_group)
        
        # === 文件格式设置 ===
        format_group = QGroupBox("提取设置")
        self.format_layout = QVBoxLayout(format_group)
        
        # 批量操作行
        self.batch_op_row = QWidget()
        batch_layout = QHBoxLayout(self.batch_op_row)
        batch_layout.setContentsMargins(0, 0, 0, 0)
        
        batch_layout.addWidget(QLabel("已识别格式 (点击选择):"))
        batch_layout.addStretch()
        
        self.sel_all_btn = QPushButton("全选")
        self.sel_all_btn.setFixedSize(80, 38)
        self.sel_all_btn.setObjectName("smallButton")
        self.sel_none_btn = QPushButton("清空")
        self.sel_none_btn.setFixedSize(80, 38)
        self.sel_none_btn.setObjectName("smallButton")
        
        batch_layout.addWidget(self.sel_all_btn)
        batch_layout.addWidget(self.sel_none_btn)
        self.batch_op_row.setVisible(False)
        self.format_layout.addWidget(self.batch_op_row)
        
        # 标签展示区 (FlowLayout or simple wrapping)
        from ui.flow_layout import FlowLayout
        self.tags_container = QWidget()
        self.tags_layout = FlowLayout(margin=0, spacing=8)
        self.tags_container.setLayout(self.tags_layout)
        self.format_layout.addWidget(self.tags_container)
        
        self.no_format_tip = QLabel("请先选择源文件夹以扫描格式")
        self.no_format_tip.setStyleSheet("color: #555; font-style: italic;")
        self.format_layout.addWidget(self.no_format_tip)
        
        # 分割线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        line.setStyleSheet("background-color: #333; margin: 10px 0;")
        self.format_layout.addWidget(line)
        
        # 高级搜索/手动输入
        manual_row = QHBoxLayout()
        self.manual_mode_check = QCheckBox("手动或正则匹配:")
        self.format_edit = QLineEdit()
        self.format_edit.setPlaceholderText("例如: jpg, png 或 正则表达式")
        self.format_edit.setEnabled(False)
        manual_row.addWidget(self.manual_mode_check)
        manual_row.addWidget(self.format_edit)
        self.format_layout.addLayout(manual_row)
        
        # 全部提取选项
        self.extract_all_check = QCheckBox("提取全部文件（忽略任何筛选）")
        self.format_layout.addWidget(self.extract_all_check)
        
        layout.addWidget(format_group)
        
        # === 目标文件夹选择 ===
        target_group = QGroupBox("选择目标文件夹")
        target_layout = QHBoxLayout(target_group)
        
        self.target_path_edit = QLineEdit()
        self.target_path_edit.setPlaceholderText("选择提取后文件的保存位置...")
        self.target_path_edit.setReadOnly(True)
        
        self.browse_target_btn = QPushButton("浏览...")
        self.browse_target_btn.setFixedWidth(100)
        
        target_layout.addWidget(self.target_path_edit)
        target_layout.addWidget(self.browse_target_btn)
        
        layout.addWidget(target_group)
        
        layout.addStretch() # 内容区底部填充
        
        main_layout.addWidget(scroll)

        # === 底部操作栏 (固定在底部) ===
        bottom_bar = QWidget()
        bottom_bar.setObjectName("bottomBar")
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(20, 10, 20, 10)
        
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #888;")
        
        # 进度条 (集成在底部栏上方)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(300)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.setObjectName("dangerButton")
        
        self.start_btn = QPushButton("开始提取")
        self.start_btn.setFixedSize(120, 40)
        self.start_btn.setObjectName("primaryButton")
        self.start_btn.setEnabled(True)
        
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addWidget(self.progress_bar)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.cancel_btn)
        bottom_layout.addWidget(self.start_btn)
        
        main_layout.addWidget(bottom_bar)
    
    def _connect_signals(self):
        """连接信号"""
        self.browse_source_btn.clicked.connect(self._on_browse_source)
        self.browse_target_btn.clicked.connect(self._on_browse_target)
        self.format_edit.textChanged.connect(self._update_match_preview)
        self.manual_mode_check.toggled.connect(self._on_manual_mode_toggled)
        self.extract_all_check.toggled.connect(self._on_extract_all_toggled)
        self.sel_all_btn.clicked.connect(self._on_select_all_tags)
        self.sel_none_btn.clicked.connect(self._on_select_none_tags)
        self.start_btn.clicked.connect(self._on_start_extract)
        self.cancel_btn.clicked.connect(self._on_cancel)

        
        # 提取器信号
        self.extractor.progress_updated.connect(self._on_progress_updated)
        self.extractor.extract_completed.connect(self._on_extract_completed)
        self.extractor.extract_failed.connect(self._on_extract_failed)
    
    def _on_browse_source(self):
        """选择源文件夹"""
        folder = QFileDialog.getExistingDirectory(
            self, "选择要提取文件的源文件夹",
            self.source_folder or os.path.join(os.path.expanduser("~"), "Desktop")
        )
        
        if folder:
            self.source_folder = folder
            self.source_path_edit.setText(folder)
            self._scan_source_folder()
    
    def _on_browse_target(self):
        """选择目标文件夹"""
        folder = QFileDialog.getExistingDirectory(
            self, "选择提取后文件的保存位置",
            self.target_folder or self.source_folder or os.path.join(os.path.expanduser("~"), "Desktop")
        )
        
        if folder:
            self.target_folder = folder
            self.target_path_edit.setText(folder)
    
    def _scan_source_folder(self):
        """扫描源文件夹并生成标签"""
        if not self.source_folder:
            return
        
        self.status_label.setText("正在扫描格式...")
        stats = count_files_in_folder(self.source_folder, extract_all=True)
        self.status_label.setText("")
        
        if stats['total'] == 0:
            self.source_info_label.setText("该文件夹为空")
            self._clear_tags()
            return

        self.available_formats = stats['by_ext']
        self._update_tags_ui()
        
        self.source_info_label.setText(f"已扫描 {stats['total']} 个文件，共 {len(self.available_formats)} 种格式")
        self._update_match_preview()

    def _update_tags_ui(self):
        """根据扫描结果更新标签 UI"""
        self._clear_tags()
        if not self.available_formats:
            self.no_format_tip.setVisible(True)
            self.batch_op_row.setVisible(False)
            return

        self.no_format_tip.setVisible(False)
        self.batch_op_row.setVisible(True)
        
        # 按数量排序显示格式
        sorted_exts = sorted(self.available_formats.items(), key=lambda x: x[1], reverse=True)
        
        for ext, count in sorted_exts:
            if not ext: continue # 忽略无后缀文件
            btn = QPushButton(f"{ext} ({count})")
            btn.setCheckable(True)
            btn.setFixedHeight(32) # 标准高度
            btn.setObjectName("tagButton")
            btn.setProperty("ext", ext)
            btn.clicked.connect(self._on_tag_clicked)
            self.tags_layout.addWidget(btn)

    def _clear_tags(self):
        """清空现有标签"""
        while self.tags_layout.count():
            item = self.tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.selected_formats.clear()

    def _on_tag_clicked(self):
        btn = self.sender()
        ext = btn.property("ext")
        if btn.isChecked():
            self.selected_formats.add(ext)
        else:
            self.selected_formats.discard(ext)
        self._update_match_preview()

    def _on_select_all_tags(self):
        for i in range(self.tags_layout.count()):
            btn = self.tags_layout.itemAt(i).widget()
            if isinstance(btn, QPushButton):
                btn.setChecked(True)
                self.selected_formats.add(btn.property("ext"))
        self._update_match_preview()

    def _on_select_none_tags(self):
        for i in range(self.tags_layout.count()):
            btn = self.tags_layout.itemAt(i).widget()
            if isinstance(btn, QPushButton):
                btn.setChecked(False)
        self.selected_formats.clear()
        self._update_match_preview()

    def _on_manual_mode_toggled(self, checked):
        self.format_edit.setEnabled(checked)
        self.tags_container.setEnabled(not checked)
        self.batch_op_row.setEnabled(not checked)
        self._update_match_preview()

    def _on_extract_all_toggled(self, checked):
        self.manual_mode_check.setEnabled(not checked)
        self.format_edit.setEnabled(not checked and self.manual_mode_check.isChecked())
        self.tags_container.setEnabled(not checked and not self.manual_mode_check.isChecked())
        self.batch_op_row.setEnabled(not checked and not self.manual_mode_check.isChecked())
        self._update_match_preview()
    
    def _update_match_preview(self):
        """更新匹配预览"""
        if not self.source_folder:
            self.match_label.setText("")
            return
        
        extract_all = self.extract_all_check.isChecked()
        extensions = []
        
        if not extract_all:
            if self.manual_mode_check.isChecked():
                format_text = self.format_edit.text().strip()
                if format_text:
                    extensions = [ext.strip() for ext in format_text.split(',') if ext.strip()]
            else:
                extensions = list(self.selected_formats)
        
        if not extract_all and not extensions:
            self.start_btn.setToolTip("请先选择格式")
            return
        
        stats = count_files_in_folder(self.source_folder, extensions, extract_all)
        self.status_label.setText(f"预计提取: {stats['matched']} 个文件")
    
    def _check_can_start(self):
        """检查并更新状态（保留方法名但移除按钮置灰逻辑，仅用于内部逻辑检查）"""
        pass
    
    def _on_start_extract(self):
        """开始提取"""
        if not self.source_folder:
            QMessageBox.information(self, "提示", "请先选择要提取文件的源文件夹")
            return
            
        extract_all = self.extract_all_check.isChecked()
        extensions = []
        
        if not extract_all:
            if self.manual_mode_check.isChecked():
                format_text = self.format_edit.text().strip()
                if not format_text:
                    QMessageBox.information(self, "提示", "请输入要提取的文件扩展名或正则表达式，或者切换模式")
                    return
                extensions = [ext.strip() for ext in format_text.split(',') if ext.strip()]
            else:
                if not self.selected_formats:
                    QMessageBox.information(self, "提示", "请先在上方标签中勾选需要提取的格式")
                    return
                extensions = list(self.selected_formats)

        if not self.target_folder:
            QMessageBox.information(self, "提示", "请先选择提取后文件的保存位置（目标文件夹）")
            return
        
        # 配置并启动提取
        self.extractor.setup(self.source_folder, self.target_folder, extensions, extract_all)
        
        # 更新UI状态
        self._set_processing_state(True)
        self.extractor.start()
    
    def _on_cancel(self):
        """取消提取"""
        self.extractor.cancel()
        self._set_processing_state(False)
        self.status_label.setText("已取消")
        self.progress_bar.setValue(0)
    
    def _set_processing_state(self, processing: bool):
        """设置处理状态"""
        self.start_btn.setVisible(not processing)
        self.cancel_btn.setVisible(processing)
        self.progress_bar.setVisible(processing)
        self.browse_source_btn.setEnabled(not processing)
        self.browse_target_btn.setEnabled(not processing)
        self.format_edit.setEnabled(not processing and not self.extract_all_check.isChecked())
        self.extract_all_check.setEnabled(not processing)
    
    def _on_progress_updated(self, progress: int, status: str):
        """进度更新"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(status)
    
    def _on_extract_completed(self, count: int):
        """提取完成"""
        self._set_processing_state(False)
        self.progress_bar.setValue(100)
        
        if count == 0:
            self.status_label.setText("未找到匹配的文件")
            QMessageBox.information(self, "完成", "未找到符合条件的文件")
        else:
            self.status_label.setText(f"提取完成: {count} 个文件")
            result = QMessageBox.question(
                self, "完成",
                f"文件提取成功！\n\n共提取 {count} 个文件。\n\n是否打开目标文件夹？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if result == QMessageBox.StandardButton.Yes:
                os.startfile(self.target_folder)
    
    def _on_extract_failed(self, error: str):
        """提取失败"""
        self._set_processing_state(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("提取失败")
        
        QMessageBox.critical(self, "错误", error)
