# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['quicktray.py'],
    pathex=[],
    binaries=[],
    datas=[('QuickTray.ico', '.'), ('QuickTray.png', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
# Exclude Qt Virtual Keyboard components
excluded_files = {
    'qt6virtualkeyboard.dll',
    'qtvirtualkeyboardplugin.dll',
    'qpdf.dll',
    'qt6pdf.dll',
    'qt6qml.dll',
    'qt6qmlmeta.dll',
    'qt6qmlmodels.dll',
    'qt6qmlworkerscript.dll',
    'qt6quick.dll',
    'qt6opengl.dll',
    'opengl32sw.dll',
}

a.binaries = [
    entry for entry in a.binaries
    if entry[0].replace('\\', '/').split('/')[-1].lower()
    not in excluded_files
]

a.datas = [
    entry for entry in a.datas
    if entry[0].replace('\\', '/').split('/')[-1].lower()
    not in excluded_files
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='QuickTray',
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
    icon=['QuickTray.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='QuickTray',
)



