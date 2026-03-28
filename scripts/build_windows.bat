@echo off
setlocal

if not exist dist mkdir dist

pyinstaller --noconfirm --clean --onefile --windowed --name smart-eye --add-data "smart eye icon;smart eye icon" main.py
if errorlevel 1 (
	echo PyInstaller build failed.
	exit /b 1
)

set ISCC_PATH=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
if exist "%ISCC_PATH%" (
	"%ISCC_PATH%" scripts\windows_setup.iss
) else (
	echo Inno Setup not found. Skipping installer generation.
	echo Install Inno Setup 6 to build a Windows setup executable.
)

endlocal
