"""
Percorsi dell'applicazione, uguali sia avviandola con Python sia come eseguibile (PyInstaller).

- RESOURCE_DIR: file inclusi nel programma (font, icone, tema). Nell'eseguibile vengono estratti
  in una cartella temporanea, quindi sono di sola lettura.
- DATA_DIR: file dell'utente (settings.json, stats.json, config.json, downloads). Nell'eseguibile
  è la cartella in cui si trova l'.exe, così il programma resta portatile.
"""

import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
PROJECT_DIR = Path(__file__).resolve().parent.parent

RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", PROJECT_DIR))
DATA_DIR = Path(sys.executable).resolve().parent if FROZEN else PROJECT_DIR


def resource(*parts):
  """Percorso di un file incluso nel programma, es. resource("fonts", "Nunito-Bold.ttf")."""
  return str(RESOURCE_DIR.joinpath(*parts))
