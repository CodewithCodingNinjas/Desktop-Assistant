# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# speech_recognition ships its FLAC encoder (flac-win32.exe) and pocketsphinx
# data as package data files. Without collecting them, the frozen .exe cannot
# convert mic audio to FLAC and every recognize_google() call fails with
# "[WinError 2] The system cannot find the file specified".
sr_datas = collect_data_files('speech_recognition')

# scikit-learn pulls in many submodules dynamically (used by the local learning
# intent classifier). Collect them so the frozen .exe can import the model.
sklearn_hiddenimports = collect_submodules('sklearn')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('src', 'src')] + sr_datas,
    hiddenimports=['pyttsx3.drivers.sapi5', 'customtkinter', 'PIL._tkinter_finder', 'pycaw', 'comtypes', 'win32api', 'win32gui', 'screen_brightness_control', 'pyperclip'] + sklearn_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Atlas',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\icons\\atlas.ico'],
)
