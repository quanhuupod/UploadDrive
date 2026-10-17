@echo off
rem Build VideoClone.exe tren Windows. Can Python 3.10+ (ban cai tu python.org, co san tkinter).
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller || goto :error
python -m PyInstaller --noconfirm --onefile --windowed --name VideoClone --collect-all imageio_ffmpeg video_clone_gui.py || goto :error
echo.
echo Xong! File exe nam o: %~dp0dist\VideoClone.exe
pause
exit /b 0
:error
echo Build that bai, xem loi o tren.
pause
exit /b 1
