"""设备编辑对话框 —— 仅基本参数，层级IP在主表格中直接编辑"""
from PyQt5.QtWidgets import QDialog
from ui.generated.ui_device_dialog import Ui_Dialog
from models import Device


class DeviceDialog(QDialog):
    """添加/编辑设备的基本参数（起始列、层数、每IO板层数）"""

    def __init__(self, device: Device = None, parent=None):
        super().__init__(parent)
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)
        self.ui.buttonBox.accepted.connect(self.accept)
        self.ui.buttonBox.rejected.connect(self.reject)

        self.result_device = None

        if device:
            self._load_device(device)
            self.setWindowTitle("编辑设备参数")

    def _load_device(self, dev: Device):
        self.ui.spin_start_col.setValue(dev.start_column)
        self.ui.spin_layers.setValue(dev.layer_count)
        self.ui.spin_layers_per_io.setValue(dev.layers_per_io)

    def accept(self):
        start_col = self.ui.spin_start_col.value()
        layers = self.ui.spin_layers.value()
        per_io = self.ui.spin_layers_per_io.value()

        self.result_device = Device(
            name="",
            side="",
            start_column=start_col,
            layer_count=layers,
            layers_per_io=per_io,
        )
        super().accept()
