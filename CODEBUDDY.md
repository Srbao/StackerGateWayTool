# CODEBUDDY.md This file provides guidance to CodeBuddy when working with code in this repository.

# 堆垛机互锁工装配置工具 (StackerGateWayConfTool)

基于 PyQt5 的 Windows 桌面工具，用于可视化编辑化成/分容设备的堆垛机互锁工装布局，并导入/导出 ATTRI 配置文件（网关下发格式）。

## 常用命令

```powershell
# 首次搭建环境（创建 venv、装 PyQt5、编译 UI）
setup.bat

# 运行程序
.\venv\Scripts\activate
python main.py

# 修改 .ui 文件后重新编译（ui/designer/*.ui -> ui/generated/*.py）
python build_ui.py

# 打包 EXE（onedir，输出 dist\StackerGateWayConfTool\）
build_exe.bat
```

- 本项目没有配置测试框架和 linter，无测试命令。
- 依赖见 `requirements.txt`（PyQt5、pyinstaller），无其他第三方依赖；ATTRI/Excel 处理均为纯手写解析，不依赖 openpyxl。
- Git 远程为 `git@github.com:Srbao/StackerGateWayTool.git`（SSH），主分支 `main`，提交时执行 `git add .` → `git commit` → `git push origin main`。

## 架构

三层分离，Qt 仅存在于 `ui/`，核心逻辑可独立测试：

1. **数据模型 `models.py`**（纯 Python，无 Qt）：
   - `Device`：单台设备占 2 列 N 层，`io_count = ceil(layer_count / layers_per_io)`；`io_ips` 长度必须与 io_count 一致。
   - `SideConfig`：一排（left/right）设备集合。`auto_assign_ips()` 按列号排序从基地址递增分配 IP，`ip_mirror=True` 时改为按列号降序（从最后一列往前分配）；`base_ip` 为该排所有 IO 板 IP 的最小值（用于导出）。`is_ab` 固定 left=True。
   - `GlobalConfig`：全局参数，`app_type=11` 是堆垛机应用的固定标识；`mask_iobrd_idxs` 存被屏蔽 IO 板的全局索引（跨左右排统一编号）。
   - `ProjectInfo`：产线信息（线号/设备类型/网关 IP）。

2. **ATTRI 序列化 `attri_generator.py` / `attri_importer.py`**（纯文本解析，无 Qt）：
   - ATTRI 文件为分 page 的自定义文本格式：`secX_name/type/len/val`，数值用 `#` 连接，IP 写作 `192#168#0#120`，`;;mlu8` 注释行记录参数含义。生成器严格按参考文件格式产出 5 个 page（page-2 为屏蔽 IO 板索引分 4 组×16 个）。
   - `is_stacker_attri()` 通过 `sec1_val` 首段是否为 11 快速识别本工具的文件；导入时 `_generate_devices()` 从排级参数（列数/层数/IO 板数）反推每台设备的 `layers_per_io` 并生成设备列表（IP 留空，由调用方重新分配）。
   - 修改生成格式时，务必对照仓库根目录的参考文件 `HD_化成_192_168_0_220_互锁工装配置_L26.attri`，格式必须逐字节兼容（分页、sec 编号、注释缩进都是协议的一部分）。

3. **UI 层 `ui/`**：
   - UI 编译管线：Qt Designer 源文件在 `ui/designer/*.ui`，经 `build_ui.py` 调 `pyuic5` 生成 `ui/generated/ui_*.py`。**不要手改 generated 下的文件**；改 .ui 后重跑 `python build_ui.py`。注意 `build_ui.py` 的 `UI_FILES` 映射当前未包含 `device_card.ui`（但 generated 里已有 `ui_device_card.py`），编辑 device_card.ui 后需手动补映射或用 pyuic5 编译。
   - `main_window.py`：主窗口，组合四个子面板——`ProjectInfoPanel`（项目信息+导入/导出）、`DevicePanel`（left/right 各一）、`SettingsPanel`。面板通过 `_embed()` 嵌入 generated UI 的占位 widget 中。
   - 信号驱动：子面板发信号（`import_clicked`/`export_clicked`/`save_as_clicked`/`config_selected`/`device_changed` 等），MainWindow 统一编排。左右两个 DevicePanel 的 `device_changed` 都连到 `_on_device_changed`，因为屏蔽 IO 板对话框依赖两侧设备列表（全局索引）。
   - 其他组件：`device_dialog.py`（单设备编辑）、`device_batch_dialog.py`（批量增删）、`mask_iobrd_dialog.py`（屏蔽 IO 板）、`device_card_widget.py`+`flow_layout.py`（流式设备卡片）、`settings_panel.py`（全局参数）。
   - 全局 QSS（Fusion 风格）和窗口标题版本号在 `main.py`；版本变更记录（CHANGELOG 常量）在 `main_window.py` 顶部，发版时两处都要更新。
   - 持久化用 `QSettings("StackerGateWayTool", "Config")`：记住上次配置文件路径，启动时 `_auto_load_last_config()` 自动恢复；支持窗口级拖拽 `.attri` 文件导入。

## 开发要点

- 设备布局的核心不变量：每台设备占 2 列；左右排各自独立分配 IP；屏蔽索引是跨两排的全局序号（生成 page-2 时按 4 组×16 展开）。
- 导入是"重建"而非"还原"：设备名称等 UI 层信息会丢失，仅恢复布局与排级参数，IP 由 `auto_assign_ips()` 重新分配。
- 打包脚本排除了大量 Qt 子模块以减小体积，新增依赖 Qt 其他模块（如 QtSerialPort）时需同步调整 `build_exe.bat`。
