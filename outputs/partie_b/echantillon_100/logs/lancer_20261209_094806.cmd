@echo off
set TEMP=F:\MedRestore_Gen\temp
set TMP=F:\MedRestore_Gen\temp
set TMPDIR=F:\MedRestore_Gen\temp
set MPLCONFIGDIR=F:\MedRestore_Gen\temp
set PYTHONUNBUFFERED=1
set PYTHONDONTWRITEBYTECODE=1
cd /d F:\MedRestore_Gen
"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u "F:\MedRestore_Gen\medrestore\generer_echantillon_100.py" --generer >> "F:\MedRestore_Gen\outputs\partie_b\echantillon_100\logs\generer_20261209_094806.log" 2>&1
