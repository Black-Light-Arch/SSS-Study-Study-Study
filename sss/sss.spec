# sss.spec — PyInstaller build config for SSS
block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('index.html', '.'),
        ('SETUP_GUIDE.html', '.'),
    ],
    hiddenimports=['webview', 'webview.platforms.winforms'],
    hookspath=[],
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy'],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz, a.scripts, a.binaries, a.zipfiles, a.datas, [],
    name='SSS-Study',
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon=None,
)
