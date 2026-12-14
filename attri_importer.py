"""ATTRI 配置文件导入解析器"""

import math
import os
import re
from models import Device, SideConfig


def _parse_sec_val(content: str, sec_name: str) -> str:
    """提取指定 section 的 secX_val 值"""
    pattern = rf'{sec_name}_val=([^;\n]*)'
    m = re.search(pattern, content)
    return m.group(1).strip() if m else ""


def _ip_from_val(val: str) -> str:
    """将 # 分隔的 IP 值转为点分形式: 192#168#0#120 -> 192.168.0.120"""
    parts = val.split("#")
    if len(parts) >= 4:
        return ".".join(parts[:4])
    return ""


def _generate_devices(
    column_cnt: int,
    row_cnt: int,
    iobrd_cnt: int,
    column_base: int,
    side: str,
) -> list[Device]:
    """根据 ATTRI 排级参数自动生成设备列表

    Args:
        column_cnt:  总列数（每台设备占 2 列）
        row_cnt:     层数
        iobrd_cnt:   该排总 IO 板数量
        column_base: 起始列号
        side:        "left" / "right"

    Returns:
        Device 列表，列号递增，IP 留空（由调用方统一分配）
    """
    if column_cnt < 2 or row_cnt < 1 or iobrd_cnt < 1:
        return []

    device_count = column_cnt // 2  # 每台设备占 2 列
    if device_count == 0:
        return []

    io_per_device = iobrd_cnt // device_count
    if io_per_device == 0:
        io_per_device = 1

    # 反推 layers_per_io: ceil(layer_count / lpi) = io_per_device
    layers_per_io = max(1, math.ceil(row_cnt / io_per_device))

    devices = []
    for i in range(device_count):
        dev = Device(
            name="",
            side=side,
            start_column=column_base + i * 2,
            layer_count=row_cnt,
            layers_per_io=layers_per_io,
            io_ips=[""] * io_per_device,
        )
        devices.append(dev)
    return devices


