@echo off
REM Check if environment exists
conda env list | findstr /C:"sprih" >nul
IF ERRORLEVEL 1 (
    echo Creating conda environment 'sprih'...
    conda create -n sprih python=3.11 -y
    call conda activate sprih
    echo Installing dependencies...
    pip install -r requirements.txt
) ELSE (
    echo Environment 'sprih' already exists.
    call conda activate sprih
)

echo Running pipeline...
python main.py

pause
