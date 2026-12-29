@echo off
cd /d "%USERPROFILE%\Desktop\crypto-scanner"
call ".venv\Scripts\activate.bat"
streamlit run dashboard.py
pause
