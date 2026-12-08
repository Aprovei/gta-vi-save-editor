@echo off
cd /d "%~dp0"
echo Instalando dependencias...
python -m pip install -r requirements.txt
echo.
echo Gerando AmericasSaveEditor.exe ...
python -m PyInstaller --noconfirm --clean --windowed --onefile ^
  --name "AmericasSaveEditor" ^
  --add-data "names;names" ^
  --add-data "assets;assets" ^
  --add-data "saveeditor.png;." ^
  --add-data "saveeditor.ico;." ^
  --add-data "bg_leonida.png;." ^
  --icon "saveeditor.ico" ^
  --hidden-import customtkinter ^
  --hidden-import model ^
  --hidden-import codec ^
  --hidden-import i18n ^
  --hidden-import icons ^
  editor.py
echo.
if exist "dist\AmericasSaveEditor.exe" (
  echo Pronto: dist\AmericasSaveEditor.exe
) else (
  echo Falha ao gerar o EXE.
)
pause
