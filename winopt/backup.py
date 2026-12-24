"""Backup automático e reversão."""

import os
import shutil
import subprocess

LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
BACKUP_DIR = os.path.join(LOCAL_APP, "NitroWin", "backups")
GAME_BACKUP_SUFFIX = "winopt-backup"


def ensure_backup_dir():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    return BACKUP_DIR


def create_windows_backup():
    ensure_backup_dir()
    reg_path = os.path.join(BACKUP_DIR, "windows_backup.reg")
    try:
        subprocess.run(
            ["reg", "export", "HKCU", reg_path],
            capture_output=True, timeout=60,
        )
    except Exception:
        pass
    return reg_path


def restore_windows(reg_path):
    if os.path.exists(reg_path):
        subprocess.run(["reg", "import", reg_path], capture_output=True, timeout=60)


def ensure_game_backup(game):
    game_dir = game["install_dir"]
    backup_dir = os.path.join(game_dir, GAME_BACKUP_SUFFIX)
    if not os.path.exists(backup_dir):
        def _ignore(src, names):
            return [GAME_BACKUP_SUFFIX] if GAME_BACKUP_SUFFIX in names else []
        shutil.copytree(game_dir, backup_dir, ignore=_ignore)
    return backup_dir


def restore_game(game):
    from . import registry_ops
    from .tweaks import KEY_APPTFLAGS
    game_dir = game["install_dir"]
    backup_dir = os.path.join(game_dir, GAME_BACKUP_SUFFIX)
    for exe in game["exes"]:
        full = os.path.abspath(os.path.join(game_dir, exe))
        registry_ops.delete_value(registry_ops.REG_HKCU, KEY_APPTFLAGS, full)
    if os.path.isdir(backup_dir):
        shutil.rmtree(backup_dir)
