@echo off
cd /d "%~dp0"
python -c "from pathlib import Path; p=Path('.studio.pid.local'); print('Stop requested' if p.is_file() and Path('.studio.stop.local').write_bytes(p.read_bytes()) else 'No Studio launcher running')"
