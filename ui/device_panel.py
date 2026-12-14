"""Device panel using card-based layout with layer-IO mapping"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QLineEdit,
    QMessageBox, QScrollArea,
)
from PyQt5.QtCore import pyqtSignal
from ui.generated.ui_device_panel import Ui_Form
from ui.device_dialog import DeviceDialog
from ui.device_batch_dialog import BatchDeviceDialog
from ui.device_card_widget import DeviceCard
from ui.flow_layout import FlowLayout
from models import Device, SideConfig


class DevicePanel(QWidget):
    """Device list panel (left/right side)"""

    device_changed = pyqtSignal()

    def __init__(self, side: str, device_type: str = "化成机", parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)
        self._side = side
        self._device_type = device_type
        self._config = SideConfig(side)
        self._cards = []

        # 为 scroll_widget 创建流式布局（从左到右自动换行）
        self._flow_layout = FlowLayout(self.ui.scroll_widget, margin=2, spacing=4)

        title = "左排设备 (A面柜)" if side == "left" else "右排设备 (B面柜)"
        self.ui.label_title.setText(title)

        # side param bindings
        self.ui.combo_ab.currentIndexChanged.connect(self._on_param)
        self.ui.check_ip_mirror.stateChanged.connect(self._on_param)
        self.ui.combo_ipmap_mode.currentIndexChanged.connect(self._on_param)
        self.ui.spin_col_base.valueChanged.connect(self._on_param)
        self.ui.combo_col_map_mode.currentIndexChanged.connect(self._on_param)
        self.ui.spin_insert_col_idx.valueChanged.connect(self._on_param)
        self.ui.spin_insert_col_num.valueChanged.connect(self._on_param)

        self.ui.btn_add.clicked.connect(self._on_add)

        # 批量新增按钮（程序化插入到 btn_add 后面）
        self._btn_batch_add = QPushButton("批量新增")
        self._btn_batch_add.setObjectName("btn_batch_add")
        self.ui.horizontalLayout_btns.insertWidget(1, self._btn_batch_add)
        self._btn_batch_add.clicked.connect(self._on_batch_add)

        self.ui.btn_delete.clicked.connect(self._on_delete)

        # 在排级参数中添加"起始IP"可编辑输入框 + 应用按钮
        grid = self.ui.grid_side_params
        self._lbl_base_ip_title = QLabel("起始IP:")
        grid.addWidget(self._lbl_base_ip_title, 1, 4)

        self._edit_base_ip = QLineEdit(self._config.base_ip)
        self._edit_base_ip.setMaximumWidth(95)
        self._edit_base_ip.setPlaceholderText("如 192.168.0.120")
        grid.addWidget(self._edit_base_ip, 1, 5)

        self._btn_apply_ip = QPushButton("应用")
        self._btn_apply_ip.setMaximumWidth(45)
        self._btn_apply_ip.setStyleSheet(
            "QPushButton{background:#1a73e8;color:white;border-radius:3px;padding:2px 8px;}"
            "QPushButton:hover{background:#1557b0;}"
        )
        self._btn_apply_ip.clicked.connect(self._on_apply_ip)
        grid.addWidget(self._btn_apply_ip, 1, 6)

        # 隐藏原来的自动分配IP按钮（功能整合到起始IP输入框）
        self.ui.btn_auto_ip.setVisible(False)

        self._last_column_base = self._config.column_base

        self._sync_to_ui()
        self._rebuild()

    @property
    def config(self) -> SideConfig:
        return self._config

    def set_config(self, cfg: SideConfig):
        self._config = cfg
        self._sync_to_ui()
        self._rebuild()

    def set_device_type(self, dtype: str):
        self._device_type = dtype
        for c in self._cards:
            c._device_type = dtype
            c.refresh()

    # ------------------------------------------------------------------ #
    #  side params
    # ------------------------------------------------------------------ #
    def _on_param(self, *_):
        self._config.is_ab = (self.ui.combo_ab.currentIndex() == 0)
        self._config.ip_mirror = self.ui.check_ip_mirror.isChecked()
        self._config.ipmap_mode = int(self.ui.combo_ipmap_mode.currentText()[0])

        # 起始列号联动：计算差值并偏移所有设备列号
        new_base = self.ui.spin_col_base.value()
        delta = new_base - self._last_column_base
        if delta != 0 and self._config.devices:
            for dev in self._config.devices:
                dev.start_column += delta
            self._last_column_base = new_base
        self._config.column_base = new_base

        # 列映射模式与跳空列参数
        self._config.colum_map_mode = self.ui.combo_col_map_mode.currentIndex()
        self._config.insert_colum_idx = self.ui.spin_insert_col_idx.value()
        self._config.insert_colum_num = self.ui.spin_insert_col_num.value()

        self._refresh_labels()
        if delta != 0:
            self._rebuild()
        self.device_changed.emit()

    def _sync_to_ui(self):
        c = self._config
        self.ui.combo_ab.blockSignals(True)
        self.ui.check_ip_mirror.blockSignals(True)
        self.ui.combo_ab.setCurrentIndex(0 if c.is_ab else 1)
        self.ui.check_ip_mirror.setChecked(c.ip_mirror)
        self.ui.combo_ipmap_mode.blockSignals(True)
        self.ui.combo_ipmap_mode.setCurrentIndex({0:0,1:1,9:2}.get(c.ipmap_mode,1))
        self.ui.combo_ipmap_mode.blockSignals(False)
        self.ui.spin_col_base.blockSignals(True)
        self.ui.spin_col_base.setValue(c.column_base)
        self.ui.spin_col_base.blockSignals(False)
        self._last_column_base = c.column_base
        self.ui.combo_ab.blockSignals(False)
        self.ui.check_ip_mirror.blockSignals(False)
        self.ui.combo_col_map_mode.blockSignals(True)
        self.ui.combo_col_map_mode.setCurrentIndex(c.colum_map_mode if c.colum_map_mode in (0, 1) else 0)
        self.ui.combo_col_map_mode.blockSignals(False)
        self.ui.spin_insert_col_idx.blockSignals(True)
        self.ui.spin_insert_col_idx.setValue(min(255, max(0, c.insert_colum_idx)))
        self.ui.spin_insert_col_idx.blockSignals(False)
        self.ui.spin_insert_col_num.blockSignals(True)
        self.ui.spin_insert_col_num.setValue(min(255, max(0, c.insert_colum_num)))
        self.ui.spin_insert_col_num.blockSignals(False)

    def _rebuild(self):
        layout = self._flow_layout
        # 清除流式布局中的所有卡片
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._cards.clear()

        sorted_devs = sorted(self._config.devices, key=lambda d: d.start_column)
        prefix = ".".join(self._config.base_ip.split(".")[:3])
        for i, dev in enumerate(sorted_devs):
            card = DeviceCard(dev, i, self._device_type, ip_prefix=prefix)
            card.set_callbacks(
                on_edit=lambda d=dev: self._edit(d),
                on_delete=lambda d=dev: self._remove(d),
            )
            layout.addWidget(card)
            self._cards.append(card)

        self._refresh_labels()

    def _refresh_labels(self):
        self.ui.label_devcnt_val.setText(str(len(self._config.devices)))
        self.ui.label_iocnt_val.setText(str(self._config.total_io_boards))
        self.ui.label_colcnt_val.setText(str(self._config.total_columns))
        self._edit_base_ip.setText(self._config.base_ip)

    # ------------------------------------------------------------------ #
    #  CRUD
    # ------------------------------------------------------------------ #
    @property
    def _default_next_column(self) -> int:
        """自动推算下一台设备的起始列号"""
        if not self._config.devices:
            return self._config.column_base
        return max(d.end_column for d in self._config.devices) + 1

    def _on_add(self):
        dlg = DeviceDialog(parent=self)
        if dlg.exec_() and dlg.result_device:
            dev = dlg.result_device
            dev.side = self._side
            self._config.devices.append(dev)
            self._rebuild()
            self.device_changed.emit()

    def _on_batch_add(self):
        dlg = BatchDeviceDialog(
            parent=self,
            default_start_col=self._default_next_column,
            default_base_ip=self._config.base_ip,
        )
        if dlg.exec_() and dlg.result_devices:
            for dev in dlg.result_devices:
                dev.side = self._side
                self._config.devices.append(dev)
            # 同步起始列号：取所有设备中最小的 start_column 作为 column_base
            if self._config.devices:
                new_base = min(d.start_column for d in self._config.devices)
                if new_base != self._config.column_base:
                    self._config.column_base = new_base
                    self._sync_to_ui()
            self._rebuild()
            self.device_changed.emit()

    def _on_delete(self):
        if not self._config.devices:
            QMessageBox.information(self, "提示", "当前没有可删除的设备。")
            return
        count = len(self._config.devices)
        if QMessageBox.question(
            self, "确认删除",
            f"确定要删除全部 {count} 台设备吗？",
            QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
            self._config.devices.clear()
            self._rebuild()
            self.device_changed.emit()

    def _edit(self, dev: Device):
        dlg = DeviceDialog(device=dev, parent=self)
        if dlg.exec_() and dlg.result_device:
            nd = dlg.result_device
            dev.start_column = nd.start_column
            dev.layer_count = nd.layer_count
            dev.layers_per_io = nd.layers_per_io
            old = dev.io_ips[:]
            dev.io_ips = [""] * dev.io_count
            for i in range(min(len(old), dev.io_count)):
                dev.io_ips[i] = old[i]
            self._rebuild()
            self.device_changed.emit()

    def _remove(self, dev: Device):
        msg = f"确定要删除列 {dev.start_column}-{dev.end_column}（{dev.layer_count} 层）的设备吗？"
        if QMessageBox.question(
            self, "确认删除", msg,
            QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
            if dev in self._config.devices:
                self._config.devices.remove(dev)
            self._rebuild()
            self.device_changed.emit()

    def _on_apply_ip(self):
        """应用手动输入的 Base IP（带合法性校验）"""
        ip_text = self._edit_base_ip.text().strip()
        if not self._is_valid_ip(ip_text):
            QMessageBox.warning(self, "IP 无效", f"「{ip_text}」不是合法的 IP 地址！")
            self._edit_base_ip.setText(self._config.base_ip)
            return
        self._config.auto_assign_ips(ip_text)
        self._refresh_labels()
        self._rebuild()
        self.device_changed.emit()

    @staticmethod
    def _is_valid_ip(ip: str) -> bool:
        parts = ip.split(".")
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(p) <= 255 for p in parts)
        except ValueError:
            return False
