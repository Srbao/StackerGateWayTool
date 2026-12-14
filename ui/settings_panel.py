"""Global settings panel (RS485 + mask IO count)"""

from PyQt5.QtWidgets import QWidget, QMessageBox
from ui.generated.ui_settings_panel import Ui_Form
from ui.mask_iobrd_dialog import MaskIobrdDialog
from models import GlobalConfig, SideConfig


class SettingsPanel(QWidget):
    """RS485 baud rate + mask IO count"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self._mask_iobrd_idxs: list[int] = []
        self._left_cfg: SideConfig = None
        self._right_cfg: SideConfig = None

        # spin 设为只读（仅展示数量）
        self.ui.spin_mask_count.setReadOnly(True)
        self.ui.spin_mask_count.setButtonSymbols(
            self.ui.spin_mask_count.NoButtons
        )
        self.ui.spin_mask_count.setStyleSheet(
            "QSpinBox{background:#f0f0f0; color:#555;}"
        )

        # 编辑屏蔽按钮
        self.ui.btn_edit_mask.clicked.connect(self._on_edit_mask)

    def set_mask_configs(self, left_cfg: SideConfig, right_cfg: SideConfig):
        """设置左右排配置引用（用于打开屏蔽对话框时获取设备列表）"""
        self._left_cfg = left_cfg
        self._right_cfg = right_cfg

    def get_global_config(self) -> GlobalConfig:
        cfg = GlobalConfig()
        cfg.rs485_0 = self.ui.combo_rs485_0.currentIndex()
        cfg.rs485_1 = self.ui.combo_rs485_1.currentIndex()
        cfg.issync_stacker_reg = 1 if self.ui.chk_sync_stacker.isChecked() else 0
        cfg.mask_iobrd_idxs = list(self._mask_iobrd_idxs)
        return cfg

    def set_global_config(self, cfg: GlobalConfig):
        self.ui.combo_rs485_0.setCurrentIndex(cfg.rs485_0)
        self.ui.combo_rs485_1.setCurrentIndex(cfg.rs485_1)
        self.ui.chk_sync_stacker.setChecked(bool(getattr(cfg, "issync_stacker_reg", 0)))
        self._mask_iobrd_idxs = list(cfg.mask_iobrd_idxs) if hasattr(cfg, 'mask_iobrd_idxs') else []
        self._update_spin()

    def _update_spin(self):
        self.ui.spin_mask_count.setValue(len(self._mask_iobrd_idxs))

    # ------------------------------------------------------------------ #
    def _on_edit_mask(self):
        """打开屏蔽 IO 板编辑对话框"""
        if not self._left_cfg or not self._right_cfg:
            QMessageBox.information(self, "提示", "请先生成设备列表后再编辑屏蔽IO板。")
            return

        total = self._left_cfg.total_io_boards + self._right_cfg.total_io_boards
        if total == 0:
            QMessageBox.information(self, "提示", "当前没有 IO 板可屏蔽。")
            return

        dlg = MaskIobrdDialog(
            self._left_cfg, self._right_cfg,
            current_idxs=self._mask_iobrd_idxs,
            parent=self,
        )
        if dlg.exec_():
            self._mask_iobrd_idxs = dlg.result_idxs
            self._update_spin()
