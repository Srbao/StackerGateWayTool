"""ATTRI 配置文件生成器 —— 严格按参考文件格式生成 5 个 page"""

from models import ProjectInfo, GlobalConfig, SideConfig


# ====================== ATTRI 文件模板 ======================

HEADER = """\
;;支持的数据类型:
;;u8 ,无符号8bit数据
;;s8,有符号8bit数据类型
;;u16 ,无符号16bit数据
;;s16,有符号16bit数据类型
;;u32 ,无符号32bit数据
;;s32,有符号32bit数据类型
;;float,单精度浮点数，32bit

;;page-x:
;;参数按页划分，每页大小64byte，参数不够一页的，在转换时填充0xFF
;;页按顺序递增，只是通讯的最小单位，一次发送x个page参数,页并无实际意义

       ;;secx_name:
;;参数段名字，可写可不写，

;;secx_type:
;;参数段类型，即转换文件时，按类型。解析后面的
	;;secx_len:
	;;参数长度，单位byte，长度/数据类型的长度=数值的个数，
	;;secx_val：
	;;参数数值，即需要下发配置值，按顺序转换val，打包数据，
;;有多个数值的格式 secx_val=dat1#dat2#datn]；用#连接每个参数
"""


def _ip_to_val(ip: str) -> str:
    """将点分 IP 转为 # 分隔格式，如 192.168.0.120 -> 192#168#0#120"""
    parts = ip.split(".")
    if len(parts) != 4:
        return "0#0#0#0"
    return "#".join(parts)


def _side_cfg_to_sec(name: str, side: str, cfg: SideConfig) -> str:
    """生成一侧（左/右）配置段"""
    cols = cfg.total_columns
    rows = cfg.total_rows
    mirror = 1 if cfg.ip_mirror else 0
    is_ab = 1 if cfg.is_ab else 0
    iobrd_cnt = cfg.total_io_boards

    sec_val = (
        f"{cols}#{rows}#{mirror}#{is_ab}#"
        f"{cfg.ipmap_mode}#{iobrd_cnt}#{cfg.column_base}#{cfg.colum_map_mode}#"
        f"{cfg.insert_colum_idx}#{cfg.insert_colum_num}#0#0"
    )

    comment = f";;mlu8 {side}_colum_cnt={cols};     //{side}排列数量\n"
    comment += f";;mlu8 {side}_row_cnt={rows};\t\t //{side}排行数量\n"
    comment += f";;mlu8 {side}_ip_mirror={mirror};\t //{side}排ip是否镜像(起始ip是最后一列的地址)\n"
    comment += f";;mlu8 {side}_is_AB={is_ab};\t     //列号是否从左到右\n\n"
    comment += (
        f";;mlu8 {side}_ipmap_mode={cfg.ipmap_mode};\t   "
        f"//{side}排库位和IO板IP地址映射模型，0-标准2x2偶数层 1-标准2x2奇数层  9-标准2x4库位基数层\n"
    )
    comment += f";;mlu8 {side}_iobrd_cnt={iobrd_cnt};\t   //{side}排io板数量\n"
    comment += f";;mlu8 {side}_colum_base={cfg.column_base};      //{side}排起始列号\n"
    comment += (
        f";;mlu8 {side}_colum_map_mode={cfg.colum_map_mode};  "
        f"//{side}排列映射模式，用于应对一些项目中，堆垛机管理的列号不连续的问题。 "
        f"0-列号连续 1-插入工装架子,具体由{side}_insert_colum_idx和{side}_insert_colum_num决定\n"
    )
    comment += (
        f";;mlu8 {side}_insert_colum_idx={cfg.insert_colum_idx}; "
        f"//{side}_colum_map_mode非0有效,指示{side}排跳空首列列号(现场跳空的首个列号)\n"
    )
    comment += (
        f";;mlu8 {side}_insert_colum_num={cfg.insert_colum_num}; "
        f"//{side}_colum_map_mode非0有效,指示{side}排跳空列数量\n"
    )
    comment += ";;mlu8 u8_rsv[2]=0;             //保留\n"

    lines = [
        comment.rstrip(),
        f"sec{2 if side == 'left' else 3}_name={name};",
        f"sec{2 if side == 'left' else 3}_type=u8;",
        f"sec{2 if side == 'left' else 3}_len=12;   \t\t\t\t\t\t\t  ",
        f"sec{2 if side == 'left' else 3}_val={sec_val};",
    ]
    return "\n".join(lines)


def _generate_page2(mask_iobrd_idxs: list[int]) -> str:
    """将屏蔽 IO 板索引列表分 4 组（每组最多 16 个）生成 page-2

    Args:
        mask_iobrd_idxs: 被屏蔽的 IO 板全局索引列表

    Returns:
        [page-2] 段字符串
    """
    groups = []
    for g in range(4):
        start = g * 16
        group_vals = mask_iobrd_idxs[start:start + 16]
        # 不足 16 个的用 0 填充
        padded = (group_vals + [0] * 16)[:16]
        groups.append("#".join(str(v) for v in padded))

    return f"""\
[page-2]
;;sec1--mask_iobrd_cfg0
sec1_name=mask_iobrd_idxs_group0;
sec1_type=u8;
sec1_len=16;
sec1_val={groups[0]}

;;sec2--mask_iobrd_cfg1
sec2_name=mask_iobrd_idxs_group1;
sec2_type=u8;
sec2_len=16;
sec2_val={groups[1]}

;;sec3--mask_iobrd_cfg2
sec3_name=mask_iobrd_idxs_group2;
sec3_type=u8;
sec3_len=16;
sec3_val={groups[2]}

;;sec4--mask_iobrd_cfg3
sec4_name=mask_iobrd_idxs_group3;
sec4_type=u8;
sec4_len=16;
sec4_val={groups[3]}

"""


