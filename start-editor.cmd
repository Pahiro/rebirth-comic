@echo off
rem Start the comic editor on this repo's comic, then open http://127.0.0.1:8780 in a browser.
rem Set COMIC_HANDOFF_REMOTE first if your rclone remote is not called "comics".
start "" http://127.0.0.1:8780
python "%~dp0.claude\skills\webtoon-comic\app\server.py" "%~dp0comic" --port 8780
pause
