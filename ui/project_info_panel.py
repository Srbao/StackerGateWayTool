"""文件名输入面板"""

import os
from PyQt5.QtWidgets import QWidget, QComboBox, QPushButton
from PyQt5.QtCore import pyqtSignal
from ui.generated.ui_project_info import Ui_Form


class ProjectInfoPanel(QWidget):
    """配置文件名输入面板（含文件名、下拉选择、导入/导出按钮）"""

    config_selected = pyqtSignal(str)  # 下拉选择其他配置时发射文件路径
    import_clicked = pyqtSignal()      # 导入按钮点击
    export_clicked = pyqtSignal()      # 导出按钮点击
    save_as_clicked = pyqtSignal()     # 另存为按钮点击
    open_folder_clicked = pyqtSignal()  # 打开所在文件夹按钮点击
    copy_file_clicked = pyqtSignal()    # 复制当前文件按钮点击

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        # 隐藏原 QLineEdit，用 ComboBox 同时充当文件名输入和下拉选择
        self.ui.edit_filename.hide()

        # ── 可编辑下拉框（替代原 QLineEdit） ──
        self.combo_configs = QComboBox()
        self.combo_configs.setEditable(True)
        self.combo_configs.setInsertPolicy(QComboBox.NoInsert)
        self.combo_configs.setMinimumWidth(600)
        self.combo_configs.setToolTip("文件名，点击下拉选择同目录其他配置文件")
        self.combo_configs.setEnabled(False)  # 初始无配置时禁用
        self.combo_configs.lineEdit().setPlaceholderText("输入配置文件名（如 L26_化成_192.168.0.220）")

        # ── 导入 / 导出按钮 ──
        self.btn_import = QPushButton("导入")
        self.btn_import.setStyleSheet(
            "QPushButton{background:#1a73e8;color:white;border-radius:3px;padding:4px 14px}"
            "QPushButton:hover{background:#1557b0}"
            "QPushButton:pressed{background:#0d47a1}"
        )
        self.btn_import.clicked.connect(self.import_clicked.emit)

        self.btn_export = QPushButton("保存")
        self.btn_export.setStyleSheet(
            "QPushButton{background:#4CAF50;color:white;border-radius:3px;padding:4px 14px}"
            "QPushButton:hover{background:#45a049}"
            "QPushButton:pressed{background:#3d8b40}"
        )
        self.btn_export.clicked.connect(self.export_clicked.emit)

        # ── 另存为按钮 ──
        self.btn_save_as = QPushButton("另存为")
        self.btn_save_as.setStyleSheet(
            "QPushButton{background:#FF9800;color:white;border-radius:3px;padding:4px 14px}"
            "QPushButton:hover{background:#F57C00}"
            "QPushButton:pressed{background:#E65100}"
        )
        self.btn_save_as.clicked.connect(self.save_as_clicked.emit)

        # ── 打开所在文件夹 / 复制当前文件按钮 ──
        self.btn_open_folder = QPushButton("打开所在文件夹")
        self.btn_open_folder.setToolTip("在文件管理器中打开当前配置文件所在目录")
        self.btn_open_folder.clicked.connect(self.open_folder_clicked.emit)

        self.btn_copy_file = QPushButton("复制当前文件")
        self.btn_copy_file.setToolTip("将当前配置文件复制到剪贴板（可粘贴到其他文件夹）")
        self.btn_copy_file.clicked.connect(self.copy_file_clicked.emit)

        # 插入到布局中（label → combo → import → export → save_as，spacer 在最后）
        layout = self.ui.horizontalLayout
        layout.insertWidget(1, self.combo_configs)
        layout.insertWidget(2, self.btn_import)
        layout.insertWidget(3, self.btn_export)
        layout.insertWidget(4, self.btn_save_as)
        layout.insertWidget(5, self.btn_open_folder)
        layout.insertWidget(6, self.btn_copy_file)

    # ── 公开接口 ──
    def get_filename(self) -> str:
        return self.combo_configs.currentText().strip()

    def set_filename(self, name: str):
        self.combo_configs.setEditText(name)

    def populate_configs(self, config_paths: list, current_path: str = ""):
        """用扫描到的堆垛机 attri 文件填充下拉框并设置当前文件名"""
        self.combo_configs.blockSignals(True)
        self.combo_configs.clear()
        if not config_paths:
            self.combo_configs.setEnabled(False)
            self.combo_configs.blockSignals(False)
            return

        self.combo_configs.setEnabled(True)
        for fp in config_paths:
            basename = os.path.basename(fp)
            self.combo_configs.addItem(basename, fp)

        # 设置当前显示的文件名
        if current_path and current_path in config_paths:
            idx = config_paths.index(current_path)
            self.combo_configs.setCurrentIndex(idx)
        elif current_path:
            # 不在列表中（例如新建的文件），只设置文本
            self.combo_configs.setEditText(os.path.basename(current_path))

        # 连接切换信号（仅在下拉选择时触发）
        try:
            self.combo_configs.activated.disconnect()
        except TypeError:
            pass
        self.combo_configs.activated.connect(self._on_combo_activated)
        self.combo_configs.blockSignals(False)

    def _on_combo_activated(self, index: int):
        """用户从下拉列表中选择了一个已有配置文件"""
        if index >= 0:
            fp = self.combo_configs.itemData(index)
            if fp:
                self.config_selected.emit(fp)
