@echo off
setlocal
set TEMP=F:\MedRestore_Gen\temp
set TMP=F:\MedRestore_Gen\temp
set TMPDIR=F:\MedRestore_Gen\temp
set MPLCONFIGDIR=F:\MedRestore_Gen\outputs\logs\tmp
set PYTHONPYCACHEPREFIX=F:\MedRestore_Gen\outputs\logs\cache
set XDG_CACHE_HOME=F:\MedRestore_Gen\outputs\logs\cache
set PIP_CACHE_DIR=F:\MedRestore_Gen\outputs\logs\cache\pip
set HF_HOME=F:\MedRestore_Gen\outputs\logs\cache\hf
set MPLBACKEND=Agg
set PYTHONUNBUFFERED=1
set NUMBA_CACHE_DIR=F:\MedRestore_Gen\outputs\logs\cache
set JOBLIB_TEMP_FOLDER=F:\MedRestore_Gen\temp
cd /d F:\MedRestore_Gen
echo LANCEUR_DEBUT %DATE% %TIME%>> "F:\MedRestore_Gen\outputs\partie_b\paires\logs\generation.log"
"C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe" -u "F:\MedRestore_Gen\medrestore\generer_paires.py" --complet --je-confirme-les-32073-coupes >> "F:\MedRestore_Gen\outputs\partie_b\paires\logs\generation.log" 2>&1
echo LANCEUR_FIN code=%ERRORLEVEL% %DATE% %TIME%>> "F:\MedRestore_Gen\outputs\partie_b\paires\logs\generation.log"
endlocal