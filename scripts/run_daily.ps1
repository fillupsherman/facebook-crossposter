# run_daily.ps1 - sets PYTHONPATH and runs the worker
$env:PYTHONPATH = 'C:\facebook-crossposter\src'
python 'C:\facebook-crossposter\src\main.py'
