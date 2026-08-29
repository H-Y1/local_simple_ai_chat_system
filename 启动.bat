@echo off


python --version >nul 2>&1
if %errorlevel% equ 0 (
	echo Python alreay install - ok!
	python --version
) else (
	echo * ------------------ *
	echo Python is not install!
	echo * ------------------ *
	echo.
	echo install Python:
	echo https://www.python.org/downloads/
	echo.
	echo "Add Python to PATH"
	pause
	exit /b 1
)

echo Python is ok

pip show openai >nul 2>&1
if %errorlevel% equ 0 (
	echo OpenAI already install
) else (
	echo OpenAI not install, will install
	pip install openai -i https://pypi.tuna.tsinghua.edu.cn/simple
)

pip show requests >nul 2>&1
if %errorlevel% equ 0 (
	echo Requests already install
) else (
	echo Requests not install, will install
	pip install requests -i https://pypi.tuna.tsinghua.edu.cn/simple
)

pip show pillow >nul 2>&1
if %errorlevel% equ 0 (
	echo pillow already install
) else (
	echo pillow not install, will install
	pip install pillow -i https://pypi.tuna.tsinghua.edu.cn/simple
)

:: 最小化当前窗口
powershell -windowstyle minimized -command ""
echo can not close this windows!
python talker.py