def generate_attri(
    project: ProjectInfo,
    global_cfg: GlobalConfig,
    left_cfg: SideConfig,
    right_cfg: SideConfig,
) -> str:
    """生成完整 ATTRI 文件内容

    Args:
        project: 产线信息
        global_cfg: 全局参数
        left_cfg: 左排配置
        right_cfg: 右排配置

    Returns:
        完整的 .attri 文件字符串
    """

    # ---------- Page-1 ----------
    # sec1 - 基本配置
    sec1_base_val = (
        f"{global_cfg.app_type}#{global_cfg.rgv_cfg_mode}#"
        f"{global_cfg.rs485_0}#{global_cfg.rs485_1}#"
        f"{global_cfg.issync_stacker_reg}#0#0#0"
    )

    sync_flag = 1 if global_cfg.issync_stacker_reg else 0

    sec1 = f"""\
;;sec1--基本配置
;;mlu8 appType={global_cfg.app_type}; \t\t//11 固定为堆垛机应用 11
;;mlu8 rgv_cfg_mode={global_cfg.rgv_cfg_mode};  //配置模式 目前未用，默认为0
;;mlu8 rs485_0={global_cfg.rs485_0};       //uart配置0-9600 1-19200 2-38400 3 115200
;;mlu8 rs485_1={global_cfg.rs485_1};       //uart配置0-9600 1-19200 2-38400 3 115200
;;mlu8 issync_stacker_reg={sync_flag};     //是否同步从stacker获得的信号 0-不同步 1-同步
;;mlu8 u8_rsv*3=0;
sec1_name=basecfg;
sec1_type=u8;
sec1_len=8;
sec1_val={sec1_base_val};"""

    # sec2 - 左排配置
    sec2 = _side_cfg_to_sec("left_cfg", "left", left_cfg)

    # sec3 - 右排配置
    sec3 = _side_cfg_to_sec("right_cfg", "right", right_cfg)

    # sec4 - IP 基地址
    left_ip_val = _ip_to_val(left_cfg.base_ip)
    right_ip_val = _ip_to_val(right_cfg.base_ip)

    sec4 = f"""\
;;sec4--ip基地址配置
;;mlu32 left_ip_base; //左排ip基地址
;;mlu32 left_ip_base; //右排ip基地址
sec4_name=base_ip;
sec4_type=u8;
sec4_len=8;
sec4_val={left_ip_val}#{right_ip_val};"""

    # sec5 - IO板强制屏蔽
    mask_count = global_cfg.mask_iobrd_count
    sec5 = f"""\
;;sec5--io板强制屏蔽
;;mlu8 mask_iobrd_cnt={mask_count}; //屏蔽IO板数量
;;mlu8 u8_rsv*3=0;	
sec5_name=mask_iobrd;
sec5_type=u8;
sec5_len=4;
sec5_val={mask_count}#0#0#0;"""

    # sec6 - 保留
    sec6 = """\
sec6_name=u8_reserv;
sec6_type=u8;
sec6_len=20;
sec6_val=0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0;"""

    page1 = f"[page-1]\n{sec1}\n\n{sec2}\n\n{sec3}\n\n{sec4}\n\n{sec5}\n\n{sec6}\n"

    # ---------- Page-2 (屏蔽IO板索引) ----------
    page2 = _generate_page2(global_cfg.mask_iobrd_idxs)

    # ---------- Page-3 ----------
    page3 = """\
[page-3]
;;sec1--保留
sec1_name=page_rsvd;
sec1_type=u32;
sec1_len=64;
sec1_val=0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0

"""

    # ---------- Page-4 ----------
    page4 = """\
[page-4]
;;sec1--保留
sec1_name=page_rsvd;
sec1_type=u32;
sec1_len=64;
sec1_val=0#0#0#0#0#0#0#0#0#0#0#0#0#0#0#0

"""

    # ---------- Page-5 ----------
    page5 = """\
[page-5]
;;sec1--保留
sec1_name=page_rsvd;
sec1_type=u32;
sec1_len=56;
sec1_val=0#0#0#0#0#0#0#0#0#0#0#0#0#0

;;sec2--结束标志
sec2_name=endflag;
sec2_type=u32;
sec2_len=8;
sec2_val=123456#654321
"""

    return HEADER + page1 + page2 + page3 + page4 + page5


def generate_and_save(
    filepath: str,
    project: ProjectInfo,
    global_cfg: GlobalConfig,
    left_cfg: SideConfig,
    right_cfg: SideConfig,
) -> str:
    """生成 ATTRI 内容并保存到文件

    Returns:
        生成的文件路径
    """
    content = generate_attri(project, global_cfg, left_cfg, right_cfg)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath
