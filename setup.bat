@echo off
echo ============================================
echo  堆垛机互锁工装配置工具 - 开发环境搭建
echo ============================================
echo.

REM 创建虚拟环境
if not exist venv (
    echo [1/3] 创建虚拟环境...
    python -m venv venv
) else (
    echo [1/3] 虚拟环境已存在，跳过
)

REM 激活并安装依赖
echo [2/3] 安装依赖 (PyQt5)...
call .\venv\Scripts\activate.bat
pip install PyQt5

echo [3/3] 编译 UI 文件...
python build_ui.py

echo.
echo ============================================
echo  环境搭建完成！运行: python main.py
echo ============================================
pause
