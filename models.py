"""数据模型定义"""
import math
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Device:
    """单台设备（占 2 列，N 层）"""
    name: str = ""
    side: str = "left"
    start_column: int = 1
    layer_count: int = 3
    layers_per_io: int = 2
    io_ips: list = field(default_factory=list)

    @property
    def io_count(self) -> int:
        """IO 板数量 = ceil(层数 / 每IO板层数)"""
        return math.ceil(self.layer_count / self.layers_per_io)

    @property
    def end_column(self) -> int:
        return self.start_column + 1

    def __post_init__(self):
        if not self.io_ips:
            self.io_ips = [""] * self.io_count


class SideConfig:
    """一侧（左排或右排）配置"""
    def __init__(self, side: str):
        self.side = side
        self.devices: list[Device] = []
        self.is_ab = (side == "left")
        self.ip_mirror = False
        self.ipmap_mode = 1
        self.column_base = 1
        self.colum_map_mode = 0  # 列映射模式 0-列号连续 1-插入工装架子(跳空列)
        self.insert_colum_idx = 0  # colum_map_mode非0有效: 跳空首列列号
        self.insert_colum_num = 0  # colum_map_mode非0有效: 跳空列数量
        self._manual_base_ip: str = ""
        self._host_ip: str = ""

    @property
    def total_io_boards(self) -> int:
        return sum(d.io_count for d in self.devices)

    @property
    def total_rows(self) -> int:
        if not self.devices:
            return 0
        return max(d.layer_count for d in self.devices)

    @property
    def total_columns(self) -> int:
        if not self.devices:
            return 0
        min_col = min(d.start_column for d in self.devices)
        max_col = max(d.end_column for d in self.devices)
        return max_col - min_col + 1

    @property
    def base_ip(self) -> str:
        """所有设备 IO 板 IP 中最小者"""
        all_ips = []
        for d in self.devices:
            for ip in d.io_ips:
                if ip and self._is_valid_ip(ip):
                    all_ips.append(ip)
        if not all_ips:
            return "192.168.0.1"
        return sorted(all_ips, key=self._ip_sort_key)[0]

    def auto_assign_ips(self, base_ip: str = ""):
        """按列号排序后从基地址递增分配所有 IO 板 IP"""
        if base_ip:
            self._manual_base_ip = base_ip
        else:
            base_ip = self._manual_base_ip or "192.168.0.120"

        if not self._is_valid_ip(base_ip):
            return

        parts = base_ip.split(".")
        base_octet = int(parts[3])
        prefix = ".".join(parts[:3])

        # ip_mirror=True 时从最后一列往前分配（按列号降序排列）
        sorted_devices = sorted(self.devices, key=lambda d: d.start_column,
                                reverse=self.ip_mirror)
        idx = 0
        for d in sorted_devices:
            d.io_ips = []
            for _ in range(d.io_count):
                d.io_ips.append(f"{prefix}.{base_octet + idx}")
                idx += 1

    @staticmethod
    def _is_valid_ip(ip: str) -> bool:
        parts = ip.split(".")
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(p) <= 255 for p in parts)
        except ValueError:
            return False

    @staticmethod
    def _ip_sort_key(ip: str) -> tuple:
        try:
            return tuple(int(p) for p in ip.split("."))
        except ValueError:
            return (999, 999, 999, 999)


class GlobalConfig:
    """全局参数"""
    def __init__(self):
        self.app_type = 11
        self.rgv_cfg_mode = 0
        self.rs485_0 = 3
        self.rs485_1 = 3
        self.issync_stacker_reg = 0  # 是否同步从 stacker 获得的信号 0-不同步 1-同步
        self.mask_iobrd_idxs: list[int] = []  # 被屏蔽的 IO 板全局索引列表

    @property
    def mask_iobrd_count(self) -> int:
        """屏蔽 IO 板数量 = len(mask_iobrd_idxs)"""
        return len(self.mask_iobrd_idxs)

    @mask_iobrd_count.setter
    def mask_iobrd_count(self, val: int):
        """兼容旧接口：直接设置数量时无效（由 idxs 决定）"""
        pass


class ProjectInfo:
    """产线信息"""
    def __init__(self):
        self.line_name = "L26"
        self.device_type = "化成机"
        self.gateway_ip = "192.168.0.220"

    @staticmethod
    def is_valid_ip(ip: str) -> bool:
        parts = ip.split(".")
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(p) <= 255 for p in parts)
        except ValueError:
            return False
