"""Main window — top-bottom layout with flow direction between left/right rows"""

import os
from PyQt5.QtWidgets import (
    QMainWindow, QVBoxLayout, QFileDialog, QMessageBox, QApplication,
)
from PyQt5.QtCore import Qt, QSettings, QUrl, QMimeData
from PyQt5.QtGui import QDesktopServices
from ui.generated.ui_main_window import Ui_MainWindow
from ui.project_info_panel import ProjectInfoPanel
from ui.device_panel import DevicePanel
from ui.settings_panel import SettingsPanel
from models import ProjectInfo, GlobalConfig
from attri_generator import generate_and_save
from attri_importer import import_attri, list_stacker_attris

# ============================================================
#  版本发布记录（直接在此编辑，无需修改 UI 文件）
# ============================================================
CHANGELOG = """
v1.0 build 20260627
- 初始版本发布
- 支持 .attri 文件导入/导出
- 可视化编辑左右排 IO 板布局
- 批量新增/删除设备
- 支持拖拽 .attri 文件导入
"""


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # 固定设备类型
        self._device_type = "化成机"

        # QSettings 持久化
        self._settings = QSettings("StackerGateWayTool", "Config")

        # 记忆：上次配置目录、当前加载的文件路径
        self._last_config_dir = ""
        self._current_config_path = ""

        # sub-panels
        self._project_panel = ProjectInfoPanel()
        self._left_panel = DevicePanel(side="left")
        self._right_panel = DevicePanel(side="right")
        self._settings_panel = SettingsPanel()

        # 屏蔽对话框依赖左右排配置，设备变更时同步引用
        self._left_panel.device_changed.connect(self._on_device_changed)
        self._right_panel.device_changed.connect(self._on_device_changed)

        # embed
        self._embed(self.ui.widget_project, self._project_panel)
        self._embed(self.ui.widget_settings, self._settings_panel)
        self._embed(self.ui.widget_left, self._left_panel)
        self._embed(self.ui.widget_right, self._right_panel)

        # flow direction
        self.ui.combo_flow_direction.currentTextChanged.connect(self._on_flow)

        # 项目面板信号
        self._project_panel.import_clicked.connect(self._on_import)
        self._project_panel.export_clicked.connect(self._on_export)
        self._project_panel.save_as_clicked.connect(self._on_save_as)
        self._project_panel.open_folder_clicked.connect(self._on_open_folder)
        self._project_panel.copy_file_clicked.connect(self._on_copy_file)
        self._project_panel.config_selected.connect(self._on_config_selected)

        # menu actions
        self.ui.action_export.triggered.connect(self._on_export)
        self.ui.action_exit.triggered.connect(self.close)
        self.ui.action_about.triggered.connect(self._on_about)
        self.ui.action_changelog.triggered.connect(self._on_changelog)

        # 启用拖拽（窗口级别）
        self.setAcceptDrops(True)

        # 自动加载上次配置
        self._auto_load_last_config()

    # ------------------------------------------------------------------ #
    #  启动自动加载
    # ------------------------------------------------------------------ #
    def _auto_load_last_config(self):
        """启动时自动加载上次的配置文件"""
        last_file = self._settings.value("lastConfigFile", "")
        if last_file and os.path.isfile(last_file):
            self._import_file(last_file)
        else:
            self._project_panel.set_filename("互锁工装配置文件")

    # ------------------------------------------------------------------ #
    #  拖拽导入
    # ------------------------------------------------------------------ #
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if any(u.toLocalFile().endswith(".attri") for u in urls):
                event.acceptProposedAction()
                return
        event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            fp = url.toLocalFile()
            if fp.endswith(".attri"):
                self._import_file(fp)
                break

    # ------------------------------------------------------------------ #
    #  导入 / 导出流程
    # ------------------------------------------------------------------ #
    def _on_import(self):
        """文件选择对话框导入"""
        start_dir = self._last_config_dir or os.getcwd()
        fp, _ = QFileDialog.getOpenFileName(
            self, "导入 ATTRI 配置", start_dir,
            "ATTRI (*.attri);;all (*)"
        )
        if fp:
            self._import_file(fp)

    def _import_file(self, filepath: str):
        """导入 .attri 文件并填充 UI"""
        try:
            data = import_attri(filepath)

            # 文件名
            self._project_panel.set_filename(data["filename"])

            # RS485
            self._settings_panel.ui.combo_rs485_0.setCurrentIndex(
                data["rs485_0"] if 0 <= data["rs485_0"] < 4 else 3
            )
            self._settings_panel.ui.combo_rs485_1.setCurrentIndex(
                data["rs485_1"] if 0 <= data["rs485_1"] < 4 else 3
            )
            self._settings_panel.ui.chk_sync_stacker.setChecked(
                bool(data.get("issync_stacker_reg", 0))
            )
            self._settings_panel._mask_iobrd_idxs = data.get("mask_iobrd_idxs", [])
            self._settings_panel._update_spin()

            # 左右排配置（排级参数）
            self._left_panel.set_config(data["left_config"])
            self._right_panel.set_config(data["right_config"])

            # 设置屏蔽对话框所需的配置引用
            self._settings_panel.set_mask_configs(
                data["left_config"], data["right_config"]
            )

            # 记忆路径
            self._current_config_path = filepath
            self._last_config_dir = os.path.dirname(filepath)
            self._settings.setValue("lastConfigFile", filepath)

            # 刷新同目录下拉列表
            self._refresh_config_dropdown()

            self.ui.statusbar.showMessage(
                f"导入成功: {os.path.basename(filepath)}", 5000
            )
        except Exception as e:
            QMessageBox.critical(self, "导入失败", f"解析错误:\n{str(e)}")

    def _refresh_config_dropdown(self):
        """扫描当前目录下所有 appType=11 的 .attri 文件并填充下拉框"""
        if not self._last_config_dir:
            return
        configs = list_stacker_attris(self._last_config_dir)
        self._project_panel.populate_configs(configs, self._current_config_path)

    def _on_config_selected(self, filepath: str):
        """下拉框选择了其他配置文件"""
        if filepath and filepath != self._current_config_path:
            self._import_file(filepath)

    def _on_export(self):
        """导出配置到当前目录（无文件对话框）"""
        directory = self._last_config_dir or os.getcwd()
        filename = self._project_panel.get_filename() or "config"
        name = f"{filename}.attri" if not filename.endswith(".attri") else filename
        fp = os.path.join(directory, name)

        # 文件已存在，确认覆盖
        if os.path.exists(fp):
            reply = QMessageBox.question(
                self, "文件已存在",
                f"文件「{name}」已存在，是否覆盖？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        p = ProjectInfo()
        p.line_name = filename
        p.device_type = self._device_type
        p.gateway_ip = "192.168.0.1"
        gc = self._settings_panel.get_global_config()

        try:
            generate_and_save(fp, p, gc,
                              self._left_panel.config,
                              self._right_panel.config)
            self._current_config_path = fp
            self._settings.setValue("lastConfigFile", fp)
            self._refresh_config_dropdown()
            self.ui.statusbar.showMessage(f"导出成功: {fp}", 5000)
            QMessageBox.information(self, "成功", f"配置已保存:\n{fp}")
        except Exception as e:
            QMessageBox.critical(self, "错误", str(e))

    def _on_save_as(self):
        """另存为 → 弹出文件对话框选择路径，保存后切换工作目录"""
        filename = self._project_panel.get_filename() or "config"
        name = f"{filename}.attri" if not filename.endswith(".attri") else filename
        default_dir = self._last_config_dir or os.getcwd()
        default_path = os.path.join(default_dir, name)

        fp, _ = QFileDialog.getSaveFileName(
            self, "另存为", default_path,
            "ATTRI (*.attri);;all (*)"
        )
        if not fp:
            return

        # 文件已存在，确认覆盖
        if os.path.exists(fp):
            reply = QMessageBox.question(
                self, "文件已存在",
                f"文件「{os.path.basename(fp)}」已存在，是否覆盖？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        p = ProjectInfo()
        p.line_name = filename
        p.device_type = self._device_type
        p.gateway_ip = "192.168.0.1"
        gc = self._settings_panel.get_global_config()

        try:
            generate_and_save(fp, p, gc,
                              self._left_panel.config,
                              self._right_panel.config)

            # 切换到另存为的目录，刷新下拉框
            self._last_config_dir = os.path.dirname(fp)
            self._current_config_path = fp
            self._settings.setValue("lastConfigFile", fp)
            self._refresh_config_dropdown()

            self.ui.statusbar.showMessage(f"另存成功: {fp}", 5000)
            QMessageBox.information(self, "成功", f"配置已另存到:\n{fp}")
        except Exception as e:
            QMessageBox.critical(self, "错误", str(e))

    # ------------------------------------------------------------------ #
    #  当前文件操作（打开所在文件夹 / 复制当前文件）
    # ------------------------------------------------------------------ #
    def _on_open_folder(self):
        """在文件管理器中打开当前配置文件所在目录"""
        if not self._current_config_path or not os.path.isfile(self._current_config_path):
            QMessageBox.information(self, "提示", "当前没有已加载的配置文件。")
            return
        folder = os.path.dirname(self._current_config_path)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
        self.ui.statusbar.showMessage(f"已打开文件夹: {folder}", 5000)

    def _on_copy_file(self):
        """将当前配置文件放入剪贴板（支持粘贴到文件夹或输入框）"""
        if not self._current_config_path or not os.path.isfile(self._current_config_path):
            QMessageBox.information(self, "提示", "当前没有已加载的配置文件。")
            return
        fp = self._current_config_path
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(fp)])
        mime.setText(fp)
        QApplication.clipboard().setMimeData(mime)
        self.ui.statusbar.showMessage(f"已复制当前文件: {fp}", 5000)

    # ------------------------------------------------------------------ #
    #  设备变更时同步配置引用给屏蔽对话框
    # ------------------------------------------------------------------ #
    def _on_device_changed(self):
        self._settings_panel.set_mask_configs(
            self._left_panel.config, self._right_panel.config
        )

    # ------------------------------------------------------------------ #
    def _on_flow(self, text):
        """根据堆垛机取料方向切换水平箭头"""
        if "左" in text and "右" in text:
            self.ui.label_flow_arrow.setText("──▶──▶──▶──▶─")
        else:
            self.ui.label_flow_arrow.setText("─◀──◀──◀──◀──")

    def _embed(self, placeholder, panel):
        l = QVBoxLayout(placeholder)
        l.setContentsMargins(0, 0, 0, 0)
        l.addWidget(panel)

    def _on_about(self):
        QMessageBox.about(self, "关于",
                          "堆垛机互锁工装配置工具 v1.0\n\n"
                          "可视化编辑 IO 板布局。\n"
                          "支持拖拽 .attri 文件导入配置。")

    def _on_changelog(self):
        QMessageBox.information(self, "版本发布记录", CHANGELOG.strip())
