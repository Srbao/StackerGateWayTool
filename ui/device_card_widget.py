"""Device card widget showing layer-to-IO mapping with editable IPs"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QLineEdit, QFrame, QSizePolicy,
    QMenu, QGraphicsDropShadowEffect,
)
from PyQt5.QtGui import QCursor, QColor
from PyQt5.QtCore import Qt
from models import Device


class DeviceCard(QFrame):
    """Single device card with layer-to-IO board mapping table"""

    CARD_STYLE = """
        QFrame#DeviceCard {
            background: #ffffff;
            border: 1px solid #e0e3e8;
            border-radius: 10px;
        }
        QFrame#DeviceCard:hover {
            border: 1px solid #1a73e8;
            background: #fafcff;
        }
    """

    def __init__(self, device: Device, index: int, device_type: str = "化成机",
                 ip_prefix: str = "192.168.0", parent=None):
        super().__init__(parent)
        self.setObjectName("DeviceCard")
        self.setStyleSheet(self.CARD_STYLE)
        self.setMinimumHeight(50)
        self.setContextMenuPolicy(Qt.DefaultContextMenu)
        self._device = device
        self._index = index
        self._device_type = device_type
        self._ip_prefix = ip_prefix
        self._ip_edits = []
        self._callbacks = {}

        # ── 圆角 + 阴影效果 ──
        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(12)
        self._shadow.setXOffset(0)
        self._shadow.setYOffset(2)
        self._shadow.setColor(QColor(0, 0, 0, 30))
        self.setGraphicsEffect(self._shadow)

        self._build_ui()
        self._populate()

    def set_callbacks(self, on_edit=None, on_delete=None):
        self._callbacks["edit"] = on_edit
        self._callbacks["delete"] = on_delete

    # ------------------------------------------------------------------ #
    #  UI construction
    # ------------------------------------------------------------------ #
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 3, 6, 3)
        root.setSpacing(2)

        # ── Header row: badge + name + stats ──
        header = QHBoxLayout()
        header.setSpacing(6)

        self._badge = QLabel()
        self._badge.setFixedSize(22, 22)
        self._badge.setAlignment(Qt.AlignCenter)
        self._badge.setStyleSheet(
            "font-size:10px;font-weight:bold;color:white;"
            "background:#1a73e8;border-radius:11px;"
        )
        header.addWidget(self._badge)

        self._lbl_name = QLabel()
        self._lbl_name.setStyleSheet("font-weight:bold;font-size:12px;")
        header.addWidget(self._lbl_name)

        self._lbl_stats = QLabel()
        self._lbl_stats.setStyleSheet("color:#888;font-size:10px;")
        header.addWidget(self._lbl_stats)

        header.addStretch()

        root.addLayout(header)

        # ── Layer-IO mapping table ──
        self._table_grid = QGridLayout()
        self._table_grid.setSpacing(1)
        self._table_grid.setContentsMargins(0, 2, 0, 0)

        # table header
        hdr_style = "font-weight:bold;color:#555;padding:1px 3px;font-size:11px;"
        lbl_layer = QLabel("层")
        lbl_layer.setStyleSheet(hdr_style)
        lbl_layer.setFixedWidth(24)
        self._table_grid.addWidget(lbl_layer, 0, 0)

        lbl_io = QLabel("IO板")
        lbl_io.setStyleSheet(hdr_style)
        lbl_io.setFixedWidth(36)
        self._table_grid.addWidget(lbl_io, 0, 1)

        lbl_ip = QLabel("IP")
        lbl_ip.setStyleSheet(hdr_style)
        self._table_grid.addWidget(lbl_ip, 0, 2)

        root.addLayout(self._table_grid)

    # ------------------------------------------------------------------ #
    #  Data population
    # ------------------------------------------------------------------ #
    def _populate(self):
        dev = self._device
        idx = self._index

        self._badge.setText(str(idx + 1))

        self._lbl_name.setText(f"列 {dev.start_column}-{dev.end_column}")
        self._lbl_stats.setText(f"{dev.layer_count}层 | IO:{dev.io_count}")

        self._populate_table()

    def _populate_table(self):
        dev = self._device
        grid = self._table_grid

        # clear old data rows (keep header at row 0)
        for i in range(grid.rowCount() - 1, 0, -1):
            for j in range(grid.columnCount()):
                item = grid.itemAtPosition(i, j)
                if item and item.widget():
                    item.widget().deleteLater()
        self._ip_edits.clear()

        # ── 合并算法：将相邻层按相同IO板号分组 ──
        # groups: [(start_layer, end_layer, io_index), ...]  — 从高层到低层
        groups = []
        for layer_num in range(dev.layer_count, 0, -1):
            io_index = (layer_num - 1) // dev.layers_per_io
            if groups and groups[-1][2] == io_index:
                # 与上一组合并（共享同一IO板）
                groups[-1] = (groups[-1][0], layer_num, io_index)
            else:
                groups.append((layer_num, layer_num, io_index))

        # ── 生成合并行 ──
        for row_idx, (start, end, io_idx) in enumerate(groups, start=1):
            # 层号显示：单层为"3"，多层合并为"1-2"
            if start == end:
                layer_text = str(start)
            else:
                # end < start, e.g. start=2, end=1 -> "1-2"
                layer_text = f"{end}-{start}"
            lbl_layer = QLabel(layer_text)
            lbl_layer.setAlignment(Qt.AlignCenter)
            lbl_layer.setFixedWidth(24)
            grid.addWidget(lbl_layer, row_idx, 0)

            lbl_io = QLabel(f"IO{io_idx + 1}")
            lbl_io.setAlignment(Qt.AlignCenter)
            lbl_io.setFixedWidth(36)
            grid.addWidget(lbl_io, row_idx, 1)

            # IP 只显示最后一位
            full_ip = dev.io_ips[io_idx] if io_idx < len(dev.io_ips) else ""
            display_ip = full_ip.split(".")[-1] if "." in full_ip else full_ip

            ip_edit = QLineEdit()
            ip_edit.setMaximumWidth(50)
            ip_edit.setAlignment(Qt.AlignCenter)
            ip_edit.setText(display_ip)
            ip_edit.textChanged.connect(
                lambda text, idx=io_idx: self._on_ip_changed(idx, text)
            )
            grid.addWidget(ip_edit, row_idx, 2)
            self._ip_edits.append((io_idx, ip_edit))

    def _on_ip_changed(self, io_idx: int, text: str):
        text = text.strip()
        if text and "." not in text:
            # 只有最后一位数字 → 自动补全 IP 前缀
            text = f"{self._ip_prefix}.{text}"
        if io_idx < len(self._device.io_ips):
            self._device.io_ips[io_idx] = text

    # ------------------------------------------------------------------ #
    #  Right-click context menu
    # ------------------------------------------------------------------ #
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { padding: 4px; }")
        edit_action = menu.addAction("编辑设备")
        menu.addSeparator()
        delete_action = menu.addAction("删除设备")

        action = menu.exec_(event.globalPos())
        if action == edit_action:
            self._callbacks.get("edit", lambda d: None)(self._device)
        elif action == delete_action:
            self._callbacks.get("delete", lambda d: None)(self._device)

    def refresh(self):
        self._populate()

    @property
    def device(self) -> Device:
        return self._device
