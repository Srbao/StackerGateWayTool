"""批量新增设备对话框"""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QSpinBox, QLineEdit, QLabel, QPushButton, QGroupBox,
    QDialogButtonBox, QMessageBox,
)
from PyQt5.QtCore import QRegularExpression
from PyQt5.QtGui import QRegularExpressionValidator
from models import Device


class BatchDeviceDialog(QDialog):
    """批量新增设备 —— 一次性添加 N 台相同参数设备，IP 自动递增"""

    def __init__(self, parent=None, default_start_col: int = 1,
                 default_base_ip: str = "192.168.0.120"):
        super().__init__(parent)
        self.setWindowTitle("批量新增设备")
        self.setMinimumWidth(480)
        self.setModal(True)

        self.result_devices: list[Device] = []

        # ── 顶部表单 ──
        form = QFormLayout()

        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 50)
        self.spin_count.setValue(1)
        form.addRow("新增数量:", self.spin_count)

        self.spin_layers = QSpinBox()
        self.spin_layers.setRange(1, 10)
        self.spin_layers.setValue(3)
        form.addRow("层数:", self.spin_layers)

        self.spin_layers_per_io = QSpinBox()
        self.spin_layers_per_io.setRange(1, 10)
        self.spin_layers_per_io.setValue(2)
        form.addRow("每IO板层数:", self.spin_layers_per_io)

        self.spin_start_col = QSpinBox()
        self.spin_start_col.setRange(1, 999)
        self.spin_start_col.setValue(default_start_col)
        form.addRow("起始列号:", self.spin_start_col)

        self.spin_step = QSpinBox()
        self.spin_step.setRange(1, 10)
        self.spin_step.setValue(2)
        self.spin_step.setToolTip("每台设备占用的列数（通常为 2）")
        form.addRow("列号步进:", self.spin_step)

        self.edit_ip = QLineEdit()
        self.edit_ip.setText(default_base_ip)
        self.edit_ip.setPlaceholderText("如 192.168.0.120")
        # IP 格式校验
        octet = r"(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])"
        ip_re = QRegularExpression(f"^{octet}\\.{octet}\\.{octet}\\.{octet}$")
        self.edit_ip.setValidator(QRegularExpressionValidator(ip_re, self))
        form.addRow("起始IP:", self.edit_ip)

        # ── 预览区 ──
        grp = QGroupBox("预览")
        self.lbl_preview = QLabel()
        self.lbl_preview.setStyleSheet(
            "QLabel{font-family:Consolas,monospace;background:#f8f9fa;"
            "padding:10px;border-radius:6px;border:1px solid #dee2e6;}")
        grp_layout = QVBoxLayout(grp)
        grp_layout.addWidget(self.lbl_preview)

        # ── 按钮 ──
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self._on_accept)
        btn_box.rejected.connect(self.reject)

        # ── 组装布局 ──
        root = QVBoxLayout(self)
        root.addLayout(form)
        root.addSpacing(8)
        root.addWidget(grp)
        root.addSpacing(8)
        root.addWidget(btn_box)

        # ── 绑定更新预览 ──
        self.spin_count.valueChanged.connect(self._update_preview)
        self.spin_layers.valueChanged.connect(self._update_preview)
        self.spin_layers_per_io.valueChanged.connect(self._update_preview)
        self.spin_start_col.valueChanged.connect(self._update_preview)
        self.spin_step.valueChanged.connect(self._update_preview)
        self.edit_ip.textChanged.connect(self._update_preview)

        self._update_preview()

    # ---------------------------------------------------------------- #
    #  预览
    # ---------------------------------------------------------------- #
    def _update_preview(self):
        count = self.spin_count.value()
        layers = self.spin_layers.value()
        per_io = self.spin_layers_per_io.value()
        start_col = self.spin_start_col.value()
        step = self.spin_step.value()
        base_ip = self.edit_ip.text().strip()

        io_per_device = (layers + per_io - 1) // per_io  # ceil
        total_io = count * io_per_device

        lines = [f"将新增 {count} 台设备，共 {total_io} 个 IO 板"]

        if not self._is_valid_ip(base_ip):
            lines.append("⚠ 请输入有效的 IP 地址")
            self.lbl_preview.setText("\n".join(lines))
            return

        parts = base_ip.split(".")
        prefix = ".".join(parts[:3])
        octet = int(parts[3])

        max_display = min(count, 10)
        for i in range(max_display):
            col_start = start_col + i * step
            col_end = col_start + 1
            ip_start = octet
            ip_end = octet + io_per_device - 1
            lines.append(
                f"  #{i + 1}: 列{col_start}-{col_end}, "
                f"{layers}层, IO板IP: .{ip_start}-.{ip_end}"
            )
            octet += io_per_device

        if count > max_display:
            remaining_io = (count - max_display) * io_per_device
            lines.append(f"  ... 共 {count} 台，剩余 {remaining_io} 个 IO 板")

        # 检查 IP 是否超范围
        total_octets = total_io
        final_octet = int(base_ip.split(".")[3]) + total_octets - 1
        if final_octet > 255:
            lines.append(f"⚠ IP 超出范围: 最后一个 IP 末段为 {final_octet} (>255)")

        self.lbl_preview.setText("\n".join(lines))

    # ---------------------------------------------------------------- #
    #  确定
    # ---------------------------------------------------------------- #
    def _on_accept(self):
        count = self.spin_count.value()
        layers = self.spin_layers.value()
        per_io = self.spin_layers_per_io.value()
        start_col = self.spin_start_col.value()
        step = self.spin_step.value()
        base_ip = self.edit_ip.text().strip()

        if not self._is_valid_ip(base_ip):
            QMessageBox.warning(self, "IP 格式错误", "请输入有效的 IP 地址（如 192.168.0.120）")
            return

        parts = base_ip.split(".")
        prefix = ".".join(parts[:3])
        octet = int(parts[3])

        io_per_device = (layers + per_io - 1) // per_io
        final_octet = octet + count * io_per_device - 1
        if final_octet > 255:
            QMessageBox.warning(
                self, "IP 超限",
                f"IP 末段将达到 {final_octet}，超出 255 最大范围，请调小数量或提高起始 IP")
            return

        self.result_devices = []
        for i in range(count):
            dev = Device(
                start_column=start_col + i * step,
                layer_count=layers,
                layers_per_io=per_io,
            )
            dev.io_ips = [f"{prefix}.{octet + j}" for j in range(dev.io_count)]
            octet += dev.io_count
            self.result_devices.append(dev)

        self.accept()

    @staticmethod
    def _is_valid_ip(ip: str) -> bool:
        parts = ip.split(".")
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(p) <= 255 for p in parts)
        except ValueError:
            return False
