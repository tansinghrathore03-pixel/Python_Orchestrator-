# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import sys


project_root = Path(SPECPATH).resolve().parent
python_home = Path(sys.base_prefix)

a = Analysis(
    [str(project_root / "packaging" / "openorchestrator_launcher.py")],
    pathex=[str(project_root)],
    datas=[
        (str(project_root / "alembic.ini"), "."),
        (str(project_root / "alembic_migrations"), "alembic_migrations"),
        (str(python_home / "tcl" / "tcl8.6"), "tcl/tcl8.6"),
        (str(python_home / "tcl" / "tk8.6"), "tcl/tk8.6"),
    ],
    binaries=[
        (str(python_home / "DLLs" / "_tkinter.pyd"), "."),
        (str(python_home / "DLLs" / "tcl86t.dll"), "."),
        (str(python_home / "DLLs" / "tk86t.dll"), "."),
    ],
    hiddenimports=[
        "OpenOrchestrator.database.constants",
        "OpenOrchestrator.database.jobs",
        "OpenOrchestrator.database.logs",
        "OpenOrchestrator.database.queues",
        "OpenOrchestrator.database.schedulers",
        "OpenOrchestrator.database.triggers",
        "tkinter",
        "tkinter.messagebox",
        "tkinter.ttk",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="OpenOrchestrator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="OpenOrchestrator",
)