def is_stacker_attri(filepath: str) -> bool:
    """快速判断 .attri 文件是否为堆垛机应用 (appType=11)

    仅读取 sec1_val 第一段，避免完整解析。
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        val = _parse_sec_val(content, "sec1")
        if not val:
            return False
        parts = val.split("#")
        return len(parts) > 0 and parts[0] == "11"
    except Exception:
        return False


def list_stacker_attris(directory: str) -> list:
    """扫描目录下所有 appType=11 的 .attri 文件

    Args:
        directory: 要扫描的目录路径

    Returns:
        堆垛机 .attri 文件的完整路径列表
    """
    result = []
    if not os.path.isdir(directory):
        return result
    for fname in sorted(os.listdir(directory)):
        if not fname.endswith(".attri"):
            continue
        fp = os.path.join(directory, fname)
        if os.path.isfile(fp) and is_stacker_attri(fp):
            result.append(fp)
    return result


def _parse_page2_mask_idxs(content: str, mask_iobrd_count: int) -> list[int]:
    """解析 page-2 中 4 组屏蔽 IO 板索引

    Args:
        content: .attri 文件完整内容
        mask_iobrd_count: page-1 sec5 中的屏蔽数量（用于区分真实值/填充0）

    Returns:
        所有屏蔽索引列表（已排序去重）
    """
    if mask_iobrd_count <= 0:
        return []

    # 提取 page-2 段（[page-2] 到下一个 [page 或文件尾）
    m = re.search(r'\[page-2\](.*?)(?:\[page-\d+\]|\Z)', content, re.DOTALL)
    if not m:
        return []
    page2_content = m.group(1)

    # 收集所有 64 个值（4 组 × 16）
    all_vals = []
    for g in range(1, 5):
        val = _parse_sec_val(page2_content, f"sec{g}")
        if val:
            for s in val.split("#"):
                try:
                    all_vals.append(int(s.strip()))
                except ValueError:
                    all_vals.append(0)

    # 取前 mask_iobrd_count 个为真实值
    return sorted(set(all_vals[:mask_iobrd_count]))


def import_attri(filepath: str) -> dict:
    """解析 .attri 文件，返回配置数据字典

    Returns:
        {
            "filename": str,          # 建议文件名
            "rs485_0": int,           # RS485_0 配置值
            "rs485_1": int,           # RS485_1 配置值
            "mask_iobrd_count": int,  # 屏蔽IO板数量
            "left_config": SideConfig,  # 左排配置
            "right_config": SideConfig, # 右排配置
        }
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 建议文件名 = 原始文件名去掉后缀
    basename = os.path.splitext(os.path.basename(filepath))[0]

    # ── 解析 sec1 (基本配置) ──
    sec1 = _parse_sec_val(content, "sec1")
    sec1_parts = sec1.split("#")
    rs485_0 = int(sec1_parts[2]) if len(sec1_parts) > 2 else 3
    rs485_1 = int(sec1_parts[3]) if len(sec1_parts) > 3 else 3
    issync_stacker_reg = int(sec1_parts[4]) if len(sec1_parts) > 4 else 0

    # ── 解析 sec2 (左排配置) ──
    sec2 = _parse_sec_val(content, "sec2")
    sec2_parts = sec2.split("#")
    left_cfg = SideConfig("left")
    left_cols = 0
    left_rows = 0
    left_iobrd_cnt = 0
    if len(sec2_parts) >= 8:
        # cols#rows#mirror#is_ab#ipmap_mode#iobrd_cnt#column_base#colum_map_mode#...
        left_cols = int(sec2_parts[0])
        left_rows = int(sec2_parts[1])
        left_cfg.is_ab = sec2_parts[3] == "1"
        left_cfg.ip_mirror = sec2_parts[2] == "1"
        left_cfg.ipmap_mode = int(sec2_parts[4])
        left_iobrd_cnt = int(sec2_parts[5])
        left_cfg.column_base = int(sec2_parts[6])
        left_cfg.colum_map_mode = int(sec2_parts[7]) if len(sec2_parts) > 7 else 0
        # 跳空列参数（colum_map_mode 非 0 时有效）
        left_cfg.insert_colum_idx = int(sec2_parts[8]) if len(sec2_parts) > 8 else 0
        left_cfg.insert_colum_num = int(sec2_parts[9]) if len(sec2_parts) > 9 else 0

        # 自动生成左排设备
        left_cfg.devices = _generate_devices(
            left_cols, left_rows, left_iobrd_cnt,
            left_cfg.column_base, "left"
        )

    # ── 解析 sec3 (右排配置) ──
    sec3 = _parse_sec_val(content, "sec3")
    sec3_parts = sec3.split("#")
    right_cfg = SideConfig("right")
    if len(sec3_parts) >= 8:
        right_cols = int(sec3_parts[0])
        right_rows = int(sec3_parts[1])
        right_cfg.is_ab = sec3_parts[3] == "1"
        right_cfg.ip_mirror = sec3_parts[2] == "1"
        right_cfg.ipmap_mode = int(sec3_parts[4])
        right_iobrd_cnt = int(sec3_parts[5])
        right_cfg.column_base = int(sec3_parts[6])
        right_cfg.colum_map_mode = int(sec3_parts[7]) if len(sec3_parts) > 7 else 0
        # 跳空列参数（colum_map_mode 非 0 时有效）
        right_cfg.insert_colum_idx = int(sec3_parts[8]) if len(sec3_parts) > 8 else 0
        right_cfg.insert_colum_num = int(sec3_parts[9]) if len(sec3_parts) > 9 else 0

        # 自动生成右排设备
        right_cfg.devices = _generate_devices(
            right_cols, right_rows, right_iobrd_cnt,
            right_cfg.column_base, "right"
        )

    # ── 解析 sec4 (IP基地址) ──
    sec4 = _parse_sec_val(content, "sec4")
    sec4_parts = sec4.split("#")
    if len(sec4_parts) >= 8:
        left_ip_base = _ip_from_val("#".join(sec4_parts[:4]))
        right_ip_base = _ip_from_val("#".join(sec4_parts[4:8]))

        # 自动分配所有 IO 板 IP（按列号排序后从基地址递增）
        if left_cfg.devices:
            left_cfg.auto_assign_ips(left_ip_base)
        if right_cfg.devices:
            right_cfg.auto_assign_ips(right_ip_base)

    # ── 解析 sec5 (屏蔽IO板) ──
    sec5 = _parse_sec_val(content, "sec5")
    sec5_parts = sec5.split("#")
    mask_iobrd_count = int(sec5_parts[0]) if sec5_parts else 0

    # ── 解析 page-2 屏蔽 IO 板索引 ──
    mask_iobrd_idxs = _parse_page2_mask_idxs(content, mask_iobrd_count)

    return {
        "filename": basename,
        "rs485_0": rs485_0,
        "rs485_1": rs485_1,
        "issync_stacker_reg": issync_stacker_reg,
        "mask_iobrd_count": mask_iobrd_count,
        "mask_iobrd_idxs": mask_iobrd_idxs,
        "left_config": left_cfg,
        "right_config": right_cfg,
    }
