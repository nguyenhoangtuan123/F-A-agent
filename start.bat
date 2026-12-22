@echo off
rem Sets up the project on first run, then opens AI Finance Agent in the browser.
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
  echo Creating the Python 3.11 environment...
  py -3.11 -m venv .venv
  if errorlevel 1 (
    echo Python 3.11 is required. Install it from https://www.python.org/downloads/ and run this file again.
    pause
    exit /b 1
  )
)

"%PY%" -c "import streamlit, langgraph, langchain_openai, langchain_anthropic, reportlab, openpyxl, plotly" >nul 2>&1
if errorlevel 1 (
  echo Installing dependencies. This can take a few minutes...
  "%PY%" -m pip install --disable-pip-version-check -r requirements.lock.txt
  if errorlevel 1 (
    echo Installation failed. Check the internet connection and the message above.
    pause
    exit /b 1
  )
)

echo Starting AI Finance Agent at http://localhost:8501
echo Close this window to stop the app.
"%PY%" -m streamlit run app.py --server.address=localhost --server.port=8501 --browser.gatherUsageStats=false
if errorlevel 1 pause
