"""屏蔽 IO 板编辑对话框 —— 按设备分组选择要屏蔽的 IO 板"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QCheckBox,
    QScrollArea, QWidget, QLabel, QDialogButtonBox, QFrame,
)
from PyQt5.QtCore import Qt
from models import SideConfig


class MaskIobrdDialog(QDialog):
    """屏蔽 IO 板配置对话框

    按设备分组展示所有 IO 板，勾选要屏蔽的板子。
    全局索引顺序：左排 IO → 右排 IO。
    """

    def __init__(
        self,
        left_cfg: SideConfig,
        right_cfg: SideConfig,
        current_idxs: list[int] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._left_cfg = left_cfg
        self._right_cfg = right_cfg
        self._current_idxs = set(current_idxs or [])
        self._checkboxes: dict[int, QCheckBox] = {}  # global_idx -> checkbox
        self._setup_ui()
        self._populate()

    # ------------------------------------------------------------------ #
    def _setup_ui(self):
        self.setWindowTitle("屏蔽 IO 板配置")
        self.resize(700, 520)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # 顶部提示
        hint = QLabel("勾选需要屏蔽的 IO 板（左排索引在前，右排索引在后）")
        hint.setStyleSheet("color:#666; font-size:12px;")
        layout.addWidget(hint)

        # 左排 / 右排 两个区域并排
        sides_layout = QHBoxLayout()
        sides_layout.setSpacing(12)

        sides_layout.addWidget(self._make_side_panel("左排 (A面柜)", self._left_cfg, 0))
        sides_layout.addWidget(self._make_side_panel("右排 (B面柜)", self._right_cfg,
                                                       self._left_cfg.total_io_boards))

        layout.addLayout(sides_layout)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)

        # 底部统计 + 按钮
        bottom = QHBoxLayout()
        self._lbl_selected = QLabel("已选中 0 个 IO 板")
        self._lbl_selected.setStyleSheet("font-weight:bold; font-size:13px;")
        bottom.addWidget(self._lbl_selected)
        bottom.addStretch()

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self._on_accept)
        btn_box.rejected.connect(self.reject)
        bottom.addWidget(btn_box)

        layout.addLayout(bottom)

    def _make_side_panel(self, title: str, cfg: SideConfig, global_offset: int) -> QGroupBox:
        """创建一侧的 IO 板面板"""
        group = QGroupBox(title)
        group.setStyleSheet("QGroupBox{font-weight:bold; font-size:13px; padding-top:16px;}")

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(4)
        container_layout.setContentsMargins(4, 4, 4, 4)

        sorted_devs = sorted(cfg.devices, key=lambda d: d.start_column)
        global_idx = global_offset
        for di, dev in enumerate(sorted_devs):
            # 设备标签
            dev_lbl = QLabel(f"设备{di + 1} (列 {dev.start_column}-{dev.end_column}, {dev.io_count} 个IO板)")
            dev_lbl.setStyleSheet("color:#333; font-size:11px; margin-top:4px;")
            container_layout.addWidget(dev_lbl)

            for io_i in range(dev.io_count):
                ip = dev.io_ips[io_i] if io_i < len(dev.io_ips) else "?"
                cb = QCheckBox(f"IO板{global_idx}  [IP: {ip}]")
                cb.setChecked(global_idx in self._current_idxs)
                cb.stateChanged.connect(self._update_count)
                self._checkboxes[global_idx] = cb
                container_layout.addWidget(cb)
                global_idx += 1

        container_layout.addStretch()
        scroll.setWidget(container)

        vlay = QVBoxLayout(group)
        vlay.setContentsMargins(4, 4, 4, 4)
        vlay.addWidget(scroll)

        return group

    # ------------------------------------------------------------------ #
    def _populate(self):
        self._update_count()

    def _update_count(self):
        cnt = sum(1 for cb in self._checkboxes.values() if cb.isChecked())
        self._lbl_selected.setText(f"已选中 {cnt} 个 IO 板")

    def _on_accept(self):
        self.accept()

    # ------------------------------------------------------------------ #
    @property
    def result_idxs(self) -> list[int]:
        """返回最终选中的屏蔽 IO 板索引列表（已排序）"""
        return sorted(idx for idx, cb in self._checkboxes.items() if cb.isChecked())
