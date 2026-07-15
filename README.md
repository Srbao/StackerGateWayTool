# 堆垛机互锁工装配置工具 v1.0

基于 PyQt5 开发的堆垛机互锁工装配置桌面工具，用于管理和生成化成/分容设备的 ATTRI 配置文件。

## 功能

- **设备管理**：支持左/右两侧设备的增删改，配置层数、IO 板数等参数
- **IP 自动分配**：根据基地址自动递增分配各设备 IO 板 IP
- **ATTRI 导入**：解析已有 `.attri` 配置文件，还原设备布局
- **ATTRI 生成**：按标准格式生成 5 页 ATTRI 配置文件
- **IP 地址导入**：从 Excel 地址分配表批量导入 IP 信息
- **屏蔽 IO 板**：支持配置需要屏蔽的 IO 板通道
- **打包 EXE**：支持 PyInstaller 打包为独立可执行文件

## 技术栈

- Python 3
- PyQt5 (Fusion 风格)
- PyInstaller

## 快速开始

### 1. 搭建开发环境

```bash
setup.bat
```

该脚本会自动完成：
- 创建 Python 虚拟环境 (`venv/`)
- 安装 PyQt5 依赖
- 编译 UI 文件（`.ui` → Python）

### 2. 运行程序

```bash
venv\Scripts\activate
python main.py
```

### 3. 打包 EXE

```bash
build_exe.bat
```

打包产物输出至 `dist/StackerGateWayConfTool/`。

## 项目结构

```
.
├── main.py                # 程序入口
├── models.py              # 数据模型 (Device, SideConfig, GlobalConfig, ProjectInfo)
├── attri_generator.py     # ATTRI 配置文件生成器
├── attri_importer.py      # ATTRI 配置文件导入解析器
├── build_ui.py            # UI 编译脚本 (.ui → .py)
├── build_exe.bat          # EXE 打包脚本
├── setup.bat              # 开发环境搭建脚本
├── requirements.txt       # Python 依赖
├── StackerGateWayConfTool.spec  # PyInstaller 打包配置
├── ui/
│   ├── app.ico            # 应用图标
│   ├── main_window.py     # 主窗口
│   ├── device_panel.py    # 设备面板
│   ├── device_dialog.py   # 设备编辑对话框
│   ├── device_card_widget.py  # 设备卡片组件
│   ├── device_batch_dialog.py # 批量设备对话框
│   ├── mask_iobrd_dialog.py   # IO 板屏蔽对话框
│   ├── project_info_panel.py  # 项目信息面板
│   ├── settings_panel.py     # 设置面板
│   ├── flow_layout.py        # 流式布局
│   ├── designer/             # Qt Designer .ui 源文件
│   └── generated/            # 编译生成的 Python UI 代码
├── HD_化成_192_168_0_220_互锁工装配置_L26.attri  # 参考 ATTRI 文件
└── HD N2化成 + 分容设备本地IP地址分配表 V1.1-260317(增加排液机).xlsx
```

## 数据模型

| 模型 | 说明 |
|------|------|
| `Device` | 单台设备，占 2 列 N 层，包含名称、侧别、层数、IO 板 IP 等 |
| `SideConfig` | 一侧（左/右）所有设备的配置，管理 IP 自动分配 |
| `GlobalConfig` | 全局参数：应用类型、RGV 模式、RS485 配置、屏蔽 IO 板 |
| `ProjectInfo` | 产线信息：线号、设备类型、网关 IP |
