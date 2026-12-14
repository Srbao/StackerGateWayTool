"""pyuic5 编译脚本 —— 将 ui/designer/*.ui 转为 ui/generated/*.py"""
import os
import subprocess
import sys

DESIGNER_DIR = os.path.join(os.path.dirname(__file__), "ui", "designer")
GENERATED_DIR = os.path.join(os.path.dirname(__file__), "ui", "generated")

UI_FILES = {
    "main_window.ui": "ui_main_window.py",
    "project_info.ui": "ui_project_info.py",
    "device_panel.ui": "ui_device_panel.py",
    "device_dialog.ui": "ui_device_dialog.py",
    "settings_panel.ui": "ui_settings_panel.py",
}


def build_all():
    os.makedirs(GENERATED_DIR, exist_ok=True)

    for ui_file, py_file in UI_FILES.items():
        ui_path = os.path.join(DESIGNER_DIR, ui_file)
        py_path = os.path.join(GENERATED_DIR, py_file)

        if not os.path.exists(ui_path):
            print(f"[跳过] 找不到 {ui_path}")
            continue

        cmd = [sys.executable, "-m", "PyQt5.uic.pyuic", ui_path, "-o", py_path]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print(f"[OK] {ui_file} -> generated/{py_file}")
        else:
            print(f"[失败] {ui_file}: {result.stderr.strip()}")

    # Create __init__.py in generated/
    init_path = os.path.join(GENERATED_DIR, "__init__.py")
    if not os.path.exists(init_path):
        with open(init_path, "w") as f:
            f.write("")


if __name__ == "__main__":
    build_all()
    print("\n编译完成！")
