# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_submodules, collect_data_files

pyro5_hidden = collect_submodules("Pyro5")
pyro5_datas = collect_data_files("Pyro5")

portable_folders = ["config", "covers", "data", "roms", "runtime"]
extra_datas = [("ngda/web/static", "ngda/static")] + pyro5_datas

for folder in portable_folders:
    extra_datas.append((folder, folder))

a = Analysis(
    ["desktop_launcher.py"],
    pathex=[],
    binaries=[],
    datas=extra_datas,
    hiddenimports=pyro5_hidden + [
        "Pyro5",
        "Pyro5.api",
        "Pyro5.nameserver",
        "Pyro5.core",
        "Pyro5.socketutil",
        "webview",
        "fastapi",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
    ],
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
    [],
    exclude_binaries=True,
    name="NGDA",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="NGDA",
)
