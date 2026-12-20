@echo off
setlocal
set "HADOOP_HOME=C:\hadoop-3.3.0"
set "JAVA_HOME=C:\PROGRA~1\Java\jdk1.8.0_202"
set "HADOOP_LOG_DIR=%~dp0runs\jobhistory-logs"
if not exist "%HADOOP_LOG_DIR%" mkdir "%HADOOP_LOG_DIR%"
set "PATH=%JAVA_HOME%\bin;%HADOOP_HOME%\bin;%PATH%"
if not exist "%JAVA_HOME%\bin\java.exe" goto missing
if not exist "%HADOOP_HOME%\bin\mapred.cmd" goto missing
if /i "%~1"=="--check" (
    call "%HADOOP_HOME%\bin\hadoop.cmd" version
    exit /b
)
echo JobHistory: http://localhost:19888
echo Giu cua so Hadoop JobHistory mo. Nhan Ctrl+C trong cua so do de dung.
start "Hadoop JobHistory" "%ComSpec%" /d /k call "%HADOOP_HOME%\bin\mapred.cmd" historyserver
exit /b

:missing
echo Kiem tra JAVA_HOME va HADOOP_HOME trong Mo-JobHistory.cmd
pause
exit /b 1
