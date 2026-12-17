@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -m pip install -r requirements.txt -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "ZenithProxy启动器" --icon "icon.ico" --collect-data customtkinter "launcher_gui.py"
pause
