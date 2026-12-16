"""Finestra delle impostazioni, divisa in schede: Generale, Download, Sito e Info."""

import os
import re
import tkinter
import tkinter.filedialog
import webbrowser
from threading import Thread

import customtkinter
import httpx

from . import __version__
from . import theme as t
from .config import config
from .paths import DATA_DIR
from .searcher import check_site
from .settings import NICKNAME_MAX_LENGTH, settings
from .strings import CONNECTIONS_HELP
from .utils import open_folder, run_on_ui
from .widgets import HelpIcon, ToggleGroup, link_button, primary_button, secondary_button, set_window_icon

REPO_URL = "https://github.com/zGenny/zDownloader-chan"
RELEASES_API = "https://api.github.com/repos/zGenny/zDownloader-chan/releases/latest"
KOFI_URL = "https://ko-fi.com/zgenny"

SITE_HELP = ("Il sito da cui zDownloader-chan cerca e scarica gli anime. Se cambia dominio (succede spesso), "
             "incolla qui il nuovo indirizzo e premi Verifica: se funziona, salva.")
USER_AGENT_HELP = ("Il \"documento d'identità\" del browser che il programma finge di essere. "
                   "Cambialo solo se il sito inizia a bloccare le richieste.")

TABS = ("Generale", "Download", "Sito", "Info")


def _version_tuple(version):
  return tuple(int(part) for part in re.findall(r"\d+", version)[:3])


