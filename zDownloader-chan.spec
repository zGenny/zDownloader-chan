# Build dell'eseguibile per Windows: pyinstaller zDownloader-chan.spec
# Esce come cartella (dist/zDownloader-chan/) invece che come singolo .exe: gli exe "onefile" si
# estraggono in una cartella temporanea a ogni avvio e gli antivirus li segnalano molto più spesso.
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ["main.py"],
    datas=[("fonts", "fonts"), ("icons", "icons"), ("theme", "theme")] + collect_data_files("customtkinter"),
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="zDownloader-chan",
    icon="icons/icon.ico",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="zDownloader-chan", upx=False)
