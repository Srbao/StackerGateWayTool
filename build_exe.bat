@echo off
chcp 65001 >nul
echo ============================================
echo   堆垛机互锁工装配置工具 - 打包 EXE
echo ============================================
echo.

REM 激活虚拟环境
if exist .\venv\Scripts\activate.bat (
    call .\venv\Scripts\activate.bat
) else (
    echo [ERROR] 虚拟环境未找到，请先运行 setup.bat
    pause
    exit /b 1
)

REM 安装 PyInstaller（如果未安装）
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [1/2] 安装 PyInstaller...
    pip install pyinstaller
) else (
    echo [1/2] PyInstaller 已安装，跳过
)

echo [2/2] 开始打包...
echo.

pyinstaller ^
    --onedir ^
    --windowed ^
    --clean ^
    --noconfirm ^
    --icon="ui\app.ico" ^
    --add-data="ui\app.ico;ui" ^
    --name="StackerGateWayConfTool" ^
    --optimize=2 ^
    --exclude-module=PyQt5.QtWebEngine ^
    --exclude-module=PyQt5.QtWebEngineCore ^
    --exclude-module=PyQt5.QtWebEngineWidgets ^
    --exclude-module=PyQt5.QtWebChannel ^
    --exclude-module=PyQt5.QtMultimedia ^
    --exclude-module=PyQt5.QtMultimediaWidgets ^
    --exclude-module=PyQt5.QtBluetooth ^
    --exclude-module=PyQt5.QtNfc ^
    --exclude-module=PyQt5.QtSql ^
    --exclude-module=PyQt5.QtTest ^
    --exclude-module=PyQt5.QtXml ^
    --exclude-module=PyQt5.QtXmlPatterns ^
    --exclude-module=PyQt5.QtHelp ^
    --exclude-module=PyQt5.QtLocation ^
    --exclude-module=PyQt5.QtPositioning ^
    --exclude-module=PyQt5.QtQuick ^
    --exclude-module=PyQt5.QtQuickWidgets ^
    --exclude-module=PyQt5.QtSensors ^
    --exclude-module=PyQt5.QtSerialPort ^
    --exclude-module=PyQt5.QtSvg ^
    --hidden-import=PyQt5.sip ^
    --exclude-module=matplotlib ^
    --exclude-module=numpy ^
    --exclude-module=pandas ^
    --exclude-module=scipy ^
    --exclude-module=PIL ^
    --exclude-module=cv2 ^
    --exclude-module=lxml ^
    --exclude-module=sqlalchemy ^
    --exclude-module=pytest ^
    --exclude-module=unittest ^
    --exclude-module=distutils ^
    --exclude-module=setuptools ^
    --exclude-module=pkg_resources ^
    --hidden-import=ui.generated.ui_main_window ^
    main.py

echo.
echo ============================================
echo   打包完成！
echo   输出目录: dist\StackerGateWayTool\
echo ============================================
echo.
pause