class SettingsDialog(customtkinter.CTkToplevel):
  def __init__(self, parent, on_saved=None):
    super().__init__(parent)
    self.on_saved = on_saved
    self.title("Impostazioni")
    self.configure(fg_color=t.SURFACE)
    self.resizable(False, False)
    self.transient(parent)
    set_window_icon(self)
    self.protocol("WM_DELETE_WINDOW", self.destroy)
    self.bind("<Escape>", lambda event: self.destroy())

    body = customtkinter.CTkFrame(self, fg_color="transparent")
    body.pack(padx=24, pady=20, fill="both", expand=True)
    customtkinter.CTkLabel(body, text="Impostazioni", font=t.font(22, True), text_color=t.TEXT).pack(anchor="w")

    self.tabs = customtkinter.CTkTabview(body, width=540, height=430, corner_radius=12, fg_color=t.BG,
                                         border_width=1, border_color=t.BORDER,
                                         segmented_button_fg_color=t.SURFACE_2,
                                         segmented_button_selected_color=t.ACCENT,
                                         segmented_button_selected_hover_color=t.ACCENT_HOVER,
                                         segmented_button_unselected_color=t.SURFACE_2,
                                         segmented_button_unselected_hover_color=t.SELECTED,
                                         segmented_button_font=t.font(13, True), text_color=t.TEXT, anchor="w")
    self.tabs.pack(fill="both", expand=True, pady=(6, 0))
    for name in TABS:
      self.tabs.add(name)

    self.build_general(self.tabs.tab("Generale"))
    self.build_download(self.tabs.tab("Download"))
    self.build_site(self.tabs.tab("Sito"))
    self.build_info(self.tabs.tab("Info"))

    self.error_label = customtkinter.CTkLabel(body, text="", font=t.font(13), text_color=t.DANGER_FG, height=20)
    self.error_label.pack(anchor="w", pady=(8, 0))

    footer = customtkinter.CTkFrame(body, fg_color="transparent")
    footer.pack(anchor="e", pady=(4, 0))
    secondary_button(footer, "Annulla", command=self.destroy).pack(side="left", padx=(0, 12))
    primary_button(footer, "Salva", command=self.save).pack(side="left")

  # Elementi comuni

  def section(self, master, title, hint=None, help_text=None):
    frame = customtkinter.CTkFrame(master, fg_color="transparent")
    frame.pack(anchor="w", fill="x", padx=12, pady=(12, 0))
    heading = customtkinter.CTkFrame(frame, fg_color="transparent")
    heading.pack(anchor="w")
    customtkinter.CTkLabel(heading, text=title, font=t.font(14, True), text_color=t.TEXT, height=20).pack(side="left")
    if help_text:
      HelpIcon(heading, help_text).pack(side="left", padx=(6, 0))
    if hint:
      customtkinter.CTkLabel(frame, text=hint, font=t.font(12), text_color=t.TEXT_MUTED, height=18, justify="left",
                             wraplength=490).pack(anchor="w", pady=(0, 6))
    else:
      customtkinter.CTkFrame(frame, fg_color="transparent", height=6).pack()
    return frame

  def entry(self, master, value, width=360):
    entry = customtkinter.CTkEntry(master, width=width, height=36, corner_radius=8, border_width=1,
                                   border_color=t.NEUTRAL_BG, fg_color=t.SURFACE_2, text_color=t.TEXT, font=t.font(13))
    entry.insert(0, value)
    return entry

  def switch(self, master, text, value):
    var = customtkinter.BooleanVar(value=value)
    customtkinter.CTkSwitch(master, text=text, variable=var, onvalue=True, offvalue=False, font=t.font(13),
                            text_color=t.TEXT, progress_color=t.ACCENT, button_color=t.TEXT,
                            button_hover_color=t.TEXT_STRONG, fg_color=t.SURFACE_2).pack(anchor="w", pady=(0, 8))
    return var

  # Schede

  def build_general(self, tab):
    self.view_toggle = ToggleGroup(self.section(tab, "Vista dei risultati", "Puoi cambiarla anche sopra i risultati."),
                                   [("list", "Lista", t.icon("list", t.TEXT, 16)), ("grid", "Griglia", t.icon("grid", t.TEXT, 16))],
                                   settings.get("view_mode"))
    self.view_toggle.pack(anchor="w")

    self.language_toggle = ToggleGroup(self.section(tab, "Lingua dei titoli", "La ricerca trova l'anime con entrambi i titoli."),
                                       [("it", "Italiano", t.flag("it")), ("jp", "Giapponese", t.flag("jp"))],
                                       settings.get("title_language"))
    self.language_toggle.pack(anchor="w")

    nickname_section = self.section(tab, "Come ti chiamo?", "Senpai, sensei, capitano… lo uso nel saluto e nei messaggi.")
    row = customtkinter.CTkFrame(nickname_section, fg_color="transparent")
    row.pack(anchor="w")
    self.nickname_entry = self.entry(row, settings.get("nickname"), width=220)
    self.nickname_entry.pack(side="left")
    for suggestion in ("senpai", "sensei", "onii-chan"):
      link_button(row, suggestion, command=lambda value=suggestion: self._set_entry(self.nickname_entry, value),
                  size=13).pack(side="left", padx=(6, 0))

  def build_download(self, tab):
    self.threads_var = customtkinter.StringVar(value=str(settings.get("threads")))
    threads_section = self.section(tab, "Connessioni per episodio",
                                   "Più connessioni scaricano più in fretta, ma alcuni server limitano le richieste.",
                                   help_text=CONNECTIONS_HELP)
    customtkinter.CTkOptionMenu(threads_section, variable=self.threads_var, values=[str(i) for i in range(1, 13)],
                                width=80, height=36, corner_radius=8, fg_color=t.SURFACE_2, button_color=t.SURFACE_2,
                                button_hover_color=t.SELECTED, text_color=t.TEXT, font=t.font(14, True),
                                dropdown_font=t.font(13)).pack(anchor="w")

    folder_section = self.section(tab, "Cartella dei download", "Ogni serie viene salvata in una sottocartella 'Titolo(Anno)'.")
    folder_row = customtkinter.CTkFrame(folder_section, fg_color="transparent")
    folder_row.pack(anchor="w", fill="x")
    self.folder_entry = self.entry(folder_row, settings.get("download_dir"), width=360)
    self.folder_entry.pack(side="left")
    secondary_button(folder_row, "Sfoglia…", command=self.browse, height=36, width=0).pack(side="left", padx=(10, 0))

    finish_section = self.section(tab, "A fine download")
    self.sound_var = self.switch(finish_section, "Suona quando ha finito", settings.get("notify_sound"))
    self.open_folder_var = self.switch(finish_section, "Apri la cartella della serie", settings.get("open_folder_when_done"))

  def build_site(self, tab):
    from_env = config.is_base_url_from_env()
    hint = ("Ora è impostato dalla variabile d'ambiente ANIMEWORLD_BASE_URL, che ha la precedenza."
            if from_env else "Se la ricerca smette di funzionare, probabilmente il sito ha cambiato indirizzo.")
    site_section = self.section(tab, "Indirizzo del sito", hint, help_text=SITE_HELP)
    row = customtkinter.CTkFrame(site_section, fg_color="transparent")
    row.pack(anchor="w")
    self.url_entry = self.entry(row, config.get_base_url(), width=330)
    self.url_entry.pack(side="left")
    self.check_button = primary_button(row, "Verifica", command=self.check_site, height=36, width=0)
    self.check_button.pack(side="left", padx=(10, 0))
    if from_env:
      self.url_entry.configure(state="disabled")
      self.check_button.configure(state="disabled")

    status_row = customtkinter.CTkFrame(site_section, fg_color="transparent")
    status_row.pack(anchor="w", fill="x", pady=(6, 0))
    self.site_status = customtkinter.CTkLabel(status_row, text="", font=t.font(12), text_color=t.TEXT_MUTED,
                                              justify="left", wraplength=490, anchor="w")
    self.site_status.pack(anchor="w")
    if not from_env:
      link_button(site_section, f"Ripristina predefinito ({config.get_default_base_url()})", size=12,
                  command=lambda: self._set_entry(self.url_entry, config.get_default_base_url())).pack(anchor="w")

    self.advanced_visible = False
    self.advanced_button = link_button(tab, "▸ Avanzate", command=self.toggle_advanced, size=13)
    self.advanced_button.pack(anchor="w", padx=8, pady=(14, 0))
    self.advanced = customtkinter.CTkFrame(tab, fg_color="transparent")
    ua_section = self.section(self.advanced, "User-Agent", help_text=USER_AGENT_HELP)
    self.ua_entry = self.entry(ua_section, config.get_user_agent(), width=490)
    self.ua_entry.pack(anchor="w")
    link_button(ua_section, "Ripristina predefinito", size=12,
                command=lambda: self._set_entry(self.ua_entry, config.get_default_user_agent())).pack(anchor="w")

  def build_info(self, tab):
    header = customtkinter.CTkFrame(tab, fg_color="transparent")
    header.pack(anchor="w", fill="x", padx=12, pady=(16, 0))
    customtkinter.CTkLabel(header, text="z", font=t.font(30, True), text_color=t.ACCENT, width=60, height=60,
                           fg_color=t.DUB_BG, corner_radius=30).pack(side="left")
    names = customtkinter.CTkFrame(header, fg_color="transparent")
    names.pack(side="left", padx=(14, 0))
    customtkinter.CTkLabel(names, text="zDownloader-chan", font=t.font(18, True), text_color=t.TEXT, height=24).pack(anchor="w")
    customtkinter.CTkLabel(names, text=f"Versione {__version__} · licenza MIT", font=t.font(13), text_color=t.TEXT_MUTED,
                           height=20).pack(anchor="w")

    update_section = self.section(tab, "Aggiornamenti")
    row = customtkinter.CTkFrame(update_section, fg_color="transparent")
    row.pack(anchor="w")
    self.update_button = secondary_button(row, "Controlla aggiornamenti", command=self.check_updates, height=36, width=0)
    self.update_button.pack(side="left")
    self.update_status = customtkinter.CTkLabel(row, text="", font=t.font(12), text_color=t.TEXT_MUTED)
    self.update_status.pack(side="left", padx=(12, 0))
    self.update_link = link_button(update_section, "", size=13)

    links = self.section(tab, "Link utili")
    for text, command in (("GitHub: codice e novità", lambda: webbrowser.open(REPO_URL)),
                          ("Segnala un problema", lambda: webbrowser.open(f"{REPO_URL}/issues")),
                          ("Apri la cartella del programma", lambda: open_folder(str(DATA_DIR)))):
      link_button(links, text, command=command, size=13).pack(anchor="w")

    support = self.section(tab, "Ti piace?", "Lascia una ⭐ su GitHub o offrimi un caffè: aiuta a tenerlo aggiornato.")
    primary_button(support, "☕  Offrimi un caffè su Ko-fi", command=lambda: webbrowser.open(KOFI_URL),
                   height=36, width=0).pack(anchor="w")

  # Azioni

  @staticmethod
  def _set_entry(entry, value):
    entry.delete(0, "end")
    entry.insert(0, value)

  def toggle_advanced(self):
    self.advanced_visible = not self.advanced_visible
    if self.advanced_visible:
      self.advanced.pack(anchor="w", fill="x")
      self.advanced_button.configure(text="▾ Avanzate")
    else:
      self.advanced.pack_forget()
      self.advanced_button.configure(text="▸ Avanzate")

  def browse(self):
    current = self.folder_entry.get().strip()
    folder = tkinter.filedialog.askdirectory(parent=self, initialdir=current if os.path.isdir(current) else os.getcwd(),
                                             title="Scegli la cartella dei download")
    if folder:
      self._set_entry(self.folder_entry, folder)

  def check_site(self):
    url = self.url_entry.get().strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
      url = "https://" + url
      self._set_entry(self.url_entry, url)
    self.check_button.configure(state="disabled", text="Verifico…")
    self.site_status.configure(text="Provo una ricerca sul sito…", text_color=t.TEXT_MUTED)

    def work():
      ok, message, final_url = check_site(url)
      run_on_ui(self, lambda: self.on_site_checked(url, ok, message, final_url))

    Thread(target=work, daemon=True).start()

  def on_site_checked(self, url, ok, message, final_url):
    self.check_button.configure(state="normal", text="Verifica")
    if ok and final_url.rstrip("/") != url:
      self._set_entry(self.url_entry, final_url)
      message += f" Il sito si è spostato su {final_url}: ho aggiornato il link."
    if ok:
      message += " Premi Salva per usarlo."
    self.site_status.configure(text=("✓ " if ok else "✗ ") + message, text_color=t.OWNED_FG if ok else t.DANGER_FG)

  def check_updates(self):
    self.update_button.configure(state="disabled")
    self.update_status.configure(text="Controllo…", text_color=t.TEXT_MUTED)

    def work():
      try:
        response = httpx.get(RELEASES_API, timeout=15, headers={"Accept": "application/vnd.github+json"})
        response.raise_for_status()
        release = response.json()
        result = (release.get("tag_name", ""), release.get("html_url", f"{REPO_URL}/releases/latest"))
      except (httpx.HTTPError, ValueError):
        result = None
      run_on_ui(self, lambda: self.on_updates_checked(result))

    Thread(target=work, daemon=True).start()

  def on_updates_checked(self, result):
    self.update_button.configure(state="normal")
    if result is None:
      self.update_status.configure(text="Non riesco a contattare GitHub.", text_color=t.DANGER_FG)
      return
    tag, url = result
    if _version_tuple(tag) > _version_tuple(__version__):
      self.update_status.configure(text=f"È uscita la {tag}!", text_color=t.OWNED_FG)
      self.update_link.configure(text=f"Scarica la {tag} →", command=lambda: webbrowser.open(url))
      self.update_link.pack(anchor="w", pady=(4, 0))
    else:
      self.update_status.configure(text="Hai già l'ultima versione ✓", text_color=t.TEXT_SOFT)

  def show_error(self, tab, message):
    self.tabs.set(tab)
    self.error_label.configure(text=message)

  def save(self):
    nickname = self.nickname_entry.get().strip()
    if not nickname or len(nickname) > NICKNAME_MAX_LENGTH:
      return self.show_error("Generale", f"Il nome deve avere da 1 a {NICKNAME_MAX_LENGTH} caratteri.")
    folder = self.folder_entry.get().strip()
    if not folder:
      return self.show_error("Download", "Scegli una cartella per i download.")
    url = self.url_entry.get().strip().rstrip("/")
    if not config.is_base_url_from_env() and not url.startswith(("http://", "https://")):
      return self.show_error("Sito", "L'indirizzo del sito deve iniziare con http:// o https://")
    user_agent = self.ua_entry.get().strip()
    if not user_agent:
      return self.show_error("Sito", "Lo User-Agent non può essere vuoto.")

    settings.update(view_mode=self.view_toggle.value, title_language=self.language_toggle.value,
                    threads=int(self.threads_var.get()), download_dir=folder, nickname=nickname,
                    notify_sound=self.sound_var.get(), open_folder_when_done=self.open_folder_var.get())
    if not config.is_base_url_from_env() and url != config.get_base_url():
      config.update_base_url(url)
    if user_agent != config.get_user_agent():
      config.update_user_agent(user_agent)
    if self.on_saved:
      self.on_saved()
    self.destroy()

  def _grab(self):
    try:
      self.lift()
      self.focus_force()
      self.grab_set()
    except tkinter.TclError:
      self.after(100, self._grab)

  def show(self):
    self.after(50, self._grab)
