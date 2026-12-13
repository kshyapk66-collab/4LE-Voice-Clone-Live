#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
4LE Voice Clone Live — Windows launcher (Tkinter desktop window).

Engine: Seed-VC (Plachtaa/seed-vc) tiny realtime model, GPL-3.0.
Ye launcher apna code hai; voice conversion ka asal kaam Seed-VC
real-time-gui.py karta hai, jise ye sahi settings ke saath subprocess
me chalata hai. Credit About section aur README me saaf diya hai.

Reference voice kabhi kisi external service par upload nahi hoti.
Sab kuch local PC par chalta hai.
"""

import base64
import hashlib
import json
import math
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

VERSION = "v2.0.1"

# ---- Exe (PyInstaller) support ----
# Exe onefile hai: double-click par khulta hai. Exe jis folder me
# rakha hai wahi ROOT hai — purane app folder me rakho to wahi ka
# venv/seed-vc/reference use hoga, naye khaali folder me rakho to
# support files (bat/scripts/README) exe ke andar se nikal aayengi
# aur pehle run par setup (1-INSTALL) chalane ko puchega.
# User ki voice exe ke andar kabhi nahi hoti (privacy).
FROZEN = bool(getattr(sys, "frozen", False))
if FROZEN:
    ROOT_DIR = Path(sys.executable).resolve().parent
    APP_DIR = ROOT_DIR / "app"
else:
    APP_DIR = Path(__file__).resolve().parent
    ROOT_DIR = APP_DIR.parent
SEEDVC_DIR = ROOT_DIR / "seed-vc"
if sys.platform.startswith("win"):
    # Exe pehle run par venv bana hi nahi hoga — path phir bhi yahi
    # rakho, setup ke baad yahi file banegi.
    VENV_PYTHON = ROOT_DIR / "venv" / "Scripts" / "python.exe"
else:  # Linux par syntax/test ke liye fallback
    VENV_PYTHON = ROOT_DIR / "venv" / "bin" / "python"
DEFAULT_REFERENCE = ROOT_DIR / "reference" / "my_voice.wav"
SETTINGS_FILE = APP_DIR / "settings.json"
LOG_DIR = ROOT_DIR / "logs"
ENGINE_LOG = LOG_DIR / "engine.log"
TEST_DIR = ROOT_DIR / "test_output"
CONVERTED_DIR = ROOT_DIR / "converted_audio"
CONVERTED_LOG = LOG_DIR / "converted.log"
# Realtime wala tiny model install ke time seed-vc/checkpoints cache me
# download hota hai (download_models.py). Recorded clone me wahi
# checkpoint/config inference.py ko de do, taaki dobara bada model
# download na ho.
TINY_CHECKPOINT_NAME = "DiT_uvit_tat_xlsr_ema.pth"
TINY_CONFIG_NAME = "config_dit_mel_seed_uvit_xlsr_tiny.yml"
# Recorded clone = Natural Voice mode: sabse zyada steps + tune CFG.
# Time zyada lagega par AI/robot wala ehsaas sabse kam hoga.
RECORDED_STEPS = 25
RECORDED_CFG = 0.9
MIRROR_DIR = ROOT_DIR / "mirroring"   # user yahan mirror exe rakh sakta hai

# ---- v2.0.0 Next Level: modules architecture ----
# Har kaam ka best open-source repo alag module me joda gaya hai.
# Jo component driver/runtime ki wajah se embed nahi ho sakta, wo
# official download + auto-detect se aata hai — "sab andar hai" ka
# jhootha dawa nahi. GPL code subprocess/module boundary par rehta
# hai, credit CREDITS.md aur About me saaf hai.
MODULES_DIR = ROOT_DIR / "modules"
MODULE_DIRS = {
    "voice": MODULES_DIR / "voice",            # Seed-VC (seed-vc/ folder)
    "mirroring": MODULES_DIR / "mirroring",    # uxplay-windows / Pane exe
    "obs": MODULES_DIR / "obs",                # OBS portable yahan rakh sakte ho
    "clean": MODULES_DIR / "clean",            # DeepFilterNet/RNNoise guide
    "virtual_audio": MODULES_DIR / "virtual-audio",  # VB-CABLE guide
}
# Sirf official page/release URL. Koi cracked cheez nahi.
OFFICIAL_DOWNLOADS = {
    "seed_vc": "https://github.com/Plachtaa/seed-vc",
    "uxplay_windows": "https://github.com/leapbtw/uxplay-windows/releases",
    "uxplay": "https://github.com/FDH2/UxPlay",
    "pane": "https://github.com/teyboxv1/pane-iphone-mirror-windows/releases",
    "iphonemirror": "https://github.com/RayrenSX/iPhoneMirror/releases",
    "imirror": "https://github.com/phh235/iphone-mirror-windows/releases",
    "vb_cable": "https://vb-audio.com/Cable/",
    "obs": "https://obsproject.com/download",
    "obs_websocket": "https://github.com/obsproject/obs-websocket",
    "deepfilternet": "https://github.com/Rikorose/DeepFilterNet",
    "rnnoise": "https://github.com/xiph/rnnoise",
    "pymobiledevice3": "https://github.com/doronz88/pymobiledevice3",
}
OBS_DEFAULT_HOST = "127.0.0.1"
OBS_DEFAULT_PORT = 4455   # obs-websocket v5 ka default port
OBS_EXE_NAMES = ["obs64.exe", "obs32.exe", "obs.exe"]

# iPhone mirroring: koi reliable receiver is app ke andar embed nahi
# hota (UxPlay ko GStreamer/Bonjour runtime chahiye, USB wale ko Apple
# driver + Developer Mode). Isliye launcher PC par installed mirroring
# app dhundh kar ek click me kholta hai; na mile to official download
# guide deta hai. Sirf official/open-source, koi cracked bypass nahi.
# WiFi priority: ZenLink (user ke PC par pehle kaam kiya tha), phir
# uxplay-windows (FDH2/UxPlay ka Windows installer, GPL-3.0 engine),
# phir baaki. USB priority: Pane / iPhoneMirror / iMirror type apps.
MIRROR_APPS = {
    "wifi": [
        ("ZenLink", ["ZenLink.exe", "ZenLink Studio.exe"]),
        ("iPhoneMirror (RayrenSX)", ["iPhoneMirror.exe"]),
        ("uxplay-windows (AirPlay)", ["uxplay-windows.exe", "uxplay.exe"]),
        ("AirServer", ["AirServer.exe"]),
        ("4LE Mirror", ["4LE Mirror.exe", "4LE-Mirror.exe"]),
        ("iMirror", ["iMirror.exe"]),
    ],
    "usb": [
        # RayrenSX/iPhoneMirror: asli USB picture + sound, OBS clean
        # window, driver manager — research me USB ke liye best mila.
        ("iPhoneMirror (RayrenSX)", ["iPhoneMirror.exe"]),
        ("Pane", ["Pane.exe"]),
        ("iMirror", ["iMirror.exe"]),
        ("iDesktop", ["iDesktop.exe"]),
        ("IosScreenCaptureTool", ["IosScreenCaptureTool.exe"]),
        ("4LE Mirror", ["4LE Mirror.exe", "4LE-Mirror.exe"]),
    ],
}
MIRROR_DOWNLOADS = {
    "wifi": "https://github.com/leapbtw/uxplay-windows/releases",
    "usb": "https://github.com/RayrenSX/iPhoneMirror/releases",
}

# Presets GTX 1660 Super 6GB ke hisaab se.
# Seed-VC README (RTX 3060 Laptop): steps=10, cfg=0.7, prompt=3s,
# block=0.18s, crossfade=0.04s, extra left=2.5s, right=0.02s,
# latency ~430ms, inference ~150ms/chunk.
# 1660 Super usse slow hai, isliye block time bada rakha hai taaki
# inference block time se kam rahe (warna awaaz atakegi).
# Algorithm delay approx = block_time*2 + extra_right + device ~100ms.
PRESETS = {
    "fast": {
        "label": "Fast (kam delay)",
        "diffusion_steps": 4,
        "inference_cfg_rate": 0.7,
        "max_prompt_length": 3.0,
        "block_time": 0.24,
        "crossfade_length": 0.04,
        "extra_time_ce": 2.5,
        "extra_time": 0.5,
        "extra_time_right": 0.02,
        "delay_text": "Fast — delay sabse kam (~550-750 ms estimate, "
                      "GTX 1660 Super), callout fast jayega. Lekin voice "
                      "me AI/robot wala ehsaas sabse zyada ho sakta hai.",
    },
    "balanced": {
        "label": "Natural",
        "diffusion_steps": 7,
        "inference_cfg_rate": 0.8,
        "max_prompt_length": 5.0,
        "block_time": 0.36,
        "crossfade_length": 0.05,
        "extra_time_ce": 2.5,
        "extra_time": 0.5,
        "extra_time_right": 0.04,
        "delay_text": "Natural (live ke liye recommended) — delay "
                      "~750-950 ms estimate. Voice insaan jaisi zyada "
                      "lagegi, AI wala ehsaas kam. Game callout ke liye "
                      "yehi best balance hai.",
    },
    "same": {
        "label": "Sabse Natural",
        "diffusion_steps": 10,
        "inference_cfg_rate": 0.9,
        "max_prompt_length": 10.0,
        "block_time": 0.52,
        "crossfade_length": 0.06,
        "extra_time_ce": 3.0,
        "extra_time": 0.5,
        "extra_time_right": 0.06,
        "delay_text": "Sabse Natural (best quality) — delay "
                      "~1000-1300 ms estimate. Same tune/style sabse "
                      "zyada, AI wala ehsaas sabse kam, par callout late "
                      "jayega. OBS + mirroring saath ho to delay aur "
                      "badh sakta hai.",
    },
}

# ---- Dark premium theme ----
BG = "#0d1117"
CARD = "#161b22"
CARD_BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
ACCENT = "#f5b301"       # 4LE gold
ACCENT_TEXT = "#1a1400"
GREEN = "#2ea043"
RED = "#da3633"
BTN = "#21262d"
BTN_ACTIVE = "#2d333b"


# Exe ke andar band support files. Pehle run par ROOT me nikalti
# hain taaki 1-INSTALL.bat chal sake. Settings/reference/audio
# kabhi overwrite nahi hote — wo is list me hain hi nahi.
SUPPORT_FILES = [
    "1-INSTALL.bat", "2-RUN.bat", "check.bat",
    "3-OPTIONAL-COMPONENTS.bat", "README-HINGLISH.md", "CREDITS.md",
    "app/download_models.py", "app/patch_autostart.py",
    "app/requirements-4le.txt",
    "modules/voice/README.md", "modules/mirroring/README.md",
    "modules/obs/README.md", "modules/clean/README.md",
    "modules/virtual-audio/README.md",
]
SUPPORT_DIRS = ["app", "reference", "logs", "converted_audio",
                "test_output", "mirroring", "modules/voice",
                "modules/mirroring", "modules/obs", "modules/clean",
                "modules/virtual-audio"]


def ensure_support_files():
    """Exe mode me support files ROOT me nikalo (update bhi karo).
    Normal (python) mode me kuch nahi — files pehle se wahi hain."""
    for d in SUPPORT_DIRS:
        try:
            (ROOT_DIR / d).mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
    if not FROZEN:
        return
    base = Path(getattr(sys, "_MEIPASS", "")) / "support"
    if not base.is_dir():
        return
    for rel in SUPPORT_FILES:
        src = base / rel
        dst = ROOT_DIR / rel
        try:
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
        except Exception:
            pass


def engine_ready():
    return (SEEDVC_DIR / "real-time-gui.py").exists() \
        and VENV_PYTHON.exists()


def log_line(msg):
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_DIR / "launcher.log", "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"4LE Voice Clone Live {VERSION}")
        # Windows display scaling (125%/150%) par bhi window screen ke
        # andar rahe aur right side na kate, isliye size screen se lo.
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w = min(820, int(screen_w * 0.92))
        win_h = min(990, int(screen_h * 0.92))
        self.geometry(f"{win_w}x{win_h}")
        self.minsize(min(620, win_w), min(760, win_h))
        self.configure(bg=BG)
        self._wrap_widgets = []
        self._devices_loaded_once = False
        self.bind("<Configure>", self._on_window_configure)

        self.reference_path = str(DEFAULT_REFERENCE)
        self.preset_key = "balanced"
        self.engine_proc = None
        self.engine_log_fh = None
        self.busy = False
        self.recorded_path = None        # pehle se recorded audio file
        self.recorded_duration = None    # second me, agar mil jaye
        self.clone_output_path = None    # clone hone ke baad ki file
        self.mirror_proc = None          # khula hua mirroring app
        self.obs_proc = None             # khula hua OBS (agar yahan se khola)
        self.obs_status_text = "OBS check nahi hua"
        self.obs_ok = None               # None=check nahi, True/False
        self.devices_by_hostapi = {}   # hostapi -> {"input": [(name, idx)], "output": [...]}
        self.sd = None
        ensure_support_files()
        self._load_settings()
        self._build_ui()
        self.refresh_devices()
        self._refresh_state()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        if FROZEN and not engine_ready():
            # Pehla run: engine abhi install nahi hai. Window khulne
            # ke baad setup chalane ko pucho (5-7 GB download hai,
            # bina puche shuru nahi karna).
            self.after(700, self._first_run_setup_prompt)

    def _first_run_setup_prompt(self):
        if messagebox.askyesno(
                "4LE Voice Clone Live — pehla setup",
                "Ye pehla run hai. Voice engine abhi install nahi hai.\n\n"
                "Setup chalau? Pehli baar lagbhag 5-7 GB download hoga "
                "(Python, PyTorch, Seed-VC engine, voice model) aur "
                "time lagega. Ek kaali window khulegi jisme progress "
                "dikhega — use band mat karna.\n\n"
                "Setup ke baad app band karke dobara kholna. "
                "Tumhari voice kahin upload nahi hogi, sab isi PC par "
                "rahega."):
            self.run_setup()
        else:
            self.set_status(
                "Setup abhi nahi chalaya. Jab ready ho, neeche "
                "'Setup / Install chalao' button dabao.")

    def run_setup(self):
        ensure_support_files()
        bat = ROOT_DIR / "1-INSTALL.bat"
        if not bat.exists():
            messagebox.showwarning(
                "Setup nahi mila",
                "1-INSTALL.bat nahi mili. Exe ko ek naye khaali folder "
                "me rakh kar dobara kholo, support files khud nikal "
                "aayengi.")
            return
        if not sys.platform.startswith("win"):
            messagebox.showinfo(
                "Setup", "Setup sirf Windows par chalta hai "
                "(1-INSTALL.bat).")
            return
        try:
            # Alag console window me chalao taaki progress dikhe.
            subprocess.Popen(
                ["cmd", "/c", "start", "", str(bat)],
                cwd=str(ROOT_DIR))
            log_line("setup (1-INSTALL.bat) chalaya gaya")
            self.set_status(
                "Setup chal raha hai — kaali window me progress dekho, "
                "band mat karna. Ho jaye to app band karke dobara kholo.")
        except Exception:
            log_line("setup chalana fail:\n" + traceback.format_exc())
            messagebox.showerror(
                "Setup nahi chala",
                "Setup window nahi khuli. Folder me 1-INSTALL.bat "
                "par khud double-click karo.")

    # ---------------- settings ----------------
    def _load_settings(self):
        try:
            if SETTINGS_FILE.exists():
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                if data.get("reference_path") and Path(data["reference_path"]).exists():
                    self.reference_path = data["reference_path"]
                if data.get("preset") in PRESETS:
                    self.preset_key = data["preset"]
                self.saved_hostapi = data.get("hostapi", "")
                self.saved_input = data.get("input_device", "")
                self.saved_output = data.get("output_device", "")
                self.saved_mirror_kind = data.get("mirror_kind", "wifi")
                if self.saved_mirror_kind not in ("wifi", "usb"):
                    self.saved_mirror_kind = "wifi"
                self.saved_obs_host = data.get("obs_host", OBS_DEFAULT_HOST)
                try:
                    self.saved_obs_port = int(
                        data.get("obs_port", OBS_DEFAULT_PORT))
                except Exception:
                    self.saved_obs_port = OBS_DEFAULT_PORT
                # OBS websocket password sirf is PC ki settings.json me
                # rehta hai. Chat/repo me kabhi nahi jata.
                self.saved_obs_password = data.get("obs_password", "")
                return
        except Exception:
            log_line("settings load fail:\n" + traceback.format_exc())
        self.saved_hostapi = ""
        self.saved_input = ""
        self.saved_output = ""
        self.saved_mirror_kind = "wifi"
        self.saved_obs_host = OBS_DEFAULT_HOST
        self.saved_obs_port = OBS_DEFAULT_PORT
        self.saved_obs_password = ""

    def _save_settings(self):
        try:
            data = {
                "reference_path": self.reference_path,
                "preset": self.preset_key,
                "hostapi": self.hostapi_var.get(),
                "input_device": self.input_var.get(),
                "output_device": self.output_var.get(),
                "mirror_kind": getattr(self, "mirror_kind_var", None)
                               .get() if getattr(self, "mirror_kind_var",
                                                  None) else "wifi",
                "obs_host": self.obs_host_var.get().strip()
                            if getattr(self, "obs_host_var", None)
                            else OBS_DEFAULT_HOST,
                "obs_port": self._obs_port_value(),
                # OBS password sirf local settings.json me. Repo/chat
                # me kabhi mat bhejo.
                "obs_password": self.obs_password_var.get()
                                if getattr(self, "obs_password_var", None)
                                else "",
                # Consent jaan-boojh kar save nahi hota.
                # Har baar app khulne par tick karna padega.
            }
            SETTINGS_FILE.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            log_line("settings save fail:\n" + traceback.format_exc())

    # ---------------- UI helpers ----------------
    def _on_window_configure(self, event):
        # Sirf root window ke resize par label wrap width badlo,
        # taaki chhoti width/scaling par text right side se na kate.
        if event.widget is not self:
            return
        wrap = max(280, event.width - 96)
        for w in self._wrap_widgets:
            try:
                if int(w.cget("wraplength")) != wrap:
                    w.config(wraplength=wrap)
            except Exception:
                pass

    def _card(self, parent, title):
        outer = tk.Frame(parent, bg=CARD, highlightbackground=CARD_BORDER,
                         highlightthickness=1)
        outer.pack(fill="x", padx=12, pady=(0, 9))
        tk.Label(outer, text=title, bg=CARD, fg=ACCENT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        inner = tk.Frame(outer, bg=CARD)
        inner.pack(fill="x", padx=12, pady=(0, 10))
        return inner

    def _label(self, parent, text, muted=False, size=10, bold=False):
        lbl = tk.Label(parent, text=text, bg=CARD,
                       fg=MUTED if muted else TEXT,
                       font=("Segoe UI", size, "bold" if bold else "normal"),
                       wraplength=640, justify="left")
        self._wrap_widgets.append(lbl)
        return lbl

    def _button(self, parent, text, command, accent=False, danger=False):
        bg = ACCENT if accent else (RED if danger else BTN)
        fg = ACCENT_TEXT if accent else "#ffffff" if danger else TEXT
        b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                      activebackground=BTN_ACTIVE, activeforeground=TEXT,
                      relief="flat", bd=0, padx=6, pady=9,
                      font=("Segoe UI", 10, "bold"), cursor="hand2")
        return b

    def _combo(self, parent, var, values=None):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.map("Dark.TCombobox",
                  fieldbackground=[("readonly", BTN)],
                  foreground=[("readonly", TEXT)],
                  selectbackground=[("readonly", BTN)],
                  selectforeground=[("readonly", TEXT)])
        style.configure("Dark.TCombobox",
                        fieldbackground=BTN, background=BTN,
                        foreground=TEXT, arrowcolor=TEXT,
                        bordercolor=CARD_BORDER, lightcolor=CARD_BORDER,
                        darkcolor=CARD_BORDER)
        c = ttk.Combobox(parent, textvariable=var, values=values or [],
                         state="readonly", style="Dark.TCombobox", width=10,
                         font=("Segoe UI", 10))
        return c

    # ---------------- UI ----------------
    def _build_ui(self):
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=14, pady=(14, 4))
        tk.Label(header, text=f"4LE  VOICE  CLONE  LIVE  {VERSION}  NEXT LEVEL",
                 bg=BG, fg=ACCENT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        sub = tk.Label(
            header,
            text="AI ko audio do -> usi voice ka clone ready -> mic se bolo -> "
                 "game me samne wala wahi cloned voice sunega. Neeche 3 step "
                 "me sab saaf dikhega.",
            bg=BG, fg=MUTED, font=("Segoe UI", 10),
            wraplength=640, justify="left")
        sub.pack(anchor="w", pady=(2, 8))
        self._wrap_widgets.append(sub)

        # Footer pehle bottom par pack karo taaki scroll area ke
        # bawajood status/footer kabhi screen se bahar na jaye.
        footer = tk.Frame(self, bg=BG)
        footer.pack(side="bottom", fill="x", padx=14, pady=(4, 12))
        tk.Label(footer,
                 text=f"{VERSION}  •  Engine: Seed-VC (GPL-3.0)  •  Sab local PC par",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        tk.Button(footer, text="About / Credits", command=self.show_about,
                  bg=BG, fg=ACCENT, relief="flat", bd=0, padx=4,
                  font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="right")
        tk.Button(footer, text="Setup / Install chalao",
                  command=self.run_setup,
                  bg=BG, fg=ACCENT, relief="flat", bd=0, padx=4,
                  font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="right")

        # Scrollable body: height kam pade (scaling/chhoti screen)
        # to cards scroll honge, right/bottom kuch nahi katega.
        canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical",
                                  command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        body = tk.Frame(canvas, bg=BG)
        body_id = canvas.create_window((0, 0), window=body, anchor="nw")

        def _sync_scroll(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(body_id, width=canvas.winfo_width())

        body.bind("<Configure>", _sync_scroll)
        canvas.bind("<Configure>", _sync_scroll)

        def _on_mousewheel(event):
            if canvas.winfo_height() >= body.winfo_reqheight():
                return
            delta = getattr(event, "delta", 0)
            if delta:
                canvas.yview_scroll(int(-delta / 120), "units")
            elif getattr(event, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(1, "units")

        self.bind_all("<MouseWheel>", _on_mousewheel)
        self.bind_all("<Button-4>", _on_mousewheel)
        self.bind_all("<Button-5>", _on_mousewheel)


        # --- CORE card: AI voice change flow (sabse upar) ---
        core = self._card(body, "★  AI VOICE CHANGE  —  ASLI KAAM")
        self.core_step1_label = tk.Label(
            core, text="", bg=CARD, fg=TEXT,
            font=("Segoe UI", 12, "bold"), wraplength=640, justify="left")
        self.core_step1_label.pack(anchor="w", pady=(0, 4))
        self._wrap_widgets.append(self.core_step1_label)
        self.voice_badlo_btn = self._button(
            core, "🎙  VOICE BADLO — nayi audio upload karo (MP3/WAV)",
            self.change_voice, accent=True)
        self.voice_badlo_btn.config(font=("Segoe UI", 13, "bold"), pady=12)
        self.voice_badlo_btn.pack(fill="x", pady=(2, 8))
        self.consent_var = tk.BooleanVar(value=False)
        consent = tk.Checkbutton(
            core,
            text="Ye meri apni voice hai ya jiski hai uski permission hai",
            variable=self.consent_var, command=self._refresh_state,
            bg=CARD, fg=TEXT, selectcolor=BTN, activebackground=CARD,
            activeforeground=TEXT, font=("Segoe UI", 11, "bold"),
            wraplength=640, justify="left")
        consent.pack(anchor="w", pady=(0, 2))
        self._wrap_widgets.append(consent)
        self._label(
            core,
            "Sirf apni ya permission wali voice clone karo. Kisi famous "
            "person / YouTuber ki voice clone karne ka feature is app me "
            "nahi hai.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        self.ref_quality_label = tk.Label(
            core, text="", bg=CARD, fg=MUTED,
            font=("Segoe UI", 10, "bold"), wraplength=640, justify="left")
        self.ref_quality_label.pack(anchor="w", pady=(0, 8))
        self._wrap_widgets.append(self.ref_quality_label)
        self.core_step2_label = tk.Label(
            core,
            text="2) Mic se bolo -> real time me wahi cloned voice banegi "
                 "(card 4 me START LIVE dabao).",
            bg=CARD, fg=TEXT, font=("Segoe UI", 12, "bold"),
            wraplength=640, justify="left")
        self.core_step2_label.pack(anchor="w", pady=(0, 4))
        self._wrap_widgets.append(self.core_step2_label)
        self.core_step3_label = tk.Label(
            core, text="", bg=CARD, fg=TEXT,
            font=("Segoe UI", 12, "bold"), wraplength=640, justify="left")
        self.core_step3_label.pack(anchor="w")
        self._wrap_widgets.append(self.core_step3_label)
        self._label(
            core,
            "🌿 Natural voice ka sach: 100% insaan jaisi guarantee koi AI "
            "nahi de sakta. Lekin saaf reference + Natural preset + saaf "
            "mic se AI/robot wala ehsaas sabse kam hoga — yehi is app ki "
            "sabse badi priority hai.",
            muted=True, size=9).pack(anchor="w", pady=(8, 0))

        # --- Dashboard card (v2.0.0 Next Level) ---
        dash = self._card(body, "★  DASHBOARD  —  sab ready hai ya nahi")
        self.dash_labels = {}
        dash_rows = [
            ("voice", "🎙  Voice"),
            ("mirroring", "📱  Mirroring"),
            ("output", "🔊  Output"),
            ("obs", "🎥  OBS"),
            ("delay", "⚡  Delay preset"),
            ("natural", "🌿  Natural Voice"),
            ("mirrorq", "🖥  Mirror Quality"),
        ]
        for key, title in dash_rows:
            r = tk.Frame(dash, bg=CARD)
            r.pack(fill="x", pady=(1, 1))
            tk.Label(r, text=title, bg=CARD, fg=TEXT, width=17,
                     anchor="w", font=("Segoe UI", 10, "bold")).pack(side="left")
            lbl = tk.Label(r, text="…", bg=CARD, fg=MUTED, anchor="w",
                           font=("Segoe UI", 10), wraplength=340,
                           justify="left")
            lbl.pack(side="left", fill="x", expand=True)
            self.dash_labels[key] = lbl
            # Dashboard label wrap width refresh_dashboard me window
            # ke hisaab se set hoti hai (title ke baad jagah kam hai),
            # isliye aam wrap list me nahi dala.
        self.dash_refresh_btn = self._button(
            dash, "Dashboard refresh karo", self.refresh_dashboard)
        self.dash_refresh_btn.pack(fill="x", pady=(10, 0))

        # --- One Click Stream Setup card ---
        one = self._card(body, "★  ONE CLICK STREAM SETUP")
        self._label(
            one,
            "Ek button: Best Settings lagegi, mirroring app khulega, "
            "OBS khulega (installed ho to), aur neeche step-by-step "
            "checklist aayegi. Consent tick aur START LIVE tumhe khud "
            "dabana hai — live tumhari marzi se hi start hoga.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        self.mirror_kind_var = tk.StringVar(value=self.saved_mirror_kind)
        krow = tk.Frame(one, bg=CARD)
        krow.pack(fill="x", pady=(0, 8))
        for col in range(2):
            krow.columnconfigure(col, weight=1, uniform="kind")
        self.kind_wifi_btn = self._button(
            krow, "📶  Mirroring: WiFi",
            lambda: self._set_mirror_kind("wifi"))
        self.kind_wifi_btn.config(width=1)
        self.kind_wifi_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.kind_usb_btn = self._button(
            krow, "🔌  Mirroring: USB",
            lambda: self._set_mirror_kind("usb"))
        self.kind_usb_btn.config(width=1)
        self.kind_usb_btn.grid(row=0, column=1, sticky="ew")
        self.oneclick_btn = self._button(
            one, "🚀  ONE CLICK STREAM SETUP", self.one_click_setup,
            accent=True)
        self.oneclick_btn.config(font=("Segoe UI", 13, "bold"), pady=12)
        self.oneclick_btn.pack(fill="x")
        self.oneclick_status_label = tk.Label(
            one,
            text="Pehle upar consent tick karo aur mic/output chuno, "
                 "phir ye button dabao.",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.oneclick_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.oneclick_status_label)

        # --- Voice card ---
        v = self._card(body, "1.  VOICE  (reference)")
        self.voice_label = self._label(v, "", size=10)
        self.voice_label.pack(anchor="w")
        self._label(v, "Ye voice live conversion ke liye reference hai. "
                       "15-30 second ki saaf recording sabse best rehti hai.",
                    muted=True, size=9).pack(anchor="w", pady=(2, 8))
        row = tk.Frame(v, bg=CARD)
        row.pack(anchor="w")
        self._button(row, "Voice badlo (nayi audio upload)", self.change_voice).pack(side="left")
        self._label(v, "Consent wala tick sabse upar wale AI VOICE CHANGE "
                       "card me hai — bina tick START LIVE nahi chalega.",
                    muted=True, size=9).pack(anchor="w", pady=(10, 0))

        # --- Audio card ---
        a = self._card(body, "2.  AUDIO  (mic aur output)")
        self._label(a, "Device type", muted=True, size=9).pack(anchor="w")
        self.hostapi_var = tk.StringVar()
        self.hostapi_combo = self._combo(a, self.hostapi_var)
        self.hostapi_combo.pack(fill="x", pady=(2, 8))
        self.hostapi_combo.bind("<<ComboboxSelected>>", lambda e: self._fill_devices())

        self._label(a, "Mic (input) — jisse tum bologe", muted=True, size=9).pack(anchor="w")
        self.input_var = tk.StringVar()
        self.input_combo = self._combo(a, self.input_var)
        self.input_combo.pack(fill="x", pady=(2, 8))

        self._label(a, "Output — jahan changed voice jayegi "
                       "(iPhone cable wala USB sound card, ya Discord/OBS ke liye CABLE Input)",
                    muted=True, size=9).pack(anchor="w")
        self.output_var = tk.StringVar()
        self.output_combo = self._combo(a, self.output_var)
        self.output_combo.pack(fill="x", pady=(2, 4))
        self.output_combo.bind("<<ComboboxSelected>>",
                               lambda e: self._update_output_warning())
        self.output_warning = tk.Label(
            a, text="", bg=CARD, fg="#f0883e",
            font=("Segoe UI", 9, "bold"), wraplength=640, justify="left")
        self.output_warning.pack(anchor="w", pady=(0, 6))
        self._wrap_widgets.append(self.output_warning)

        row2 = tk.Frame(a, bg=CARD)
        row2.pack(anchor="w")
        self._button(row2, "Devices refresh karo", self.refresh_devices).pack(side="left")
        self.device_hint = self._label(a, "", muted=True, size=9)
        self.device_hint.pack(anchor="w", pady=(8, 0))

        # --- Quality card ---
        q = self._card(body, "3.  NATURAL VOICE QUALITY  (preset)")
        prow = tk.Frame(q, bg=CARD)
        prow.pack(fill="x")
        # Grid uniform columns: teeno preset hamesha barabar width me
        # window ke andar fit rahenge, scaling par right side nahi katega.
        for col in range(3):
            prow.columnconfigure(col, weight=1, uniform="preset")
        self.preset_buttons = {}
        for col, (key, preset) in enumerate(PRESETS.items()):
            b = self._button(prow, preset["label"],
                             lambda k=key: self.set_preset(k))
            b.config(width=1)  # grid column jitna chahe shrink ho sake
            b.grid(row=0, column=col, sticky="ew",
                   padx=(0, 6) if col < 2 else (0, 0))
            self.preset_buttons[key] = b
        self.delay_label = self._label(q, "", muted=True, size=9)
        self.delay_label.pack(anchor="w", pady=(8, 0))
        self._label(
            q,
            "🌿 AI jaisi voice na lage, iske liye:\n"
            "• Ganda mic input = robotic output ki sabse badi wajah. "
            "Mic munh ke paas rakho, gain itna ki awaaz phate nahi, "
            "pankha/AC band karo.\n"
            "• OBS me mic par Filters → Noise Suppression → RNNoise "
            "lagao (OBS me pehle se hai, BSD licence, koi install nahi).\n"
            "• Recorded audio ki gehri safai ke liye DeepFilterNet "
            "optional hai (card 8, MIT/Apache-2.0, official download).\n"
            "• Apni natural pitch me bolo — reference voice se bahut "
            "uncha ya bahut neecha bologe to voice AI jaisi lagegi.",
            muted=True, size=9).pack(anchor="w", pady=(8, 0))

        # --- Live card ---
        live = self._card(body, "4.  LIVE")
        brow = tk.Frame(live, bg=CARD)
        brow.pack(fill="x")
        for col in range(2):
            brow.columnconfigure(col, weight=1, uniform="live")
        self.start_btn = self._button(brow, "▶  START LIVE", self.start_live, accent=True)
        self.start_btn.config(font=("Segoe UI", 13, "bold"), pady=12, width=1)
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.stop_btn = self._button(brow, "■  STOP", self.stop_live, danger=True)
        self.stop_btn.config(font=("Segoe UI", 13, "bold"), pady=12, width=1)
        self.stop_btn.grid(row=0, column=1, sticky="ew")
        self.test_btn = self._button(
            live, "Test karo — 5 second bolo, changed voice suno", self.run_test)
        self.test_btn.pack(fill="x", pady=(10, 0))
        self.status_label = tk.Label(live, text="", bg=CARD, fg=TEXT,
                                     font=("Segoe UI", 10), wraplength=640,
                                     justify="left")
        self.status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.status_label)

        # --- Recorded audio clone card ---
        # Bolna nahi padega: pehle se recorded audio file do, wo upar
        # loaded reference voice me badal kar converted_audio me save hogi.
        rec = self._card(body, "5.  RECORDED AUDIO CLONE  (bolna nahi padega)")
        self._label(
            rec,
            "Pehle se recording ki hui audio file chuno — wo upar loaded "
            "reference voice (tumhari voice) me badal jayegi. Mic par bolne "
            "ki zaroorat nahi hai. 🌿 Ye Natural Voice mode hai: sabse "
            "achhi quality settings (steps 25, CFG 0.9) — time thoda "
            "zyada lagega, par voice sabse zyada insaan jaisi lagegi.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        self.choose_recorded_btn = self._button(
            rec, "Recorded audio chuno (MP3/WAV)", self.choose_recorded_audio)
        self.choose_recorded_btn.pack(fill="x")
        self.recorded_label = self._label(
            rec, "Abhi koi recorded audio nahi chuni hai.", size=10)
        self.recorded_label.pack(anchor="w", pady=(8, 0))
        self.clone_btn = self._button(
            rec, "CLONE KARO", self.clone_recorded_audio, accent=True)
        self.clone_btn.config(font=("Segoe UI", 13, "bold"), pady=12)
        self.clone_btn.pack(fill="x", pady=(10, 0))
        crow = tk.Frame(rec, bg=CARD)
        crow.pack(fill="x", pady=(10, 0))
        for col in range(2):
            crow.columnconfigure(col, weight=1, uniform="clone")
        self.play_clone_btn = self._button(
            crow, "▶  Clone suno (Play)", self.play_clone)
        self.play_clone_btn.config(width=1)
        self.play_clone_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.open_folder_btn = self._button(
            crow, "Folder kholo", self.open_converted_folder)
        self.open_folder_btn.config(width=1)
        self.open_folder_btn.grid(row=0, column=1, sticky="ew")
        self.clone_status_label = tk.Label(
            rec, text="Recorded audio chuno, consent tick karo, phir CLONE KARO dabao.",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.clone_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.clone_status_label)

        # --- iPhone mirroring card (USB + WiFi) ---
        mir = self._card(body, "6.  IPHONE MIRRORING  (USB / WiFi)")
        self._label(
            mir,
            "iPhone ki screen PC par lao — WiFi (AirPlay) ya USB cable se. "
            "Button dabane par PC par installed mirroring app khul jayega; "
            "na mile to neeche download guide aayegi.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        mrow = tk.Frame(mir, bg=CARD)
        mrow.pack(fill="x")
        for col in range(2):
            mrow.columnconfigure(col, weight=1, uniform="mirror")
        self.mirror_wifi_btn = self._button(
            mrow, "📶  WiFi Mirroring Start", lambda: self.start_mirroring("wifi"),
            accent=True)
        self.mirror_wifi_btn.config(width=1, pady=11)
        self.mirror_wifi_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.mirror_usb_btn = self._button(
            mrow, "🔌  USB Mirroring Start", lambda: self.start_mirroring("usb"),
            accent=True)
        self.mirror_usb_btn.config(width=1, pady=11)
        self.mirror_usb_btn.grid(row=0, column=1, sticky="ew")
        crow2 = tk.Frame(mir, bg=CARD)
        crow2.pack(fill="x", pady=(8, 0))
        for col in range(2):
            crow2.columnconfigure(col, weight=1, uniform="mirror2")
        self.mirror_check_btn = self._button(
            crow2, "iPhone USB check karo", self.check_iphone_usb)
        self.mirror_check_btn.config(width=1)
        self.mirror_check_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.mirror_guide_btn = self._button(
            crow2, "Download / Guide kholo", self.open_mirror_guide)
        self.mirror_guide_btn.config(width=1)
        self.mirror_guide_btn.grid(row=0, column=1, sticky="ew")
        self.mirror_status_label = tk.Label(
            mir,
            text="WiFi: iPhone aur PC same WiFi par rakho, phir iPhone me "
                 "Control Center → Screen Mirroring → PC ka naam chuno.\n"
                 "USB: cable lagao, iPhone unlock karke Trust dabao, "
                 "Developer Mode ON rakho (Settings → Privacy & Security).",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.mirror_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.mirror_status_label)
        sach = tk.Label(
            mir,
            text="Sach ye hai: Mirroring = sirf screen PC par aati hai. "
                 "Changed voice game me cable se hi jayegi — upar Output me "
                 "USB sound card chuno (iPhone cable route), ya Discord/OBS "
                 "ke liye CABLE Input. Mirroring join karne se voice apne "
                 "aap game me nahi jayegi.\n"
                 "OBS tip: mirror window ko Window Capture me lo, mirror "
                 "audio OFF rakho warna echo aayega.",
            bg=CARD, fg="#f0883e", font=("Segoe UI", 9, "bold"),
            wraplength=640, justify="left")
        sach.pack(anchor="w", pady=(8, 0))
        self._wrap_widgets.append(sach)
        sach8k = tk.Label(
            mir,
            text="🖥 8K QUALITY KA SACH: iPhone AirPlay mirroring asal me "
                 "~1080p tak hi bhejta hai. iPhone 14 Pro Max ki screen "
                 "khud 1290x2796 hai — 8K (7680x4320) nahi hai. Isliye "
                 "'real 8K mirroring' possible hi nahi hai; 8K ka matlab "
                 "sirf saaf upscale hoga, asli detail nahi badhegi. "
                 "Jhootha real-8K dawa ye app nahi karegi.\n"
                 "Best quality recipe card 7 ke A hisse me hai — USB "
                 "mirroring sabse saaf source hai.",
            bg=CARD, fg="#f0883e", font=("Segoe UI", 10, "bold"),
            wraplength=640, justify="left")
        sach8k.pack(anchor="w", pady=(8, 0))
        self._wrap_widgets.append(sach8k)

        # --- Quality + no-delay setup card ---
        # Sach: zero delay possible nahi hai. USB mirroring sabse kam
        # delay, WiFi AirPlay audio me delay + cuts aate hain, isliye
        # game sound wired loopback se lena sabse tez aur saaf hai.
        qual = self._card(body, "7.  QUALITY + NO DELAY SETUP")
        self._label(
            qual,
            "Zero delay possible nahi hai — lekin sahi setup se delay "
            "itna kam ho jayega ki game me pata nahi chalega.",
            size=10, bold=True).pack(anchor="w", pady=(0, 8))

        self._label(qual, "A) Mirroring best quality (8K ka sach + recipe)",
                    size=10, bold=True).pack(anchor="w")
        self._label(
            qual,
            "Sach pehle: AirPlay mirroring ~1080p tak bhejta hai, "
            "iPhone 14 Pro Max ki screen 1290x2796 hai — real 8K "
            "mirroring possible nahi, 8K matlab sirf upscale.\n"
            "Best quality recipe:\n"
            "• Ranking: USB cable (sabse saaf source, sabse kam delay) "
            "> WiFi 5GHz > WiFi 2.4GHz (sabse zyada delay/cut).\n"
            "• WiFi par ho to iPhone aur PC dono 5GHz wale same WiFi "
            "par rakho, router paas rakho, beech me deewar kam rakho. "
            "Mirror app me quality 1080p60 chuno.\n"
            "• Mirror window ko bada/fullscreen rakho taaki OBS ko "
            "poori quality mile, chhoti window matlab ghata hua "
            "picture.\n"
            "• OBS: Window Capture, canvas 1080x1920 (vertical live "
            "ke liye yahi sahi hai — 8K canvas live ko bhari aur "
            "delay wala karega, quality nahi badhayega), scaling "
            "Lanczos, encoder NVENC, bitrate 6000-8000 Kbps.\n"
            "• YouTube 1440p upscale trick: kuch log output bada "
            "karke YouTube se behtar codec lete hain. Vertical live "
            "me iska fayda pakka nahi hai aur GPU/bitrate load "
            "badhega — pehle 1080x1920 par test karo, phir chaaho to "
            "1440x2560 try karke khud compare karo.\n"
            "🎬 Recording Quality (live ke liye NAHI): sirf recording "
            "chahiye to OBS canvas 2160x3840 (4K vertical upscale) "
            "ya 4320x7680 (8K vertical upscale), Lanczos, NVENC, "
            "bitrate bahut zyada rakho. Warning: file bahut badi "
            "hogi, GPU load aur delay badhega, aur asli detail "
            "1080p source se zyada nahi hogi — sirf bada upscale "
            "milega.",
            muted=True, size=9).pack(anchor="w", pady=(2, 8))

        self._label(qual, "B) Game sound bina delay ke (sabse zaroori)",
                    size=10, bold=True).pack(anchor="w")
        self._label(
            qual,
            "Game sound mirror se MAT lo — WiFi mirror audio me "
            "100-250ms delay aur beech-beech me cut aata hai.\n"
            "Wired loopback route (tez + saaf):\n"
            "iPhone → Lightning adapter → TRRS splitter → splitter ke "
            "HEADPHONE socket se aux cable → PC line-in / USB sound "
            "card ke mic input → wahan se apne headphone me suno.\n"
            "• Windows Sound settings me us line-in par 'Listen to "
            "this device' ON karo (ya OBS me monitoring ON karo).\n"
            "• OBS me mirror audio OFF rakho, game sound ke liye wahi "
            "line-in input chuno — warna double awaaz/echo aayega.\n"
            "• Sab audio devices ka sample rate 48000 Hz rakho "
            "(Windows Sound → device → Properties → Advanced), aur "
            "'Exclusive mode' wala tick hata do — rate alag-alag "
            "hone se resampling delay aur cut aata hai.",
            muted=True, size=9).pack(anchor="w", pady=(2, 8))

        self._label(qual, "C) Real time voice change — delay kam rakho",
                    size=10, bold=True).pack(anchor="w")
        self._label(
            qual,
            "• Natural voice ke liye Natural preset rakho "
            "(~750-950ms estimate). Fast ~550-750ms — delay kam par "
            "AI wala ehsaas zyada. Sabse Natural ~1000-1300ms — "
            "style sabse zyada, callout late.\n"
            "• Device type MME ya Windows WASAPI rakho, WDM-KS par "
            "device/sample-rate ki dikkat aa sakti hai.\n"
            "• Mic aur output dono ka sample rate 48000 Hz match rakho.\n"
            "• Live ke time GPU par dusra heavy kaam (game render, "
            "dusra AI app) mat chalao — voice atakegi aur delay badhega.",
            muted=True, size=9).pack(anchor="w", pady=(2, 10))

        qrow = tk.Frame(qual, bg=CARD)
        qrow.pack(fill="x")
        for col in range(2):
            qrow.columnconfigure(col, weight=1, uniform="quality")
        self.delay_check_btn = self._button(
            qrow, "Delay Check karo", self.check_delay, accent=True)
        self.delay_check_btn.config(width=1, pady=11)
        self.delay_check_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.best_settings_btn = self._button(
            qrow, "Best Settings Lagao", self.apply_best_settings,
            accent=True)
        self.best_settings_btn.config(width=1, pady=11)
        self.best_settings_btn.grid(row=0, column=1, sticky="ew")
        self.quality_status_label = tk.Label(
            qual,
            text="Delay Check dabao — mic/output ka sample rate aur "
                 "settings check karke report dunga. "
                 "Best Settings se Natural preset + sahi device type lag jayega.",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.quality_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.quality_status_label)

        # --- Modules card (v2.0.0: sab repo ek software me) ---
        mod = self._card(body, "8.  MODULES  —  sab engine ek jagah")
        self._label(
            mod,
            "Har kaam ka best open-source engine alag module me joda hai. "
            "Jo driver/runtime ki wajah se app ke andar embed nahi ho sakta, "
            "wo official download se aayega aur app use khud dhundh legi — "
            "jhootha 'sab andar hai' dawa nahi hai. Credit CREDITS.md me hai.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        self.module_labels = {}
        module_rows = [
            ("voice", "🎙 Voice — Seed-VC (clone + live)"),
            ("mirroring", "📱 Mirroring — iPhoneMirror / uxplay-windows"),
            ("virtual_audio", "🔌 Virtual Audio — VB-CABLE"),
            ("obs", "🎥 OBS — obs-websocket check"),
            ("clean", "🧹 Clean Voice — RNNoise / DeepFilterNet"),
        ]
        for key, title in module_rows:
            r = tk.Frame(mod, bg=CARD)
            r.pack(fill="x", pady=(1, 1))
            tk.Label(r, text=title, bg=CARD, fg=TEXT, anchor="w",
                     font=("Segoe UI", 10, "bold")).pack(side="left")
            lbl = tk.Label(r, text="…", bg=CARD, fg=MUTED, anchor="e",
                           font=("Segoe UI", 10))
            lbl.pack(side="right")
            self.module_labels[key] = lbl
        mrow2 = tk.Frame(mod, bg=CARD)
        mrow2.pack(fill="x", pady=(10, 0))
        for col in range(3):
            mrow2.columnconfigure(col, weight=1, uniform="modules")
        for col, (text, key) in enumerate([
                ("Mirroring download", "iphonemirror"),
                ("VB-CABLE download", "vb_cable"),
                ("OBS download", "obs")]):
            b = self._button(mrow2, text,
                             lambda k=key: self.open_official_download(k))
            b.config(width=1)
            b.grid(row=0, column=col, sticky="ew",
                   padx=(0, 6) if col < 2 else (0, 0))
        mrow3 = tk.Frame(mod, bg=CARD)
        mrow3.pack(fill="x", pady=(8, 0))
        for col in range(3):
            mrow3.columnconfigure(col, weight=1, uniform="modules2")
        for col, (text, key) in enumerate([
                ("WiFi mirror (uxplay)", "uxplay_windows"),
                ("Clean voice guide", "deepfilternet"),
                ("Modules refresh", None)]):
            if key:
                b = self._button(mrow3, text,
                                 lambda k=key: self.open_official_download(k))
            else:
                b = self._button(mrow3, text, self.refresh_modules)
            b.config(width=1)
            b.grid(row=0, column=col, sticky="ew",
                   padx=(0, 6) if col < 2 else (0, 0))
        self._label(
            mod,
            "Clean voice: OBS me mic par Filters → Noise Suppression → "
            "RNNoise chuno (OBS me pehle se hai, alag install nahi). "
            "Recorded audio ki gehri safai ke liye DeepFilterNet optional "
            "hai — 'Clean voice guide' se official page khulega. "
            "3-OPTIONAL-COMPONENTS.bat se bhi optional cheezein ek-ek "
            "karke official jagah se la sakte ho.",
            muted=True, size=9).pack(anchor="w", pady=(10, 0))

        # --- OBS connect card ---
        obsc = self._card(body, "9.  OBS CONNECT  (canvas check)")
        self._label(
            obsc,
            "OBS khula ho aur Tools → WebSocket Server Settings ON ho to "
            "app OBS se connect karke canvas size check kar degi "
            "(1080x1920 vertical hai ya nahi). Password wahi dalo jo OBS "
            "me set hai — wo sirf is PC ki settings me rahega, kahin "
            "bheja nahi jayega.",
            muted=True, size=9).pack(anchor="w", pady=(0, 8))
        orow = tk.Frame(obsc, bg=CARD)
        orow.pack(fill="x")
        tk.Label(orow, text="Host", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        self.obs_host_var = tk.StringVar(value=self.saved_obs_host)
        tk.Entry(orow, textvariable=self.obs_host_var, width=14,
                 bg=BTN, fg=TEXT, insertbackground=TEXT,
                 relief="flat").pack(side="left", padx=(4, 10))
        tk.Label(orow, text="Port", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        self.obs_port_var = tk.StringVar(value=str(self.saved_obs_port))
        tk.Entry(orow, textvariable=self.obs_port_var, width=7,
                 bg=BTN, fg=TEXT, insertbackground=TEXT,
                 relief="flat").pack(side="left", padx=(4, 10))
        tk.Label(orow, text="Password", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        self.obs_password_var = tk.StringVar(value=self.saved_obs_password)
        tk.Entry(orow, textvariable=self.obs_password_var, width=16,
                 show="•", bg=BTN, fg=TEXT, insertbackground=TEXT,
                 relief="flat").pack(side="left", padx=(4, 0))
        orow2 = tk.Frame(obsc, bg=CARD)
        orow2.pack(fill="x", pady=(10, 0))
        for col in range(2):
            orow2.columnconfigure(col, weight=1, uniform="obs")
        self.obs_open_btn = self._button(orow2, "OBS kholo", self.open_obs)
        self.obs_open_btn.config(width=1)
        self.obs_open_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.obs_check_btn = self._button(
            orow2, "OBS connect + canvas check", self.check_obs,
            accent=True)
        self.obs_check_btn.config(width=1)
        self.obs_check_btn.grid(row=0, column=1, sticky="ew")
        self.obs_status_label = tk.Label(
            obsc,
            text="OBS kholo, WebSocket Server ON karo, phir check dabao.",
            bg=CARD, fg=TEXT, font=("Segoe UI", 10), wraplength=640,
            justify="left")
        self.obs_status_label.pack(anchor="w", pady=(10, 0))
        self._wrap_widgets.append(self.obs_status_label)


    # ---------------- reference quality (natural voice) ----------------
    @staticmethod
    def _read_audio_mono(path, max_seconds=60):
        """Audio ko mono float samples me padho. soundfile ho to sab
        format, warna stdlib wave se sirf WAV. (samples, sr) ya None."""
        try:
            import soundfile as sf
            data, sr = sf.read(str(path), dtype="float32",
                               always_2d=True)
            mono = [float(sum(row) / len(row)) for row in data]
            return mono[: int(sr * max_seconds)], int(sr)
        except Exception:
            pass
        try:
            import wave
            with wave.open(str(path), "rb") as w:
                sr = w.getframerate()
                ch = w.getnchannels()
                width = w.getsampwidth()
                frames = w.readframes(min(w.getnframes(),
                                          sr * max_seconds))
            if width == 2:
                vals = struct.unpack("<%dh" % (len(frames) // 2), frames)
                scale = 32768.0
            elif width == 4:
                vals = struct.unpack("<%di" % (len(frames) // 4), frames)
                scale = 2147483648.0
            elif width == 1:
                vals = [b - 128 for b in frames]
                scale = 128.0
            else:
                return None
            mono = []
            for i in range(0, len(vals) - ch + 1, ch):
                mono.append(sum(vals[i:i + ch]) / ch / scale)
            return mono, sr
        except Exception:
            return None

    @staticmethod
    def _estimate_pitch_hz(samples, sr):
        """Loud frames par autocorrelation se pitch ka andaza (Hz).
        Pakka measurement nahi, sirf salah ke liye. Na mile to None."""
        if sr <= 0 or len(samples) < sr // 2:
            return None
        # 16kHz ke aas-paas downsample karke hisaab halka rakho
        step = max(1, int(round(sr / 16000)))
        ds = samples[::step]
        dsr = sr / step
        frame = int(dsr * 0.04)
        if frame < 80:
            return None
        # sabse loud 12 frames chuno
        cands = []
        for start in range(0, len(ds) - frame, frame):
            seg = ds[start:start + frame]
            rms = math.sqrt(sum(x * x for x in seg) / frame)
            cands.append((rms, start))
        cands.sort(reverse=True)
        min_lag = int(dsr / 400)   # 400 Hz se uncha nahi
        max_lag = int(dsr / 60)    # 60 Hz se neecha nahi
        pitches = []
        for rms, start in cands[:12]:
            if rms < 0.02:
                continue
            seg = ds[start:start + frame]
            mean = sum(seg) / frame
            seg = [x - mean for x in seg]
            best_lag, best_val = None, 0.0
            energy = sum(x * x for x in seg) or 1.0
            for lag in range(min_lag, min(max_lag, frame - 1)):
                val = sum(seg[i] * seg[i + lag]
                          for i in range(frame - lag)) / energy
                if val > best_val:
                    best_val, best_lag = val, lag
            if best_lag and best_val > 0.45:
                pitches.append(dsr / best_lag)
        if not pitches:
            return None
        pitches.sort()
        return pitches[len(pitches) // 2]

    @classmethod
    def analyze_reference_quality(cls, path):
        """Reference audio quality check: (ok True/False/None, text).
        Duration, volume, shor (SNR andaza), clipping, pitch.
        Kharab reference = AI jaisi voice, ye saaf batao."""
        path = Path(path)
        if not path.exists():
            return (False, "🔴 Reference audio nahi mili — VOICE BADLO "
                           "se saaf 15-30 second ki recording do, warna "
                           "voice AI jaisi lagegi.")
        got = cls._read_audio_mono(path)
        if not got:
            return (None, "🟡 Reference quality check nahi ho paya "
                          "(format padh nahi paya). Saaf 15-30 second, "
                          "band kamre ki recording sabse best rehti hai.")
        samples, sr = got
        if not samples or sr <= 0:
            return (False, "🔴 Reference audio khaali lagti hai — saaf "
                           "15-30 second ki recording do.")
        dur = len(samples) / sr
        peak = max(abs(x) for x in samples)
        rms_all = math.sqrt(sum(x * x for x in samples) / len(samples))
        clip_pct = 100.0 * sum(1 for x in samples
                               if abs(x) > 0.99) / len(samples)
        frame = max(1, int(sr * 0.02))
        frame_db = []
        for start in range(0, len(samples) - frame + 1, frame):
            seg = samples[start:start + frame]
            r = math.sqrt(sum(x * x for x in seg) / frame)
            frame_db.append(20 * math.log10(r) if r > 1e-9 else -90.0)
        frame_db.sort()
        def pct(q):
            if not frame_db:
                return -90.0
            return frame_db[min(len(frame_db) - 1,
                                int(q * len(frame_db)))]
        noise_db = pct(0.10)      # shor ka andaza (sabse shaant hisse)
        speech_db = pct(0.90)     # bolne ki awaaz ka level
        snr = speech_db - noise_db
        silence_pct = 100.0 * sum(1 for d in frame_db
                                  if d < -50) / max(1, len(frame_db))
        pitch = cls._estimate_pitch_hz(samples, sr)

        problems = []
        if dur < 8:
            problems.append(f"bahut chhoti hai ({dur:.0f}s) — 15-30s do")
        elif dur < 12:
            problems.append(f"thodi chhoti hai ({dur:.0f}s) — 15-30s best hai")
        if peak < 0.08 or rms_all < 0.01:
            problems.append("volume bahut kam hai — mic paas rakh kar "
                            "tez saaf bolo")
        if clip_pct > 0.5:
            problems.append("awaaz phat rahi hai (clipping) — volume/"
                            "gain kam karke dobara record karo")
        # SNR andaza tabhi bharosemand hai jab recording me shaant
        # hisse hon jahan shor naapa ja sake. Lagatar bolti recording
        # me shaant hissa hi nahi hota — wahan galat warning mat do.
        snr_reliable = noise_db < -25 or silence_pct > 3
        if snr_reliable and snr < 15:
            problems.append(f"peeche shor zyada hai (SNR andaza "
                            f"{snr:.0f} dB) — pankha/AC band, band kamra")
        elif snr_reliable and snr < 22:
            problems.append(f"halka shor hai (SNR andaza {snr:.0f} dB) "
                            "— aur saaf recording se voice aur natural hogi")
        if silence_pct > 55:
            problems.append("aadhi se zyada khaamoshi hai — lagatar "
                            "bolti hui recording do")

        pitch_text = ""
        if pitch:
            pitch_text = (f" Pitch andaza ~{pitch:.0f} Hz — mic par isi "
                          "ke aas-paas apni natural pitch me bolo, bahut "
                          "uncha/neecha bologe to AI jaisa lagega.")
        if problems:
            hard = (dur < 8 or peak < 0.08 or clip_pct > 0.5
                    or (snr_reliable and snr < 15))
            icon = "🔴" if hard else "🟡"
            return (False if hard else None,
                    f"{icon} Reference quality: {dur:.0f}s — "
                    + "; ".join(problems)
                    + ". Kharab reference par voice AI/robot jaisi "
                      "lagegi." + pitch_text)
        snr_text = f" (SNR andaza {snr:.0f} dB)" if snr_reliable else ""
        return (True,
                f"🟢 Reference quality achhi hai: {dur:.0f}s, saaf awaaz"
                f"{snr_text}. Isi se voice sabse natural "
                "banegi." + pitch_text)

    def _reference_quality(self):
        """Cache ke saath quality check (dashboard baar-baar refresh
        hota hai, har baar file nahi padhni)."""
        try:
            st = Path(self.reference_path).stat()
            key = (self.reference_path, st.st_mtime, st.st_size)
        except Exception:
            key = (self.reference_path, None, None)
        if getattr(self, "_ref_quality_key", None) != key:
            self._ref_quality_key = key
            self._ref_quality = self.analyze_reference_quality(
                self.reference_path)
        return self._ref_quality

    # ---------------- dashboard / one click (v2.0.0) ----------------

    @staticmethod
    def classify_output_route(output_name):
        """Output route: (ok True/False/None, bada saaf text).
        Samne wala sunega ya nahi, yehi asal baat hai."""
        name = (output_name or "").strip()
        low = name.lower()
        if not name:
            return (False, "🔴 Output nahi chuna — samne wala kuch "
                           "nahi sunega. Card 2 me output chuno.")
        if "cable input" in low:
            return (True, f"🟢 {name} — Discord/OBS route. Samne wala "
                          "cloned voice sunega (Discord/OBS me mic "
                          "'CABLE Output' rakho).")
        # USB sound card ka naam aksar "Speakers (USB Audio Device)"
        # hota hai — isliye USB pehle check karo, lekin USB headset/
        # headphone par samne wala nahi sunega.
        if "usb" in low and not any(w in low for w in (
                "headphone", "headset", "earphone")):
            return (True, f"🟢 {name} — game cable route. Is USB sound "
                          "card se cable iPhone ke mic me jaye to "
                          "samne wala cloned voice sunega.")
        if any(w in low for w in ("speaker", "headphone", "headset",
                                  "earphone")):
            return (False, f"🔴 {name} — ye speaker/headphone hai, "
                           "samne wala NAHI sunega! Game ke liye USB "
                           "sound card (cable route) ya Discord/OBS ke "
                           "liye CABLE Input chuno.")
        return (None, f"🟡 {name} — check karo: ye wahi USB sound card "
                      "hai jisse cable iPhone me ja rahi hai? Haan to "
                      "samne wala sunega, nahi to nahi sunega.")

    @staticmethod
    def build_dashboard_state(reference_exists, reference_name, consent,
                              mirror_wifi_name, mirror_usb_name,
                              mirror_running, output_name, obs_found,
                              obs_ok, obs_text, preset_key,
                              ref_quality=None, mirror_kind="wifi"):
        """Dashboard ki 5 line: (ok True/False/None, text).
        None = abhi check nahi hua / beech ki haalat (peela)."""
        out = {}
        if reference_exists and consent:
            out["voice"] = (True, f"🟢 Clone ready — {reference_name} ki voice, consent tick hai")
        elif reference_exists:
            out["voice"] = (None, f"🟡 {reference_name} loaded hai — "
                                  "clone ready karne ke liye upar consent "
                                  "tick karo")
        else:
            out["voice"] = (False, "🔴 Voice file nahi mili — Voice badlo se chuno")
        if mirror_running:
            out["mirroring"] = (True, "🟢 Mirroring app chal raha hai — "
                                      "iPhone se join karo")
        elif mirror_wifi_name or mirror_usb_name:
            names = " + ".join(n for n in (mirror_wifi_name,
                                           mirror_usb_name) if n)
            out["mirroring"] = (None, f"🟡 {names} mila hai, start karna baki hai")
        else:
            out["mirroring"] = (False, "🔴 Mirroring app nahi mila — "
                                       "card 8 se official download karo")
        out["output"] = Launcher.classify_output_route(output_name)
        if obs_ok is True:
            out["obs"] = (True, f"🟢 {obs_text}")
        elif obs_ok is False:
            out["obs"] = (False, f"🔴 {obs_text}")
        elif obs_found:
            out["obs"] = (None, "🟡 OBS mila hai, card 9 se connect check karo")
        else:
            out["obs"] = (False, "🔴 OBS nahi mila — card 8 se official download karo")
        preset = PRESETS.get(preset_key, PRESETS["balanced"])
        if preset_key == "fast":
            out["delay"] = (True, "🟢 Fast — game ke liye sabse kam delay "
                                  "(~550-750ms estimate)")
        elif preset_key == "balanced":
            out["delay"] = (None, "🟡 Natural (~750-950ms) — delay thoda "
                                  "zyada, voice zyada insaan jaisi")
        else:
            out["delay"] = (None, f"🟡 {preset['label']} "
                                  "(~1000-1300ms) — sabse natural, "
                                  "callout late jayega")
        # Natural Voice mode: preset + reference quality dono
        ref_ok, ref_text = ref_quality if ref_quality else (None, "")
        if preset_key == "fast":
            nat = (None, "🟡 Fast mode — delay kam, par AI/robot wala "
                         "ehsaas zyada ho sakta hai. Natural ke liye "
                         "card 3 me Natural ya Sabse Natural chuno. "
                         "Recorded clone hamesha sabse achhi quality "
                         "(steps 25) me banta hai.")
        elif preset_key == "balanced":
            nat = (True, "🟢 Natural mode ON — live voice insaan jaisi, "
                         "delay balanced. Recorded clone sabse achhi "
                         "quality (steps 25, CFG 0.9) me banta hai.")
        else:
            nat = (True, "🟢 Sabse Natural mode ON — same tune/style "
                         "sabse zyada, AI wala ehsaas sabse kam, delay "
                         "sabse zyada. Recorded clone bhi sabse achhi "
                         "quality me banta hai.")
        if ref_ok is False:
            nat = (False, "🔴 Reference kharab hai to preset jo bhi ho, "
                          "voice AI jaisi lagegi. Upar quality warning "
                          "dekho aur saaf 15-30s recording do.")
        elif ref_ok is None and ref_text:
            nat = (None, nat[1] + " Reference aur saaf ho to aur "
                                  "natural hogi.")
        out["natural"] = nat
        # Mirror quality status: source + expected quality + OBS check
        if mirror_kind == "usb":
            src = "USB mirroring (sabse saaf source, ~1080p)"
            src_ok = True
        else:
            src = "WiFi mirroring (5GHz par 1080p60 expected; " \
                  "2.4GHz par cut/delay hoga)"
            src_ok = None
        if not mirror_running:
            out["mirrorq"] = (None, f"🟡 Source chuna hai: {src}. "
                                    "Mirroring start karna baki hai. "
                                    "Real 8K possible nahi — 1080p "
                                    "source ka saaf upscale hi milega.")
        elif obs_ok is True:
            out["mirrorq"] = (src_ok, f"{'🟢' if src_ok else '🟡'} "
                                      f"{src} chal raha hai. OBS canvas "
                                      "sahi hai — Window Capture, "
                                      "Lanczos, NVENC, 6000-8000 Kbps "
                                      "checklist card 7 me hai.")
        else:
            out["mirrorq"] = (None, f"🟡 {src} chal raha hai. OBS "
                                    "setting check baki hai: canvas "
                                    "1080x1920, Window Capture, "
                                    "Lanczos, NVENC, bitrate "
                                    "6000-8000 (card 7 + card 9).")
        return out

    def refresh_dashboard(self):
        wifi = self.find_mirror_app("wifi")
        usb = self.find_mirror_app("usb")
        running = self.mirror_proc is not None and \
            self.mirror_proc.poll() is None
        state = self.build_dashboard_state(
            Path(self.reference_path).exists(),
            Path(self.reference_path).name,
            bool(self.consent_var.get()),
            wifi[0] if wifi else None,
            usb[0] if usb else None,
            running,
            self.output_var.get() if hasattr(self, "output_var") else "",
            bool(self.find_obs_app()),
            self.obs_ok, self.obs_status_text, self.preset_key,
            ref_quality=self._reference_quality(),
            mirror_kind=(self.mirror_kind_var.get()
                         if hasattr(self, "mirror_kind_var") else "wifi"))
        colors = {True: "#3fb950", False: "#f85149", None: "#d29922"}
        # Core flow ke 3 step bade aksharon me update karo
        if hasattr(self, "core_step1_label"):
            ref_name = Path(self.reference_path).name
            if Path(self.reference_path).exists() and self.consent_var.get():
                self.core_step1_label.config(
                    fg=colors[True],
                    text=f"1) Audio mil gayi ✅  Clone ready hai — "
                         f"{ref_name} ki voice. Badalni ho to neeche "
                         f"VOICE BADLO dabao.")
            elif Path(self.reference_path).exists():
                self.core_step1_label.config(
                    fg=colors[None],
                    text=f"1) Audio loaded hai: {ref_name} — clone ready "
                         f"karne ke liye neeche consent tick karo.")
            else:
                self.core_step1_label.config(
                    fg=colors[False],
                    text="1) Pehle apni voice ki audio do — neeche "
                         "VOICE BADLO dabakar MP3/WAV upload karo.")
            ok3, text3 = state["output"]
            self.core_step3_label.config(
                fg=colors[ok3], text="3) Samne wala sune — " + text3)
            if hasattr(self, "ref_quality_label"):
                qok, qtext = self._reference_quality()
                self.ref_quality_label.config(
                    fg=colors[qok], text=qtext)
        wrap = max(240, self.winfo_width() - 235)
        for key, (ok, text) in state.items():
            lbl = self.dash_labels.get(key)
            if lbl is not None:
                lbl.config(text=text, fg=colors[ok], wraplength=wrap)
        self.refresh_modules()

    def _set_mirror_kind(self, kind):
        self.mirror_kind_var.set(kind)
        self._refresh_kind_buttons()
        self._save_settings()

    def _refresh_kind_buttons(self):
        if not hasattr(self, "kind_wifi_btn"):
            return
        kind = self.mirror_kind_var.get()
        self.kind_wifi_btn.config(
            bg=ACCENT if kind == "wifi" else BTN,
            fg=ACCENT_TEXT if kind == "wifi" else TEXT)
        self.kind_usb_btn.config(
            bg=ACCENT if kind == "usb" else BTN,
            fg=ACCENT_TEXT if kind == "usb" else TEXT)

    @staticmethod
    def build_oneclick_checklist(kind, mirror_name, obs_found,
                                 output_name):
        """One Click ke baad ki step-by-step checklist (Hinglish)."""
        lines = ["✅ Best Settings lag gayi (Natural preset + sahi device type)."]
        if mirror_name:
            lines.append(f"✅ Mirroring app khul gaya: {mirror_name}")
        else:
            lines.append("⚠ Mirroring app nahi mila — card 8 se official "
                         "download karke install karo, phir ye button "
                         "dobara dabao.")
        if kind == "wifi":
            lines.append("1) iPhone aur PC same 5GHz WiFi par rakho.")
            lines.append("2) iPhone: Control Center → Screen Mirroring "
                         "→ PC ka naam chuno.")
        else:
            lines.append("1) iPhone USB cable se lagao, unlock karke "
                         "Trust dabao.")
            lines.append("2) Mirroring app ki window me screen aani chahiye.")
        if obs_found:
            lines.append("✅ OBS khul gaya — mirror window ko Window "
                         "Capture me lo, canvas 1080x1920, mirror audio OFF.")
        else:
            lines.append("⚠ OBS nahi mila — card 8 se official OBS "
                         "download karo.")
        ok_route, route_text = Launcher.classify_output_route(output_name)
        if ok_route is True:
            lines.append("✅ " + route_text)
        else:
            lines.append("⚠ " + route_text)
        lines.append("3) Game sound cable se lo (card 7 ka B hissa), "
                     "mirror sound band rakho.")
        lines.append("4) Sab ready lage to upar consent tick karke "
                     "START LIVE dabao. Live tumhari marzi se hi start hoga.")
        return lines

    def one_click_setup(self):
        kind = self.mirror_kind_var.get()
        # 1) Best settings (Fast + MME/WASAPI), jo badla wo card 7 me dikhega
        self.apply_best_settings()
        # 2) Mirroring app kholo (na mile to card 6 me guide aayegi)
        found = self.find_mirror_app(kind)
        self.start_mirroring(kind)
        # 3) OBS kholo agar installed hai
        obs = self.find_obs_app()
        if obs:
            self.open_obs()
        lines = self.build_oneclick_checklist(
            kind, found[0] if found else None, bool(obs),
            self.output_var.get())
        self.oneclick_status_label.config(text="\n".join(lines))
        self._save_settings()
        self.refresh_dashboard()

    # ---------------- modules (v2.0.0) ----------------
    def open_official_download(self, key):
        url = OFFICIAL_DOWNLOADS.get(key)
        if not url:
            return
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            log_line("download page fail:\n" + traceback.format_exc())

    @classmethod
    def _module_search_dirs(cls):
        dirs = [MODULES_DIR, MIRROR_DIR, ROOT_DIR]
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA",
                    "APPDATA"):
            base = os.environ.get(env)
            if base:
                dirs.append(Path(base))
                dirs.append(Path(base) / "Programs")
        return dirs

    @classmethod
    def find_obs_app(cls, search_dirs=None, which=None):
        """OBS exe dhundho: modules/obs, Program Files obs-studio, PATH."""
        which = which or shutil.which
        dirs = search_dirs if search_dirs is not None \
            else cls._module_search_dirs()
        for d in dirs:
            for cand in (Path(d) / "obs" / "bin" / "64bit" / "obs64.exe",
                         Path(d) / "obs-studio" / "bin" / "64bit" / "obs64.exe",
                         Path(d) / "obs64.exe", Path(d) / "obs.exe"):
                try:
                    if cand.is_file():
                        return str(cand)
                except Exception:
                    continue
            try:
                if Path(d).is_dir():
                    for sub in Path(d).glob("*/bin/64bit/obs64.exe"):
                        if sub.is_file():
                            return str(sub)
            except Exception:
                continue
        for exe in OBS_EXE_NAMES:
            found = which(exe)
            if found:
                return found
        return None

    def open_obs(self):
        path = self.find_obs_app()
        if not path:
            self.obs_ok = False
            self.obs_status_text = "OBS nahi mila — card 8 se official download karo"
            self.obs_status_label.config(text=self.obs_status_text)
            self.refresh_dashboard()
            return
        try:
            kwargs = {"cwd": str(Path(path).parent)}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self.obs_proc = subprocess.Popen([path], **kwargs)
            self.obs_status_label.config(
                text="OBS khul gaya ✅  Tools → WebSocket Server Settings "
                     "ON karo, password set karo, phir yahan wahi password "
                     "daalkar 'OBS connect + canvas check' dabao.")
        except Exception:
            log_line("OBS launch fail:\n" + traceback.format_exc())
            self.obs_status_label.config(
                text=f"OBS khul nahi paya ({path}). Use khud kholo.")

    def refresh_modules(self):
        if not hasattr(self, "module_labels"):
            return
        voice_ok = (SEEDVC_DIR / "real-time-gui.py").exists()
        wifi = self.find_mirror_app("wifi")
        usb = self.find_mirror_app("usb")
        outs = []
        for info in self.devices_by_hostapi.values():
            outs += [n for n, _ in info.get("output", [])]
        cable = any("CABLE Input" in o for o in outs)
        obs = self.find_obs_app()
        status = {
            "voice": ("🟢 installed" if voice_ok
                      else "🔴 1-INSTALL chalao"),
            "mirroring": ("🟢 " + " + ".join(
                n for n in (wifi[0] if wifi else None,
                            usb[0] if usb else None) if n)
                if (wifi or usb) else "🔴 download karo"),
            "virtual_audio": ("🟢 CABLE Input mila" if cable
                              else "🟡 nahi mila (cable route par zaroori nahi)"),
            "obs": ("🟢 mila hai" if obs else "🔴 download karo"),
            "clean": "🟡 OBS RNNoise guide card 8 me",
        }
        for key, text in status.items():
            lbl = self.module_labels.get(key)
            if lbl is not None:
                lbl.config(text=text)

    # ---------------- OBS websocket (v2.0.0) ----------------
    def _obs_port_value(self):
        try:
            return int(self.obs_port_var.get().strip())
        except Exception:
            return OBS_DEFAULT_PORT

    @staticmethod
    def obs_auth_string(password, salt, challenge):
        """obs-websocket v5 authentication string (protocol spec)."""
        secret = base64.b64encode(
            hashlib.sha256((password + salt).encode("utf-8")).digest()
        ).decode("ascii")
        return base64.b64encode(
            hashlib.sha256((secret + challenge).encode("utf-8")).digest()
        ).decode("ascii")

    @staticmethod
    def _ws_send_text(sock, text):
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        sock.sendall(bytes(header) + masked)

    @staticmethod
    def _ws_recv_exact(sock, n):
        data = b""
        while len(data) < n:
            chunk = sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError("OBS connection band ho gaya")
            data += chunk
        return data

    @classmethod
    def _ws_recv_text(cls, sock):
        while True:
            h = cls._ws_recv_exact(sock, 2)
            opcode = h[0] & 0x0F
            masked = h[1] & 0x80
            n = h[1] & 0x7F
            if n == 126:
                n = struct.unpack(">H", cls._ws_recv_exact(sock, 2))[0]
            elif n == 127:
                n = struct.unpack(">Q", cls._ws_recv_exact(sock, 8))[0]
            mask = cls._ws_recv_exact(sock, 4) if masked else None
            payload = cls._ws_recv_exact(sock, n) if n else b""
            if mask:
                payload = bytes(b ^ mask[i % 4]
                                for i, b in enumerate(payload))
            if opcode == 1:      # text frame
                return payload.decode("utf-8", "replace")
            if opcode == 8:      # close
                raise ConnectionError("OBS ne connection band kar diya")
            # ping/binary ignore karke agla frame padho

    @classmethod
    def obs_canvas_check(cls, host, port, password, timeout=6):
        """OBS se connect karke (ok, Hinglish message) do.
        Canvas 1080x1920 hai to ok True. Password galat/OBS band
        ho to saaf wajah ke saath ok False. Koi jhootha dawa nahi."""
        try:
            sock = socket.create_connection((host, port), timeout=timeout)
        except Exception:
            return False, ("OBS se connect nahi hua. OBS khula hai? "
                           "Tools → WebSocket Server Settings ON hai? "
                           f"Host/port sahi hai? ({host}:{port})")
        try:
            sock.settimeout(timeout)
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            req = (f"GET / HTTP/1.1\r\nHost: {host}:{port}\r\n"
                   "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                   f"Sec-WebSocket-Key: {key}\r\n"
                   "Sec-WebSocket-Version: 13\r\n"
                   "Sec-WebSocket-Protocol: obswebsocket.json\r\n\r\n")
            sock.sendall(req.encode("ascii"))
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                resp += chunk
            if b"101" not in resp.split(b"\r\n", 1)[0]:
                return False, ("OBS websocket ne jawab nahi diya. OBS "
                               "update karo (28+ me websocket andar hota "
                               "hai) aur server ON rakho.")
            hello = json.loads(cls._ws_recv_text(sock))
            data = hello.get("d", {})
            identify = {"op": 1, "d": {"rpcVersion": 1}}
            auth = data.get("authentication")
            if auth:
                if not password:
                    return False, ("OBS password mang raha hai — card 9 "
                                   "me wahi password dalo jo OBS "
                                   "WebSocket settings me set hai.")
                identify["d"]["authentication"] = cls.obs_auth_string(
                    password, auth.get("salt", ""), auth.get("challenge", ""))
            cls._ws_send_text(sock, json.dumps(identify))
            identified = json.loads(cls._ws_recv_text(sock))
            if identified.get("op") != 2:
                return False, ("OBS password galat lag raha hai. OBS "
                               "WebSocket settings wala password dobara "
                               "check karke dalo.")
            cls._ws_send_text(sock, json.dumps({
                "op": 6,
                "d": {"requestType": "GetVideoSettings",
                      "requestId": "4le-canvas"}}))
            for _ in range(10):
                msg = json.loads(cls._ws_recv_text(sock))
                if msg.get("op") != 7:
                    continue
                d = msg.get("d", {})
                if d.get("requestId") != "4le-canvas":
                    continue
                vd = d.get("responseData", {}) or {}
                bw, bh = vd.get("baseWidth"), vd.get("baseHeight")
                ow, oh = vd.get("outputWidth"), vd.get("outputHeight")
                if bw == 1080 and bh == 1920:
                    return True, (f"OBS connect ho gaya, canvas "
                                  f"{bw}x{bh} vertical sahi hai ✅ "
                                  f"(output {ow}x{oh})")
                return False, (f"OBS connect ho gaya lekin canvas "
                               f"{bw}x{bh} hai — vertical live ke liye "
                               "OBS Settings → Video me Base aur Output "
                               "dono 1080x1920 karo.")
            return False, "OBS se canvas jawab nahi aaya, dobara try karo."
        except Exception:
            log_line("OBS check fail:\n" + traceback.format_exc())
            return False, ("OBS check beech me ruk gaya. OBS khula aur "
                           "WebSocket server ON rakho, phir dobara dabao.")
        finally:
            try:
                sock.close()
            except Exception:
                pass

    def check_obs(self):
        self._save_settings()
        host = self.obs_host_var.get().strip() or OBS_DEFAULT_HOST
        port = self._obs_port_value()
        password = self.obs_password_var.get()
        self.obs_status_label.config(text="OBS connect ho raha hai...")

        def worker():
            ok, msg = self.obs_canvas_check(host, port, password)
            def apply():
                self.obs_ok = ok
                self.obs_status_text = msg
                self.obs_status_label.config(text=msg)
                self.refresh_dashboard()
            self._ui(apply)

        threading.Thread(target=worker, daemon=True).start()

    # ---------------- quality / delay ----------------
    @staticmethod
    def build_delay_report(hostapi, mic_name, out_name,
                           mic_rate, out_rate, preset_key):
        """Delay check ki Hinglish report lines. Asli delay measure
        nahi hota — sirf settings check hoti hain jo delay badhati
        ya ghatati hain. Stub test ke liye alag rakha hai."""
        lines = []
        hostapi = hostapi or ""
        if "WDM-KS" in hostapi:
            lines.append(
                "⚠ Device type WDM-KS hai — is par device naam aur "
                "sample rate ki dikkat aa sakti hai. Upar Device type "
                "me MME ya Windows WASAPI chuno.")
        elif hostapi in ("MME", "Windows WASAPI"):
            lines.append(f"✅ Device type {hostapi} sahi hai.")
        elif hostapi:
            lines.append(
                f"Device type {hostapi} hai — MME ya Windows WASAPI "
                "zyada safe rehta hai.")
        else:
            lines.append("⚠ Device type chuna hi nahi hai — pehle "
                         "upar Audio card me device chuno.")

        def _rate_text(name, rate):
            if rate:
                return f"{name or '(naam nahi)'} — {int(rate)} Hz"
            return f"{name or '(naam nahi)'} — sample rate pata nahi chala"

        lines.append("Mic: " + _rate_text(mic_name, mic_rate))
        lines.append("Output: " + _rate_text(out_name, out_rate))
        if mic_rate and out_rate:
            if int(mic_rate) == int(out_rate) == 48000:
                lines.append(
                    "✅ Dono ka sample rate 48000 Hz match hai — "
                    "resampling delay nahi aayega.")
            elif int(mic_rate) == int(out_rate):
                lines.append(
                    f"Sample rate dono ka {int(mic_rate)} Hz match hai. "
                    "48000 Hz kar sako to aur best rahega (Windows "
                    "Sound → device → Properties → Advanced).")
            else:
                lines.append(
                    "⚠ Mic aur output ka sample rate alag hai — isse "
                    "resampling delay aur awaaz cut ho sakti hai. Dono "
                    "ko 48000 Hz karo (Windows Sound → device → "
                    "Properties → Advanced, 'Exclusive mode' tick hatao).")

        out_low = (out_name or "").lower()
        if "speaker" in out_low:
            lines.append(
                "⚠ Output speaker par hai — changed voice speaker se "
                "sunegi, game me nahi jayegi. Game ke liye USB sound "
                "card, Discord/OBS ke liye CABLE Input chuno.")
        elif "cable input" in out_low:
            lines.append(
                "✅ Output CABLE Input hai — Discord/OBS route sahi hai.")
        elif out_name:
            lines.append(
                "✅ Output speaker nahi hai — cable route ke liye "
                "theek hai (USB sound card ho to best).")

        if preset_key == "fast":
            lines.append(
                "✅ Fast preset laga hai — game callout ke liye sabse "
                "kam delay (~550-750ms estimate).")
        elif preset_key == "balanced":
            lines.append(
                "✅ Natural preset hai (~750-950ms estimate) — voice "
                "insaan jaisi, delay balanced. Callout late lage to "
                "Fast preset kar lo, par AI wala ehsaas badhega.")
        else:
            lines.append(
                "Sabse Natural preset hai (~1000-1300ms estimate) — "
                "style sabse zyada, AI wala ehsaas sabse kam, par "
                "callout late jayega.")
        lines.append(
            "Yaad rakho: ye settings check hai, asli delay measure "
            "nahi hua. Zero delay possible nahi — USB mirroring + "
            "wired game sound sabse kam delay wala "
            "setup hai.")
        return lines

    def _device_sample_rate(self, kind, name):
        idx = self._device_index(kind, name)
        if idx is None or self.sd is None:
            return None
        try:
            info = self.sd.query_devices(idx)
            rate = info.get("default_samplerate")
            return float(rate) if rate else None
        except Exception:
            log_line("sample rate check fail:\n" + traceback.format_exc())
            return None

    def check_delay(self):
        mic_name = self.input_var.get()
        out_name = self.output_var.get()
        lines = self.build_delay_report(
            self.hostapi_var.get(), mic_name, out_name,
            self._device_sample_rate("input", mic_name),
            self._device_sample_rate("output", out_name),
            self.preset_key)
        self.quality_status_label.config(text="\n".join(lines))

    def apply_best_settings(self):
        """Natural preset + MME/WASAPI prefer karo. Jo badla, status me
        saaf batao — user ki manual choice chupke se nahi badlegi."""
        changes = []
        if self.preset_key != "balanced":
            old = PRESETS[self.preset_key]["label"]
            self.set_preset("balanced")
            changes.append(
                f"Preset {old} → Natural kar diya (voice insaan "
                "jaisi, AI wala ehsaas kam, delay balanced). Delay "
                "aur kam chahiye to card 3 se Fast chun sakte ho, "
                "par AI wala ehsaas badhega.")
        current = self.hostapi_var.get()
        if current not in ("MME", "Windows WASAPI"):
            names = list(self.devices_by_hostapi.keys())
            target = None
            for pref in ("MME", "Windows WASAPI"):
                if pref in names:
                    target = pref
                    break
            if target:
                # Mic/output ke naam yaad rakho taaki naye device
                # type me wahi device wapas mil jaye.
                self.saved_input = self.input_var.get()
                self.saved_output = self.output_var.get()
                self.hostapi_var.set(target)
                self._fill_devices()
                changes.append(
                    f"Device type {current or '(koi nahi)'} → {target} "
                    "kar diya. Mic/output dobara check kar lo, naam "
                    "thoda alag dikh sakta hai.")
            elif current:
                changes.append(
                    f"Device type {current} hi rakha hai — is PC par "
                    "MME/WASAPI mila nahi.")
        if not changes:
            self.quality_status_label.config(
                text="✅ Best settings pehle se lagi hain — Natural preset "
                     f"aur device type {current} sahi hai. Ab Delay "
                     "Check dabakar sample rate bhi confirm kar lo.")
        else:
            self.quality_status_label.config(
                text="Best settings laga di hain:\n• " +
                     "\n• ".join(changes) +
                     "\nAb Delay Check dabakar sample rate confirm kar lo.")
        self._save_settings()

    # ---------------- devices ----------------
    def refresh_devices(self):
        self.devices_by_hostapi = {}
        try:
            import sounddevice as sd
            self.sd = sd
            devices = sd.query_devices()
            hostapis = sd.query_hostapis()
            for h in hostapis:
                ins, outs = [], []
                for idx in h["devices"]:
                    d = devices[idx]
                    if d["max_input_channels"] > 0:
                        ins.append((d["name"], idx))
                    if d["max_output_channels"] > 0:
                        outs.append((d["name"], idx))
                if ins or outs:
                    self.devices_by_hostapi[h["name"]] = {"input": ins, "output": outs}
        except Exception:
            self.sd = None
            log_line("device list fail:\n" + traceback.format_exc())

        names = list(self.devices_by_hostapi.keys())
        self.hostapi_combo["values"] = names
        if not names:
            self.hostapi_var.set("")
            self.input_combo["values"] = []
            self.output_combo["values"] = []
            self.device_hint.config(
                text="Audio devices nahi mile. Neeche 'Setup / Install chalao' "
                     "dabao, setup ke baad app dobara kholo.")
            return
        # Auto-default me WDM-KS kabhi mat chuno: us par device naam /
        # sample-rate ki dikkat aa sakti hai. Saved settings me WDM-KS
        # ho tab bhi MME/WASAPI/DirectSound ko prefer karo.
        # Haan, user khud dropdown se WDM-KS chune to uski marzi
        # chalegi — refresh par uski manual choice nahi badlegi.
        current = self.hostapi_var.get()
        if self._devices_loaded_once and current in names:
            chosen = current
        else:
            chosen = None
            if self.saved_hostapi in names and \
                    "WDM-KS" not in self.saved_hostapi:
                chosen = self.saved_hostapi
            if not chosen:
                for pref in ("MME", "Windows WASAPI", "Windows DirectSound"):
                    if pref in names:
                        chosen = pref
                        break
            if not chosen:
                non_wdm = [n for n in names if "WDM-KS" not in n]
                chosen = non_wdm[0] if non_wdm else names[0]
        self.hostapi_var.set(chosen)
        self._devices_loaded_once = True
        self.device_hint.config(
            text="Tip: iPhone route ke liye output me USB sound card chuno. "
                 "Discord/OBS route ke liye output me 'CABLE Input' chuno.")
        self._fill_devices()

    @staticmethod
    def _match_device(saved, names):
        """Saved device naam dusre hostapi me thoda alag/truncated ho
        sakta hai (MME 31-char limit) — kareebi match dhundho."""
        if not saved:
            return None
        if saved in names:
            return saved
        for n in names:
            if saved.startswith(n) or n.startswith(saved):
                return n
        return None

    def _fill_devices(self):
        info = self.devices_by_hostapi.get(self.hostapi_var.get(),
                                           {"input": [], "output": []})
        ins = [n for n, _ in info["input"]]
        outs = [n for n, _ in info["output"]]
        self.input_combo["values"] = ins
        self.output_combo["values"] = outs
        matched_in = self._match_device(self.saved_input, ins)
        if matched_in:
            self.input_var.set(matched_in)
        elif ins and self.input_var.get() not in ins:
            self.input_var.set(ins[0])
        matched_out = self._match_device(self.saved_output, outs)
        if matched_out:
            self.output_var.set(matched_out)
        elif outs and self.output_var.get() not in outs:
            # VB-Cable mile to use pehle suggest karo, warna pehla output.
            cable = [o for o in outs if "CABLE Input" in o]
            self.output_var.set(cable[0] if cable else outs[0])
        self._update_output_warning()

    def _update_output_warning(self):
        ok, text = self.classify_output_route(self.output_var.get())
        if ok is True:
            self.output_warning.config(text="")
        else:
            self.output_warning.config(
                text=text + " (Sirf Test sunne ke liye speaker theek hai.)")
        if hasattr(self, "dash_labels"):
            self.refresh_dashboard()

    def _device_index(self, kind, name):
        info = self.devices_by_hostapi.get(self.hostapi_var.get(), {})
        for n, idx in info.get(kind, []):
            if n == name:
                return idx
        return None

    # ---------------- state ----------------
    def set_preset(self, key):
        self.preset_key = key
        self._refresh_state()

    def _refresh_state(self):
        self.voice_label.config(
            text=f"Voice loaded: {Path(self.reference_path).name}")
        for key, btn in self.preset_buttons.items():
            if key == self.preset_key:
                btn.config(bg=ACCENT, fg=ACCENT_TEXT)
            else:
                btn.config(bg=BTN, fg=TEXT)
        self.delay_label.config(text=PRESETS[self.preset_key]["delay_text"])
        running = self.engine_proc is not None and self.engine_proc.poll() is None
        can_start = self.consent_var.get() and not running and not self.busy
        self.start_btn.config(state="normal" if can_start else "disabled")
        self.stop_btn.config(state="normal" if running else "disabled")
        self.test_btn.config(
            state="normal" if (self.consent_var.get() and not running
                               and not self.busy) else "disabled")
        # Recorded clone: consent + file chuni ho, live/test/clone
        # me se kuch aur na chal raha ho.
        can_clone = (self.consent_var.get() and bool(self.recorded_path)
                     and not running and not self.busy)
        self.clone_btn.config(state="normal" if can_clone else "disabled")
        self.choose_recorded_btn.config(
            state="disabled" if self.busy else "normal")
        has_clone = bool(self.clone_output_path) and \
            Path(self.clone_output_path).exists()
        self.play_clone_btn.config(
            state="normal" if (has_clone and not self.busy) else "disabled")
        if not self.consent_var.get() and not running:
            self.set_status("Pehle upar consent wala tick karo, phir Start Live dabao.")
        elif not running and not self.busy:
            self.set_status("Ready hai. Mic aur output check karke Start Live dabao.")
        self._refresh_kind_buttons()
        if hasattr(self, "dash_labels"):
            self.refresh_dashboard()

    def set_status(self, text):
        self.status_label.config(text=text)

    # ---------------- voice ----------------
    def change_voice(self):
        path = filedialog.askopenfilename(
            title="Apni voice ki audio chuno (15-30 second, saaf awaaz)",
            filetypes=[("Audio files", "*.wav *.mp3 *.flac *.m4a *.ogg *.opus"),
                       ("All files", "*.*")])
        if not path:
            return
        self.reference_path = path
        # Nayi voice = consent dobara confirm karna padega.
        self.consent_var.set(False)
        self._save_settings()
        self._refresh_state()
        self.set_status(f"Nayi voice set ho gayi: {Path(path).name}. "
                        "Upar consent tick karo — clone ready ho jayega, "
                        "phir mic se bolo, samne wala wahi voice sunega.")

    # ---------------- engine ----------------
    def _validate(self):
        if not Path(self.reference_path).exists():
            return "Reference voice file nahi mili. Voice badlo se dobara chuno."
        try:
            str(Path(self.reference_path).resolve()).encode("ascii")
        except UnicodeEncodeError:
            return ("Voice file ke path me Hindi/special characters hain, "
                    "engine use nahi utha payega. File ko C:\\4LE-Voice jaisi "
                    "simple jagah par rakho.")
        if not (SEEDVC_DIR / "real-time-gui.py").exists():
            return ("Engine install nahi hai. Neeche 'Setup / Install "
                    "chalao' button dabao (ya 1-INSTALL.bat chalao), "
                    "setup ke baad app dobara kholo.")
        if not VENV_PYTHON.exists():
            return ("Python environment nahi mila. Neeche 'Setup / Install "
                    "chalao' button dabao, setup ke baad app dobara kholo.")
        if not self.input_var.get() or not self.output_var.get():
            return "Mic aur output dono chuno. Devices refresh karke dekho."
        if self.input_var.get() == self.output_var.get():
            return ("Mic aur output ek hi device hai — echo aayega. "
                    "Output me USB sound card ya CABLE Input chuno.")
        return None

    def _write_engine_config(self):
        p = PRESETS[self.preset_key]
        config = {
            "reference_audio_path": str(Path(self.reference_path).resolve()),
            "sg_hostapi": self.hostapi_var.get(),
            "sg_wasapi_exclusive": False,
            "sg_input_device": self.input_var.get(),
            "sg_output_device": self.output_var.get(),
            "sr_type": "sr_model",
            "diffusion_steps": float(p["diffusion_steps"]),
            "inference_cfg_rate": float(p["inference_cfg_rate"]),
            "max_prompt_length": float(p["max_prompt_length"]),
            "block_time": float(p["block_time"]),
            "crossfade_length": float(p["crossfade_length"]),
            "extra_time_ce": float(p["extra_time_ce"]),
            "extra_time": float(p["extra_time"]),
            "extra_time_right": float(p["extra_time_right"]),
        }
        cfg_dir = SEEDVC_DIR / "configs" / "inuse"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        (cfg_dir / "config.json").write_text(
            json.dumps(config, ensure_ascii=False), encoding="utf-8")
        return config

    def start_live(self):
        err = self._validate()
        if err:
            messagebox.showwarning("4LE Voice Clone Live", err)
            self.set_status(err)
            return
        self._save_settings()
        try:
            self._write_engine_config()
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            self.engine_log_fh = open(ENGINE_LOG, "w", encoding="utf-8",
                                      errors="replace")
            env = dict(os.environ)
            env["FOURLE_AUTOSTART"] = "1"
            env["PYTHONUNBUFFERED"] = "1"
            kwargs = {}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self.engine_proc = subprocess.Popen(
                [str(VENV_PYTHON), "real-time-gui.py", "--fp16", "True"],
                cwd=str(SEEDVC_DIR), env=env,
                stdout=self.engine_log_fh, stderr=subprocess.STDOUT,
                **kwargs)
            log_line(f"engine start pid={self.engine_proc.pid} "
                     f"preset={self.preset_key}")
        except Exception:
            log_line("engine start fail:\n" + traceback.format_exc())
            messagebox.showerror(
                "Engine start nahi hua",
                "Engine start nahi ho paya. logs\\engine.log aur "
                "logs\\launcher.log dekho, ya check.bat chalao.")
            self.engine_proc = None
            self._refresh_state()
            return
        self.set_status("Model load ho raha hai... pehli baar 1-2 minute lag sakta hai. "
                        "Engine ki window khulegi, wahi live conversion chalega.")
        self._refresh_state()
        threading.Thread(target=self._watch_engine, daemon=True).start()

    def _watch_engine(self):
        proc = self.engine_proc
        announced = False
        while proc is not None and proc.poll() is None:
            if not announced:
                try:
                    text = ENGINE_LOG.read_text(encoding="utf-8",
                                                errors="replace")
                except Exception:
                    text = ""
                if "4LE_AUTOSTART_OK" in text:
                    announced = True
                    self.after(0, lambda: self.set_status(
                        "LIVE hai ✅  Ab bolo — changed voice output par ja rahi hai. "
                        "Band karne ke liye STOP dabao."))
                elif "4LE_AUTOSTART_FAIL" in text:
                    announced = True
                    self.after(0, lambda: self.set_status(
                        "Engine window khul gaya hai, lekin auto-start nahi hua. "
                        "Engine window me 'Start Voice Conversion' button dabao."))
            time.sleep(1.0)
        if proc is not None:
            code = proc.poll()
            log_line(f"engine band, exit code={code}")
            self.engine_proc = None
            try:
                if self.engine_log_fh:
                    self.engine_log_fh.close()
            except Exception:
                pass
            self.engine_log_fh = None
            self.after(0, lambda: (
                self.set_status("Live band ho gaya. Dobara Start Live dabao. "
                                "Agar error aaya ho to logs\\engine.log dekho."),
                self._refresh_state()))

    def stop_live(self):
        proc = self.engine_proc
        if proc is not None and proc.poll() is None:
            self.set_status("Live band ho raha hai...")
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            except Exception:
                log_line("engine stop fail:\n" + traceback.format_exc())
        self.engine_proc = None
        self._refresh_state()

    # ---------------- test record ----------------
    def run_test(self):
        err = self._validate()
        if err:
            messagebox.showwarning("4LE Voice Clone Live", err)
            self.set_status(err)
            return
        if self.sd is None:
            messagebox.showwarning(
                "Test nahi ho paya",
                "Audio library nahi mili. Neeche 'Setup / Install "
                "chalao' dabao, setup ke baad app dobara kholo.")
            return
        self._save_settings()
        self.busy = True
        self._refresh_state()
        threading.Thread(target=self._test_worker, daemon=True).start()

    def _ui(self, fn):
        self.after(0, fn)

    def _test_worker(self):
        try:
            import soundfile as sf
            TEST_DIR.mkdir(parents=True, exist_ok=True)
            mic_idx = self._device_index("input", self.input_var.get())
            sr = 48000
            try:
                info = self.sd.query_devices(mic_idx)
                sr = int(info["default_samplerate"]) or 48000
            except Exception:
                pass
            for n in (3, 2, 1):
                self._ui(lambda n=n: self.set_status(
                    f"Test recording {n} second me shuru hogi... ready raho"))
                time.sleep(1)
            self._ui(lambda: self.set_status(
                "🔴 Bolo! 5 second record ho raha hai — kuch bhi bolo, "
                "jaise: 'Bhai enemy aaya, push karo!'"))
            rec = self.sd.rec(int(5 * sr), samplerate=sr, channels=1,
                              dtype="float32", device=mic_idx)
            self.sd.wait()
            src = TEST_DIR / "test_input.wav"
            sf.write(str(src), rec, sr)
            self._ui(lambda: self.set_status(
                "Record ho gaya. Ab tumhari voice me badal raha hai... "
                "pehli baar model download hoga, time lagega."))
            out_dir = TEST_DIR / "converted"
            out_dir.mkdir(parents=True, exist_ok=True)
            for old in out_dir.glob("vc_*.wav"):
                try:
                    old.unlink()
                except Exception:
                    pass
            cmd = [str(VENV_PYTHON), "inference.py",
                   "--source", str(src.resolve()),
                   "--target", str(Path(self.reference_path).resolve()),
                   "--output", str(out_dir.resolve()),
                   "--diffusion-steps", str(RECORDED_STEPS),
                   "--inference-cfg-rate", str(RECORDED_CFG),
                   "--fp16", "True"]
            log_path = LOG_DIR / "test.log"
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            with open(log_path, "w", encoding="utf-8", errors="replace") as lf:
                result = subprocess.run(cmd, cwd=str(SEEDVC_DIR),
                                        stdout=lf, stderr=subprocess.STDOUT,
                                        timeout=1800)
            outputs = sorted(out_dir.glob("vc_*.wav"),
                             key=lambda p: p.stat().st_mtime, reverse=True)
            if result.returncode != 0 or not outputs:
                raise RuntimeError(
                    f"conversion fail (code {result.returncode}), "
                    "logs\\test.log dekho")
            final = TEST_DIR / "test_changed_voice.wav"
            data, file_sr = sf.read(str(outputs[0]), dtype="float32")
            sf.write(str(final), data, file_sr)
            self._ui(lambda: self.set_status(
                f"Test ready hai ✅  Suno — file save hai: {final}"))
            try:
                self.sd.play(data, file_sr)
                self.sd.wait()
            except Exception:
                if sys.platform.startswith("win"):
                    os.startfile(str(final))  # noqa: S606 - user ki apni file
        except Exception as exc:
            log_line("test fail:\n" + traceback.format_exc())
            self._ui(lambda: self.set_status(
                f"Test fail ho gaya: {exc}. logs\\test.log dekho, "
                "ya check.bat chalao."))
        finally:
            self.busy = False
            self._ui(self._refresh_state)

    # ---------------- recorded audio clone ----------------
    def set_clone_status(self, text):
        self.clone_status_label.config(text=text)

    @staticmethod
    def _audio_duration(path):
        """Duration second me, agar mil jaye. Na mile to None —
        is par kabhi crash nahi hona chahiye."""
        try:
            import soundfile as sf
            info = sf.info(str(path))
            if info.samplerate:
                return info.frames / float(info.samplerate)
        except Exception:
            pass
        try:
            from mutagen import File as MutagenFile
            audio = MutagenFile(str(path))
            if audio is not None and getattr(audio, "info", None) is not None:
                return float(audio.info.length)
        except Exception:
            pass
        return None

    def choose_recorded_audio(self):
        path = filedialog.askopenfilename(
            title="Pehle se recorded audio chuno (bolna nahi padega)",
            filetypes=[("Audio files", "*.mp3 *.wav *.m4a *.ogg *.flac *.opus"),
                       ("All files", "*.*")])
        if not path:
            return
        self.recorded_path = path
        self.recorded_duration = self._audio_duration(path)
        self.clone_output_path = None
        name = Path(path).name
        if self.recorded_duration:
            mins, secs = divmod(int(round(self.recorded_duration)), 60)
            self.recorded_label.config(
                text=f"Chuni hui audio: {name}  ({mins}:{secs:02d})")
        else:
            self.recorded_label.config(text=f"Chuni hui audio: {name}")
        if self.recorded_duration and self.recorded_duration > 60:
            self.set_clone_status(
                "⚠ Ye audio 60 second se lambi hai, clone me time zyada "
                "lagega. 1 minute tak ki audio sabse best rehti hai. "
                "Consent tick karke CLONE KARO dabao.")
        elif not self.consent_var.get():
            self.set_clone_status(
                "Audio mil gayi ✅  Upar consent wala tick karo, "
                "phir CLONE KARO dabao.")
        else:
            self.set_clone_status(
                "Audio mil gayi ✅  Ab CLONE KARO dabao — ye tumhari "
                "reference voice me badal jayegi.")
        self._refresh_state()

    @staticmethod
    def _find_tiny_model():
        """Install ke time download hua tiny checkpoint/config dhundho.
        Mile to (checkpoint, config), warna (None, None)."""
        cache = SEEDVC_DIR / "checkpoints"
        checkpoint = None
        config = None
        try:
            hits = sorted(cache.rglob(TINY_CHECKPOINT_NAME),
                          key=lambda p: p.stat().st_mtime, reverse=True)
            if hits:
                checkpoint = hits[0]
            hits = sorted(cache.rglob(TINY_CONFIG_NAME),
                          key=lambda p: p.stat().st_mtime, reverse=True)
            if hits:
                config = hits[0]
        except Exception:
            log_line("tiny model dhundhne me dikkat:\n" + traceback.format_exc())
        if config is None:
            repo_cfg = (SEEDVC_DIR / "configs" / "presets" / TINY_CONFIG_NAME)
            if repo_cfg.exists():
                config = repo_cfg
        if checkpoint is not None and config is not None:
            return checkpoint, config
        return None, None

    @staticmethod
    def build_clone_command(source, reference, output_dir):
        """Offline conversion ki command. Test me bhi yahi use hoti hai."""
        cmd = [str(VENV_PYTHON), "inference.py",
               "--source", str(Path(source).resolve()),
               "--target", str(Path(reference).resolve()),
               "--output", str(Path(output_dir).resolve()),
               "--diffusion-steps", str(RECORDED_STEPS),
               "--inference-cfg-rate", str(RECORDED_CFG),
               "--fp16", "True"]
        checkpoint, config = Launcher._find_tiny_model()
        if checkpoint is not None:
            # Wahi tiny model jo live me chalta hai — dobara download nahi.
            cmd += ["--checkpoint", str(checkpoint.resolve()),
                    "--config", str(config.resolve())]
        return cmd

    @staticmethod
    def clone_output_name(source):
        stem = Path(source).stem
        stem = re.sub(r'[\\/:*?"<>|]+', "_", stem).strip() or "audio"
        return f"clone_{stem}.wav"

    def _validate_clone(self):
        if not self.recorded_path:
            return ("Pehle 'Recorded audio chuno' se apni recorded "
                    "audio file chuno.")
        if not Path(self.recorded_path).exists():
            return "Chuni hui audio file nahi mili. Dobara chuno."
        if not Path(self.reference_path).exists():
            return ("Reference voice file nahi mili. Upar 'Voice badlo' "
                    "se apni voice dobara chuno.")
        if not (SEEDVC_DIR / "inference.py").exists():
            return ("Engine install nahi hai. Neeche 'Setup / Install "
                    "chalao' button dabao (ya 1-INSTALL.bat chalao), "
                    "setup ke baad app dobara kholo.")
        if not VENV_PYTHON.exists():
            return ("Python environment nahi mila. Neeche 'Setup / Install "
                    "chalao' button dabao, setup ke baad app dobara kholo.")
        return None

    def clone_recorded_audio(self):
        if not self.consent_var.get():
            self.set_clone_status(
                "Pehle upar consent wala tick karo: 'Ye meri apni voice "
                "hai ya jiski hai uski permission hai'.")
            return
        err = self._validate_clone()
        if err:
            self.set_clone_status(err)
            return
        self._save_settings()
        self.busy = True
        self.clone_output_path = None
        self._refresh_state()
        long_note = ""
        if self.recorded_duration and self.recorded_duration > 60:
            long_note = " Audio lambi hai, time zyada lagega."
        self.set_clone_status(
            "Clone ho raha hai... GPU par kuch second lagega, pehli baar "
            "model load me time lagega. Window band mat karo." + long_note)
        threading.Thread(target=self._clone_worker, daemon=True).start()

    def _clone_worker(self):
        try:
            CONVERTED_DIR.mkdir(parents=True, exist_ok=True)
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            before = {p.name for p in CONVERTED_DIR.glob("vc_*.wav")}
            started = time.time()
            cmd = self.build_clone_command(
                self.recorded_path, self.reference_path, CONVERTED_DIR)
            log_line("recorded clone start: " + " ".join(cmd))
            kwargs = {}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            with open(CONVERTED_LOG, "w", encoding="utf-8",
                      errors="replace") as lf:
                result = subprocess.run(
                    cmd, cwd=str(SEEDVC_DIR), stdout=lf,
                    stderr=subprocess.STDOUT, timeout=3600, **kwargs)
            outputs = [p for p in CONVERTED_DIR.glob("vc_*.wav")
                       if p.name not in before
                       or p.stat().st_mtime >= started - 2]
            outputs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            if result.returncode != 0 or not outputs:
                raise RuntimeError(
                    f"conversion fail (code {result.returncode})")
            final = CONVERTED_DIR / self.clone_output_name(self.recorded_path)
            if outputs[0].resolve() != final.resolve():
                shutil.move(str(outputs[0]), str(final))
            self.clone_output_path = str(final)
            log_line(f"recorded clone ready: {final}")
            self._ui(lambda: self.set_clone_status(
                f"Clone ready hai ✅  File save hai: {final}\n"
                "'Clone suno (Play)' dabakar sun lo."))
        except Exception as exc:
            log_line("recorded clone fail:\n" + traceback.format_exc())
            self._ui(lambda: self.set_clone_status(
                f"Clone fail ho gaya: {exc}. Log dekho: {CONVERTED_LOG} "
                "— ya check.bat chalao."))
        finally:
            self.busy = False
            self._ui(self._refresh_state)

    def play_clone(self):
        if not self.clone_output_path or \
                not Path(self.clone_output_path).exists():
            self.set_clone_status(
                "Abhi koi clone file nahi hai. Pehle CLONE KARO dabao.")
            return
        path = self.clone_output_path
        self.set_clone_status(f"Clone baj raha hai: {Path(path).name}")
        threading.Thread(target=self._play_worker, args=(path,),
                         daemon=True).start()

    def _play_worker(self, path):
        try:
            if self.sd is None:
                raise RuntimeError("audio library nahi mili")
            import soundfile as sf
            data, file_sr = sf.read(path, dtype="float32")
            # Jo output chuna hai wahi par bajao (speaker ho ya headphone).
            out_idx = self._device_index("output", self.output_var.get())
            self.sd.play(data, file_sr, device=out_idx)
            self.sd.wait()
            self._ui(lambda: self.set_clone_status(
                f"Clone sun liya ✅  File yahan hai: {path}"))
        except Exception:
            log_line("clone play fail:\n" + traceback.format_exc())
            # Fallback: Windows ke default player se kholo.
            try:
                if sys.platform.startswith("win"):
                    os.startfile(path)  # noqa: S606 - user ki apni file
                else:
                    subprocess.Popen(["xdg-open", path])
                self._ui(lambda: self.set_clone_status(
                    "Clone file default player me khol di hai."))
            except Exception:
                self._ui(lambda: self.set_clone_status(
                    f"Play nahi ho paya. 'Folder kholo' dabakar file "
                    f"khud chala lo: {path}"))

    def open_converted_folder(self):
        try:
            CONVERTED_DIR.mkdir(parents=True, exist_ok=True)
            if sys.platform.startswith("win"):
                os.startfile(str(CONVERTED_DIR))  # noqa: S606
            else:
                subprocess.Popen(["xdg-open", str(CONVERTED_DIR)])
        except Exception:
            log_line("folder kholna fail:\n" + traceback.format_exc())
            self.set_clone_status(
                f"Folder nahi khula. Khud kholo: {CONVERTED_DIR}")

    # ---------------- iPhone mirroring (USB / WiFi) ----------------
    @staticmethod
    def _mirror_search_dirs():
        dirs = [MODULE_DIRS["mirroring"], MIRROR_DIR, ROOT_DIR]
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA",
                    "APPDATA"):
            base = os.environ.get(env)
            if base:
                dirs.append(Path(base))
                dirs.append(Path(base) / "Programs")
        home = Path.home()
        dirs += [home / "Desktop", home / "Downloads", Path("C:/")]
        return dirs

    @classmethod
    def find_mirror_app(cls, kind, search_dirs=None, which=None):
        """Installed mirroring app dhundho. (naam, path) ya None.
        Pehle mirroring/ folder (user khud exe rakh sakta hai), phir
        PATH, phir Program Files / LocalAppData ke andar ek level."""
        which = which or shutil.which
        dirs = search_dirs if search_dirs is not None \
            else cls._mirror_search_dirs()
        for name, exes in MIRROR_APPS.get(kind, []):
            for exe in exes:
                for d in dirs:
                    try:
                        cand = Path(d) / exe
                        if cand.is_file():
                            return name, str(cand)
                        # Ek level andar: Program Files\<App>\<exe>
                        if Path(d).is_dir():
                            for sub in Path(d).glob(f"*/{exe}"):
                                if sub.is_file():
                                    return name, str(sub)
                    except Exception:
                        continue
                found = which(exe)
                if found:
                    return name, found
        return None

    def set_mirror_status(self, text):
        try:
            self.mirror_status_label.config(text=text)
        except Exception:
            pass

    def start_mirroring(self, kind):
        found = self.find_mirror_app(kind)
        if not found:
            if kind == "wifi":
                self.set_mirror_status(
                    "PC par koi WiFi mirroring app nahi mila.\n"
                    "Free open-source option: uxplay-windows install karo "
                    "('Download / Guide kholo' button se official page "
                    "khulega), ya ZenLink/AirServer jo pehle se ho wo "
                    "chalao. Install ke baad yahi button dabao.\n"
                    "Phir iPhone: same WiFi → Control Center → Screen "
                    "Mirroring → PC ka naam (uxplay-windows) chuno. "
                    "Firewall puche to Allow karo.")
            else:
                self.set_mirror_status(
                    "PC par koi USB mirroring app nahi mila.\n"
                    "Free open-source best option: iPhoneMirror "
                    "(RayrenSX) install karo — asli USB picture + sound, "
                    "OBS ke liye saaf window. 'Download / Guide kholo' "
                    "se official page khulega. Uska driver manager admin "
                    "se driver laga dega, SmartScreen aaye to More info "
                    "→ Run anyway.\n"
                    "Cable lagao, iPhone unlock karke Trust dabao, Apple "
                    "Devices/iTunes (USB driver ke liye) installed rakho. "
                    "Install ke baad yahi button dabao.")
            return
        name, path = found
        try:
            kwargs = {"cwd": str(Path(path).parent)}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self.mirror_proc = subprocess.Popen([path], **kwargs)
            log_line(f"mirroring start ({kind}): {name} -> {path}")
            if kind == "wifi":
                self.set_mirror_status(
                    f"{name} khul gaya ✅  Ab iPhone me: same WiFi rakho → "
                    "Control Center → Screen Mirroring → PC ka naam chuno. "
                    "Screen PC par aa jayegi.\n"
                    "Voice ke liye upar Output me USB sound card (cable "
                    "route) ya CABLE Input (Discord/OBS) chuna rakho.")
            else:
                self.set_mirror_status(
                    f"{name} khul gaya ✅  iPhone cable se lagao, unlock "
                    "karke Trust dabao. Screen usi app ki window me "
                    "aayegi.\n"
                    "Voice ke liye upar Output me USB sound card (cable "
                    "route) ya CABLE Input (Discord/OBS) chuna rakho.")
        except Exception:
            log_line("mirroring launch fail:\n" + traceback.format_exc())
            self.set_mirror_status(
                f"{name} khul nahi paya ({path}). Use khud double-click "
                "karke chalao, ya 'Download / Guide kholo' se dobara "
                "install karo.")

    def check_iphone_usb(self):
        self.set_mirror_status("iPhone USB check ho raha hai...")
        threading.Thread(target=self._check_iphone_usb_worker,
                         daemon=True).start()

    def _check_iphone_usb_worker(self):
        msg = self.detect_iphone_usb()
        self._ui(lambda: self.set_mirror_status(msg))

    @staticmethod
    def detect_iphone_usb(runner=None):
        """USB par iPhone dikh raha hai ya nahi — Hinglish jawab.
        pymobiledevice3 ho to usbmux list, warna Apple Mobile Device
        Service ki haalat. Kuch bhi pakka na mile to jhooth nahi."""
        runner = runner or subprocess.run
        if not sys.platform.startswith("win"):
            return ("USB check sirf Windows PC par hoga. Cable lagakar "
                    "wahan 'iPhone USB check karo' dabao.")
        # 1) pymobiledevice3 (venv me ho to sabse pakka jawab)
        for py in (str(VENV_PYTHON), sys.executable):
            try:
                r = runner([py, "-m", "pymobiledevice3", "usbmux", "list"],
                           capture_output=True, text=True, timeout=20)
                out = (r.stdout or "") + (r.stderr or "")
                if "Identifier" in out or "SerialNumber" in out:
                    return ("iPhone USB par mil gaya ✅  Ab 'USB Mirroring "
                            "Start' dabao. Trust/Developer Mode manga to "
                            "iPhone par allow kar dena.")
                if r.returncode == 0 and out.strip() in ("[]", ""):
                    return ("iPhone USB par nahi dikha. Cable badal kar "
                            "dekho (data cable ho), iPhone unlock rakho, "
                            "Trust dabao, aur Apple Devices/iTunes "
                            "installed rakho (USB driver usi se aata hai).")
            except Exception:
                continue
        # 2) Apple Mobile Device Service chal rahi hai ya nahi
        try:
            r = runner(["sc", "query", "Apple Mobile Device Service"],
                       capture_output=True, text=True, timeout=15)
            out = (r.stdout or "") + (r.stderr or "")
            if "RUNNING" in out:
                return ("Apple USB driver service chal rahi hai, lekin "
                        "iPhone pakka confirm nahi hua. Cable lagao, "
                        "iPhone unlock karke Trust dabao, phir 'USB "
                        "Mirroring Start' dabao.")
            return ("Apple Mobile Device Service nahi mili/chal nahi "
                    "rahi. Pehle Apple Devices ya iTunes official site "
                    "se install karo (USB driver usi se aata hai), phir "
                    "cable lagakar dobara check karo.")
        except Exception:
            return ("USB check nahi ho paya. Cable lagao, iPhone unlock "
                    "karke Trust dabao, phir 'USB Mirroring Start' dabao.")

    def open_mirror_guide(self):
        # Dono official download page kholo — WiFi aur USB.
        try:
            import webbrowser
            webbrowser.open(MIRROR_DOWNLOADS["wifi"])
            webbrowser.open(MIRROR_DOWNLOADS["usb"])
            self.set_mirror_status(
                "Browser me do official page khul gaye hain:\n"
                "• WiFi ke liye uxplay-windows (free, open-source) — "
                "latest release download karke install karo, Firewall "
                "puche to Allow karo.\n"
                "• USB ke liye iPhoneMirror (RayrenSX, free open-source) "
                "— Setup exe download karke install karo, driver manager "
                "se driver lagao. Ye WiFi AirPlay bhi karta hai, ek hi "
                "app dono kaam karega.\n"
                "Install ke baad wapas yahi aakar WiFi/USB button dabao. "
                "Ya mirror exe ko app ke 'modules\\mirroring' folder me "
                "rakh do, button khud dhundh lega.")
        except Exception:
            log_line("mirror guide fail:\n" + traceback.format_exc())
            self.set_mirror_status(
                "Guide page nahi khula. Browser me khud kholo:\n"
                + MIRROR_DOWNLOADS["wifi"] + "\n"
                + MIRROR_DOWNLOADS["usb"])

    # ---------------- about / close ----------------
    def show_about(self):
        messagebox.showinfo(
            "About / Credits",
            f"4LE Voice Clone Live {VERSION} Next Level\n\n"
            "v2.0.1: Windows exe build — double-click par app khulti "
            "hai, pehle run par setup khud puchega. Voice exe ke "
            "andar nahi hoti, apni voice app me upload karo.\n"
            "v2.0.0: Sabse upar AI VOICE CHANGE flow (audio do -> "
            "clone ready -> mic se bolo -> samne wala wahi voice sune), "
            "Natural Voice mode + reference quality check (AI jaisi "
            "voice na lage), Dashboard, ONE CLICK STREAM SETUP, "
            "Modules card, OBS Connect. Mirroring me real 8K possible "
            "nahi hai (AirPlay ~1080p) — best quality recipe card 7 me "
            "hai. Sab repo ek software me jode gaye hain — credit "
            "CREDITS.md me.\n"
            "v1.3.0: Quality + No Delay Setup card — mirroring "
            "quality clean, game sound wired loopback se bina delay, "
            "real time voice ke liye Fast preset salah, Delay Check "
            "aur Best Settings button.\n"
            "v1.2.0: iPhone Mirroring (USB + WiFi) card — installed "
            "mirroring app ek click me khulta hai, na mile to official "
            "download guide milti hai. Mirroring sirf screen laata hai; "
            "changed voice game me cable/virtual mic se hi jayegi.\n"
            "v1.1.0: Recorded Audio Clone — pehle se recorded audio "
            "upload karo, bina bole wo tumhari reference voice me badal "
            "jayegi (converted_audio folder me save hogi).\n\n"
            "Modules ke engine (alag se install hote hain, is app me "
            "embed nahi hain): iPhoneMirror RayrenSX (GPL-3.0), "
            "uxplay-windows / FDH2-UxPlay (GPL-3.0), Pane (GPL-3.0), "
            "OBS Studio + obs-websocket (GPL-2.0), VB-CABLE (VB-Audio, "
            "freeware), RNNoise (BSD), DeepFilterNet (MIT/Apache-2.0). "
            "Unka credit unhi ka hai, poori list CREDITS.md me hai.\n\n"
            "Launcher aur pack: 4LE (hamara apna code).\n\n"
            "Voice conversion engine: Seed-VC\n"
            "Repo: github.com/Plachtaa/seed-vc\n"
            "Licence: GPL-3.0 — engine ka credit aur licence yahi hai, "
            "chhupaya nahi gaya hai.\n\n"
            "Reference voice kabhi kisi external service par upload nahi hoti. "
            "Sab conversion tumhare PC par local hota hai.\n\n"
            "Sirf apni voice ya permission wali voice use karo. "
            "Kisi aur ki voice bina permission clone karna galat hai.")

    def _on_close(self):
        self._save_settings()
        if self.engine_proc is not None and self.engine_proc.poll() is None:
            if messagebox.askyesno(
                    "Live chal raha hai",
                    "Live voice abhi chal rahi hai. App band karne se live "
                    "bhi band ho jayegi. Band karu?"):
                self.stop_live()
            else:
                return
        self.destroy()


if __name__ == "__main__":
    try:
        app = Launcher()
        app.mainloop()
    except Exception:
        log_line("launcher crash:\n" + traceback.format_exc())
        raise
