@echo off
cd /d "%~dp0"
if not exist venv (
    echo Creating virtual environment... first time only
    python -m venv venv
)
echo Installing requirements...
venv\Scripts\python.exe -m pip install -q -r requirements.txt
echo Starting KuryenteWise at http://localhost:8501
venv\Scripts\python.exe -m streamlit run app.py
pause
