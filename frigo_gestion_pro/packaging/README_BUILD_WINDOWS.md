# Windows Release Build

Recommended: Python 3.12.x for the release environment.

1. `py -3.12 -m venv .venv`
2. `.venv\Scripts\activate`
3. `python -m pip install -r requirements.txt`
4. `python -m pytest -q`
5. `packaging\build_windows.bat`

The application data directory is kept outside the executable under `%LOCALAPPDATA%\FrigoGestionPro`.
Do not ship a customer database inside the executable.
