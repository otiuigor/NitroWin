"""Backup automático seguro e reversão (sem copiar gigabytes de arquivos de jogos)."""

import json
import os
import subprocess
import time

LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
BACKUP_DIR = os.path.join(LOCAL_APP, "NitroWin", "backups")
STATE_FILE = os.path.join(BACKUP_DIR, "last_state.json")


def ensure_backup_dir():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    return BACKUP_DIR


def create_windows_backup():
    """Cria backup das chaves alteradas do usuário (HKCU) em arquivo .reg."""
    ensure_backup_dir()
    ts = time.strftime("%Y%m%d_%H%M%S")
    reg_path = os.path.join(BACKUP_DIR, f"windows_backup_{ts}.reg")
    try:
        subprocess.run(
            ["reg", "export", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", reg_path, "/y"],
            capture_output=True, timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        pass
    return reg_path


def save_state(state_dict):
    """Salva o estado anterior dos ajustes em JSON para reversão exata."""
    ensure_backup_dir()
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state_dict, f, indent=2, ensure_ascii=False)
        return STATE_FILE
    except Exception:
        return None


def load_state():
    """Carrega o estado salvo dos ajustes."""
    if not os.path.exists(STATE_FILE):
        return None
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def restore_windows(reg_path):
    if reg_path and os.path.exists(reg_path):
        try:
            subprocess.run(
                ["reg", "import", reg_path],
                capture_output=True, timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            pass


def ensure_game_backup(game):
    """Registra metadados do jogo no backup (não duplica a pasta do jogo)."""
    ensure_backup_dir()
    meta_path = os.path.join(BACKUP_DIR, "games_backup.json")
    data = {}
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    data[game["name"]] = {
        "install_dir": game.get("install_dir", ""),
        "exes": game.get("exes", []),
    }
    try:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return meta_path


def restore_game(game):
    """Remove otimizações de registro aplicadas ao jogo."""
    from . import registry_ops
    from .tweaks import KEY_APPTFLAGS_LAYERS
    game_dir = game["install_dir"]
    for exe in game.get("exes", []):
        full = os.path.abspath(os.path.join(game_dir, exe))
        registry_ops.delete_value(registry_ops.REG_HKCU, KEY_APPTFLAGS_LAYERS, full)
