"""Detecção precisa de jogos reais (Steam via appmanifest, Epic, GOG, EA, Ubisoft)."""

import json
import os
import re
import winreg

IGNORE_EXES = {
    "unins000.exe", "uninstall.exe", "crashreportclient.exe", "ue4prereqsetup_x64.exe",
    "vc_redist.x64.exe", "vc_redist.x86.exe", "dxsetup.exe", "unitycrashhandler64.exe",
    "unitycrashhandler32.exe", "easyanticheat_setup.exe", "battleye.exe", "redist.exe",
    "epicgameslauncher.exe", "ubisoftconnect.exe", "upc.exe", "eadesktop.exe",
    "goggalaxy.exe", "steam.exe", "riotclientservices.exe", "battle.net.exe",
}

NON_GAME_KEYWORDS = (
    "launcher", "ubisoft connect", "ea app", "gog galaxy", "battle.net", "riot client",
    "steamworks", "proton", "redistributable", "runtime", "sdk", "dedicated server",
    "soundtrack", "artbook", "wallpaper", "benchmark", "overlay", "plugin", "mod ",
    "neck fx", "rachador", "anticheat", "easyanticheat", "battleye", "vanguard",
    "directx", "physx", "vulkan", "openal", "driver", "utility", "tool",
)


def _is_non_game_name(name):
    low = (name or "").strip().lower()
    if not low:
        return True
    return any(kw in low for kw in NON_GAME_KEYWORDS)


def get_uninstall_list():
    """Lê HKLM/HKCU Uninstall. Retorna lista de (DisplayName, InstallLocation)."""
    results = []
    keys = [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]
    subkeys = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    for root in keys:
        for subkey in subkeys:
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
    """Extrai paths de bibliotecas do Steam via registro e libraryfolders.vdf."""
    steam_dirs = [
        os.path.join("C:", os.sep, "Program Files (x86)", "Steam"),
        os.path.join("C:", os.sep, "Program Files", "Steam"),
    ]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            val, _ = winreg.QueryValueEx(k, "SteamPath")
            if val:
                steam_dirs.insert(0, os.path.normpath(val))
    except OSError:
        pass

    paths = []
    seen = set()
    for sdir in steam_dirs:
        vdf = os.path.join(sdir, "config", "libraryfolders.vdf")
        if not os.path.exists(vdf):
            continue
        try:
            with open(vdf, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            for m in re.finditer(r'"path"\s+"([^"]+)"', content):
                p = os.path.normpath(m.group(1).replace("\\\\", "\\"))
                if p.lower() not in seen:
                    seen.add(p.lower())
                    paths.append(p)
        except OSError:
            pass
    return paths


def _exe_files(directory):
    """Retorna executáveis relevantes do jogo (ignora instaladores, crash handlers e launchers)."""
    try:
        exes = [
            f for f in os.listdir(directory)
            if f.lower().endswith(".exe") and f.lower() not in IGNORE_EXES
        ]
        # Se não houver na raiz, procura 1 nível abaixo (ex: bin/x64)
        if not exes:
            for sub in ("bin", "Binaries", "Win64", "x64"):
                sp = os.path.join(directory, sub)
                if os.path.isdir(sp):
                    for root, _dirs, files in os.walk(sp):
                        for f in files:
                            if f.lower().endswith(".exe") and f.lower() not in IGNORE_EXES:
                                rel = os.path.relpath(os.path.join(root, f), directory)
                                exes.append(rel)
                        if len(exes) >= 3:
                            break
        return exes
    except OSError:
        return []


def _detect_steam_manifests():
    """Lê appmanifest_*.acf das bibliotecas Steam para nomes oficiais de jogos reais."""
    found = []
    for lib in get_steam_libraries():
        steamapps = os.path.join(lib, "steamapps")
        if not os.path.isdir(steamapps):
            continue
        try:
            for fname in os.listdir(steamapps):
                if not (fname.startswith("appmanifest_") and fname.endswith(".acf")):
                    continue
                fpath = os.path.join(steamapps, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        txt = f.read()
                    m_name = re.search(r'"name"\s+"([^"]+)"', txt)
                    m_dir = re.search(r'"installdir"\s+"([^"]+)"', txt)
                    if not m_name or not m_dir:
                        continue
                    name = m_name.group(1).strip()
                    if _is_non_game_name(name):
                        continue
                    install_dir = os.path.join(steamapps, "common", m_dir.group(1).strip())
                    if not os.path.isdir(install_dir):
                        continue
                    exes = _exe_files(install_dir)
                    if exes:
                        found.append({
                            "name": name,
                            "install_dir": install_dir,
                            "exes": exes,
                            "source": "Steam",
                        })
                except OSError:
                    pass
        except OSError:
            pass
    return found


def _detect_epic_games():
    """Detecta jogos reais instalados pela Epic Games Store via manifestos .item."""
    manifests_dir = os.path.join(
        os.environ.get("PROGRAMDATA", r"C:\ProgramData"),
        "Epic", "EpicGamesLauncher", "Data", "Manifests",
    )
    found = []
    if not os.path.isdir(manifests_dir):
        return found
    try:
        for fname in os.listdir(manifests_dir):
            if not fname.lower().endswith(".item"):
                continue
            fpath = os.path.join(manifests_dir, fname)
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                name = data.get("DisplayName", "").strip()
                loc = data.get("InstallLocation", "").strip()
                if not name or _is_non_game_name(name) or not loc or not os.path.isdir(loc):
                    continue
                exes = _exe_files(loc)
                launch_exe = data.get("LaunchExecutable")
                if launch_exe and os.path.exists(os.path.join(loc, launch_exe)):
                    if launch_exe not in exes:
                        exes.insert(0, launch_exe)
                if exes:
                    found.append({"name": name, "install_dir": loc, "exes": exes, "source": "Epic Games"})
            except Exception:
                pass
    except OSError:
        pass
    return found


def detect_games():
    """Detecta apenas jogos reais instalados. Retorna lista ordenada de dicts."""
    games = {}
    seen_dirs = set()

    def _dirkey(loc):
        try:
            return os.path.normpath(loc).lower()
        except Exception:
            return loc.lower()

    # 1) Steam via appmanifest_*.acf (fonte oficial e limpa)
    for g in _detect_steam_manifests():
        key = _dirkey(g["install_dir"])
        if key not in seen_dirs:
            seen_dirs.add(key)
            games[g["name"]] = g

    # 2) Epic Games via manifestos .item
    for g in _detect_epic_games():
        key = _dirkey(g["install_dir"])
        if key not in seen_dirs:
            seen_dirs.add(key)
            games[g["name"]] = g

    # 3) Outros launchers (GOG, EA, Ubisoft, Riot) filtrando rigorosamente programas/launchers
    game_hints = ("gog galaxy\\games", "ea games\\", "ubisoft\\ubisoft game launcher\\games", "riot games\\")
    for name, loc in get_uninstall_list():
        if not loc or not os.path.isdir(loc) or _is_non_game_name(name):
            continue
        low = loc.lower()
        if not any(h in low for h in game_hints):
            continue
        exes = _exe_files(loc)
        key = _dirkey(loc)
        if exes and key not in seen_dirs:
            seen_dirs.add(key)
            games[name] = {"name": name, "install_dir": loc, "exes": exes, "source": "Launcher"}

    return sorted(games.values(), key=lambda x: x["name"].lower())
