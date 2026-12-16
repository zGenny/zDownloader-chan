"""
Preferenze dell'utente (vista dei risultati, lingua dei titoli, connessioni, cartella dei download).

A differenza di config.json, che descrive il sito, queste impostazioni vengono cambiate
dall'interfaccia e salvate in settings.json nella cartella del progetto (o accanto all'eseguibile).
"""

import json
from .paths import DATA_DIR

SETTINGS_PATH = DATA_DIR / "settings.json"

DEFAULTS = {
  "view_mode": "list",        # "list" oppure "grid"
  "title_language": "it",     # "it" oppure "jp"
  "threads": 8,               # connessioni per episodio (1-12)
  "download_dir": "downloads",
  "nickname": "senpai",       # come l'app chiama l'utente nei messaggi
  "notify_sound": True,       # suono a fine download
  "open_folder_when_done": False,
  "series_folders": {},       # serie -> cartella scelta a mano per quella serie (vedi series_key)
}

NICKNAME_MAX_LENGTH = 24

ALLOWED_VALUES = {
  "view_mode": ("list", "grid"),
  "title_language": ("it", "jp"),
}


class Settings:
  def __init__(self, path=SETTINGS_PATH):
    self._path = path
    self._values = dict(DEFAULTS)
    try:
      with open(path, encoding="utf-8") as f:
        stored = json.load(f)
      for key, value in stored.items():
        if key in DEFAULTS and self._is_valid(key, value):
          self._values[key] = value
    except FileNotFoundError:
      pass
    except (OSError, ValueError) as e:
      print(f"Impostazioni non leggibili, uso i valori predefiniti: {e}")

  @staticmethod
  def _is_valid(key, value):
    if key in ALLOWED_VALUES:
      return value in ALLOWED_VALUES[key]
    if key == "threads":
      return isinstance(value, int) and 1 <= value <= 12
    if key == "download_dir":
      return isinstance(value, str) and value.strip() != ""
    if key == "nickname":
      return isinstance(value, str) and 0 < len(value.strip()) <= NICKNAME_MAX_LENGTH
    if key == "series_folders":
      return isinstance(value, dict) and all(isinstance(k, str) and isinstance(v, str) and v.strip()
                                             for k, v in value.items())
    if isinstance(DEFAULTS[key], bool):
      return isinstance(value, bool)
    return True

  def get(self, key):
    return self._values[key]

  def series_folder(self, key):
    """Cartella scelta per una serie, None se usa quella predefinita."""
    return self._values["series_folders"].get(key)

  def set_series_folder(self, key, folder):
    """Ricorda la cartella di una serie; con folder=None torna a quella predefinita."""
    folders = dict(self._values["series_folders"])
    if folder:
      folders[key] = folder
    else:
      folders.pop(key, None)
    self.update(series_folders=folders)

  def custom_series_paths(self):
    return list(self._values["series_folders"].values())

  def update(self, **values):
    for key, value in values.items():
      if key not in DEFAULTS or not self._is_valid(key, value):
        raise ValueError(f"Valore non valido per {key}: {value!r}")
      self._values[key] = value
    self._save()

  def _save(self):
    try:
      with open(self._path, "w", encoding="utf-8") as f:
        json.dump(self._values, f, indent=2, ensure_ascii=False)
    except OSError as e:
      print(f"Errore nel salvataggio delle impostazioni: {e}")


settings = Settings()
