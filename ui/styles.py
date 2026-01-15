"""
高级感黑白灰主题样式
现代极简设计，纯净的黑白灰色调
"""

DARK_THEME = """
/* 全局样式 */
QWidget {
    background-color: #121212;
    color: #e0e0e0;
    font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    font-size: 14px;
}

/* 主窗口 */
QMainWindow {
    background-color: #121212;
}

/* 标签页 */
QTabWidget::pane {
    border: 1px solid #2a2a2a;
    border-radius: 8px;
    background-color: #1a1a1a;
    padding: 10px;
}

QTabBar::tab {
    background-color: #121212;
    color: #808080;
    padding: 12px 30px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: bold;
}

QTabBar::tab:selected {
    background-color: #1a1a1a;
    color: #ffffff;
    border-bottom: 2px solid #ffffff;
}

QTabBar::tab:hover:!selected {
    background-color: #1e1e1e;
    color: #b0b0b0;
}

/* 按钮 */
QPushButton {
    background-color: #2a2a2a;
    color: #e0e0e0;
    border: 1px solid #3a3a3a;
    border-radius: 6px;
    padding: 10px 20px;
    font-weight: 500;
    min-width: 80px;
}

QPushButton:hover {
    background-color: #3a3a3a;
    border-color: #4a4a4a;
}

QPushButton:pressed {
    background-color: #1a1a1a;
}

QPushButton:disabled {
    background-color: #1a1a1a;
    color: #4a4a4a;
    border-color: #2a2a2a;
}

/* 底部操作栏 */
QWidget#bottomBar {
    background-color: #1e1e1e;
    border-top: 1px solid #333333;
}

QWidget#bottomBar QLabel {
    background-color: transparent;
}

/* 主要操作按钮 */
QPushButton#primaryButton {
    background-color: #ffffff;
    color: #000000;
    border: none;
    border-radius: 4px;
    font-size: 15px;
    font-weight: bold;
    padding: 10px 20px;
}

QPushButton#primaryButton:hover {
    background-color: #e0e0e0;
    color: #000000;
}

QPushButton#primaryButton:pressed {
    background-color: #d0d0d0;
}

QPushButton#primaryButton:disabled {
    background-color: #222222;
    color: #555555;
    border-color: #444444;
}

/* 危险按钮 */
QPushButton#dangerButton {
    background-color: #2a2a2a;
    color: #ff6b6b;
    border: 1px solid #ff6b6b;
}

QPushButton#dangerButton:hover {
    background-color: #ff6b6b;
    color: #121212;
}

/* 输入框 */
QLineEdit {
    background-color: #1a1a1a;
    border: 1px solid #3a3a3a;
    border-radius: 6px;
    padding: 10px 14px;
    color: #e0e0e0;
    selection-background-color: #505050;
}

QLineEdit:focus {
    border-color: #606060;
}

QLineEdit:disabled {
    background-color: #161616;
    color: #4a4a4a;
    border-color: #2a2a2a;
}

/* 标签按钮 (Tag Chips) */
QPushButton#tagButton {
    background-color: #2a2a2a;
    border: 1px solid #3a3a3a;
    border-radius: 16px;
    padding: 2px 16px;
    color: #aaa;
    font-size: 13px;
}

QPushButton#tagButton:hover {
    background-color: #333;
    border-color: #555;
    color: #eee;
}

QPushButton#tagButton:checked {
    background-color: #4CAF50;
    border-color: #4CAF50;
    color: white;
    font-weight: bold;
}

QPushButton#smallButton {
    background-color: transparent;
    border: 1px solid #444;
    border-radius: 6px;
    color: #888;
    font-size: 13px;
    padding: 0 15px;
}

QPushButton#smallButton:hover {
    background-color: #333;
    color: #eee;
}

/* 滚动内容容器 */
QWidget#scrollContent {
    background-color: #121212;
}

/* 下拉框 */
QComboBox {
    background-color: #1a1a1a;
    border: 1px solid #3a3a3a;
    border-radius: 6px;
    padding: 5px 10px;
    color: #e0e0e0;
    min-width: 150px;
}

QComboBox:focus {
    border-color: #606060;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
}

QComboBox::down-arrow {
    image: url(resources/icons/arrow_down.ico);
    width: 12px;
    height: 12px;
    padding-right: 15px;
}

QComboBox QAbstractItemView {
    background-color: #1a1a1a;
    border: 1px solid #3a3a3a;
    border-radius: 6px;
    selection-background-color: #2a2a2a;
    color: #e0e0e0;
    padding: 5px;
    outline: none;
}

QComboBox QAbstractItemView::item {
    padding: 8px;
    border-radius: 4px;
}

QComboBox QAbstractItemView::item:hover {
    background-color: #2a2a2a;
}

/* 数字输入框 - 增加高度 */
QSpinBox, QDoubleSpinBox {
    background-color: #1a1a1a;
    border: 1px solid #3a3a3a;
    border-radius: 6px;
    padding: 5px 10px;
    color: #e0e0e0;
    min-height: 20px;
    font-size: 14px;
}

QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #606060;
}

QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    width: 24px;
    border: none;
    background-color: #2a2a2a;
    border-left: 1px solid #3a3a3a;
}

QSpinBox::up-button {
    border-top-right-radius: 6px;
}

QSpinBox::down-button {
    border-bottom-right-radius: 6px;
}

QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #333333;
}

QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
    image: url(resources/icons/arrow_up.ico); /* 建议添加此图标或使用绘制方式 */
    width: 10px;
    height: 10px;
}

QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: url(resources/icons/arrow_down.ico);
    width: 10px;
    height: 10px;
}

/* 复选框 - 绿色对勾样式 */
QCheckBox {
    spacing: 8px;
    color: #e0e0e0;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid #4a4a4a;
    background-color: #1a1a1a;
}

QCheckBox::indicator:checked {
    image: url(resources/icons/check.ico);
    padding: 1px;
}

QCheckBox::indicator:hover {
    border-color: #808080;
}

/* 进度条 */
QProgressBar {
    background-color: #1a1a1a;
    border: none;
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}

QProgressBar::chunk {
    background-color: #ffffff;
    border-radius: 4px;
}

/* 列表 */
QListWidget {
    background-color: #1a1a1a;
    border: 1px solid #2a2a2a;
    border-radius: 6px;
    padding: 5px;
    outline: none;
}

QListWidget::item {
    background-color: transparent;
    border-radius: 4px;
    padding: 10px;
    margin: 2px 0;
    color: #b0b0b0;
}

QListWidget::item:selected {
    background-color: #2a2a2a;
    color: #ffffff;
}

QListWidget::item:hover:!selected {
    background-color: #222222;
}

/* 滚动条 */
QScrollBar:vertical {
    background-color: #121212;
    width: 8px;
    border-radius: 4px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background-color: #3a3a3a;
    border-radius: 4px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #4a4a4a;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background-color: #121212;
    height: 8px;
    border-radius: 4px;
    margin: 2px;
}

QScrollBar::handle:horizontal {
    background-color: #3a3a3a;
    border-radius: 4px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #4a4a4a;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

/* 标签 */
QLabel {
    color: #e0e0e0;
}

QLabel#titleLabel {
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
}

QLabel#subtitleLabel {
    font-size: 12px;
    color: #606060;
}

QLabel#statusLabel {
    font-size: 13px;
    color: #808080;
    padding: 5px;
}

/* 分组框 */
QGroupBox {
    border: 1px solid #2a2a2a;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 12px;
    font-weight: 500;
    color: #808080;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    background-color: #1a1a1a;
    color: #808080;
}

/* 工具提示 */
QToolTip {
    background-color: #2a2a2a;
    border: 1px solid #3a3a3a;
    border-radius: 4px;
    color: #e0e0e0;
    padding: 6px 10px;
}

/* 帮助按钮 */
QPushButton#helpButton {
    background-color: transparent;
    border: none;
    border-radius: 10px;
    padding: 0px;
    min-width: 38px;
    max-width: 38px;
    min-height: 38px;
    max-height: 38px;
}

QPushButton#helpButton:hover {
    background-color: #333;
}
"""
