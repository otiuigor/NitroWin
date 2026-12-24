"""Detecção de jogos instalados (Steam, Epic, EA, GOG, Battle.net e registro)."""

import os
import re
import winreg


def get_uninstall_list():
    """Lê HKLM/HKCU Uninstall. Retorna lista de (DisplayName, InstallLocation)."""
    results = []
    keys = [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]
    subkey = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for root in keys:
        try:
            k = winreg.OpenKey(root, subkey)
        except OSError:
            continue
        try:
            i = 0
            while True:
                try:
                    name = winreg.EnumKey(k, i)
                except OSError:
                    break
                try:
                    sub = winreg.OpenKey(root, subkey + "\\" + name)
                    try:
                        display = winreg.QueryValueEx(sub, "DisplayName")[0]
                        loc = winreg.QueryValueEx(sub, "InstallLocation")[0]
                    finally:
                        sub.Close()
                    if display and loc:
                        results.append((display, loc.rstrip("\\")))
                except OSError:
                    pass
                i += 1
        finally:
            try:
                k.Close()
            except Exception:
                pass
    return results


def get_steam_libraries():
    """Extrai paths de bibliotecas do Steam via libraryfolders.vdf."""
    candidates = [
        os.path.join("C:", os.sep, "Program Files (x86)", "Steam", "config", "libraryfolders.vdf"),
    ]
    paths = []
    for p in candidates:
        if not os.path.exists(p):
            continue
        try:
            with open(p, "r", encoding="utf-8") as f:
                content = f.read()
            for m in re.finditer(r'"path"\s+"([^"]+)"', content):
                paths.append(m.group(1))
        except OSError:
            pass
    return paths


def _exe_files(directory):
    """Retorna .exe no topo do diretório."""
    try:
        return [f for f in os.listdir(directory) if f.lower().endswith(".exe")]
    except OSError:
        return []


def detect_games():
    """Detecta jogos. Retorna lista de dicts {name, install_dir, exes}."""
    games = {}
    for name, loc in get_uninstall_list():
        if not loc or not os.path.isdir(loc):
            continue
        exes = _exe_files(loc)
        if exes:
            games[name] = {"name": name, "install_dir": loc, "exes": exes}
    for lib in get_steam_libraries():
        if not os.path.isdir(lib):
            continue
        try:
            entries = os.listdir(lib)
        except OSError:
            continue
        for entry in entries:
            p = os.path.join(lib, entry)
            if os.path.isdir(p) and _exe_files(p):
                if entry not in games:
                    games[entry] = {"name": entry, "install_dir": p, "exes": _exe_files(p)}
    return list(games.values())
