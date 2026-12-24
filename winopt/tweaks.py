"""Níveis de pré-personalização e ajustes de jogo."""

import ctypes
import os
import subprocess
import winreg

from . import registry_ops

REG_HKCU = registry_ops.REG_HKCU

KEY_DESKTOP = r"Control Panel\Desktop"
KEY_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
KEY_APPTFLAGS = r"Software\Microsoft\Windows\CurrentVersion\AppCompatFlags"

APPCOMPAT_DISABLE_FULLSCREEN = "0x00000040"

PRIORITY_HIGH = 0x00004000
PRIORITY_NORMAL = 0x00000040

PROCESS_SET_INFORMATION = 0x0200
PROCESS_QUERY_INFORMATION = 0x0400


class Tweak:
    def __init__(self, name, key, value_name, vtype, value, snapshot=False):
        self.name = name
        self.key = key
        self.value_name = value_name
        self.vtype = vtype
        self.value = value
        self.snapshot = snapshot
        self._original = None
        self.applied = False

    def apply(self):
        if self.snapshot:
            self._original = registry_ops.snapshot_subkey(REG_HKCU, self.key)
            registry_ops.clear_subkey(REG_HKCU, self.key)
            self.applied = True
            return True
        exists, original = registry_ops.get_value(REG_HKCU, self.key, self.value_name, default=None)
        ok = registry_ops.set_value(REG_HKCU, self.key, self.value_name, self.value, vtype=self.vtype)
        if ok:
            self._original = (exists, original)
            self.applied = True
        return ok

    def restore(self):
        if self.snapshot:
            registry_ops.restore_subkey(REG_HKCU, self.key, self._original or {})
            self._original = None
            self.applied = False
            return
        if self._original is None:
            return
        exists, original = self._original
        if exists:
            vtype = winreg.REG_DWORD if isinstance(original, int) else winreg.REG_SZ
            registry_ops.set_value(REG_HKCU, self.key, self.value_name, original, vtype=vtype)
        else:
            registry_ops.delete_value(REG_HKCU, self.key, self.value_name)
        self._original = None
        self.applied = False


class GameTweak:
    def __init__(self, game):
        self.game = game
        self.exes = game["exes"]
        self.applied = False

    def _exe_abs(self, exe):
        base = os.path.abspath(self.game["install_dir"])
        return os.path.abspath(os.path.join(base, exe))

    def apply(self):
        changed = False
        for exe in self.exes:
            full = self._exe_abs(exe)
            if not full.startswith(os.path.abspath(self.game["install_dir"])):
                continue
            ok = registry_ops.set_value(
                REG_HKCU, KEY_APPTFLAGS, full, APPCOMPAT_DISABLE_FULLSCREEN,
                vtype=winreg.REG_SZ,
            )
            if ok:
                self.applied = True
                changed = True
        return changed

    def restore(self):
        for exe in self.exes:
            full = self._exe_abs(exe)
            registry_ops.delete_value(REG_HKCU, KEY_APPTFLAGS, full)
        self.applied = False


class GamePriorityTweak:
    def __init__(self, game):
        self.game = game
        self.pids = set()

    @staticmethod
    def _get_pids(exe_name):
        try:
            out = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5,
            )
            pids = set()
            for line in out.stdout.splitlines():
                parts = line.strip().split(",")
                if len(parts) >= 2 and parts[1].strip().isdigit():
                    pids.add(int(parts[1]))
            return pids
        except Exception:
            return set()

    def _set_priority(self, pid, priority):
        try:
            handle = ctypes.windll.kernel32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_INFORMATION, False, pid)
            if not handle:
                return False
            try:
                return bool(ctypes.windll.kernel32.SetPriorityClass(handle, priority))
            finally:
                ctypes.windll.kernel32.CloseHandle(handle)
        except Exception:
            return False

    def apply(self):
        changed = False
        for exe in self.game["exes"]:
            name = os.path.basename(exe)
            for pid in self._get_pids(name):
                if self._set_priority(pid, PRIORITY_HIGH):
                    self.pids.add(pid)
                    changed = True
        return changed

    def restore(self):
        for pid in self.pids:
            self._set_priority(pid, PRIORITY_NORMAL)
        self.pids.clear()


def build_tweakbook(games):
    tweaks_leve = [
        Tweak(
            "Desativar transparência do Windows",
            KEY_DESKTOP,
            "EnableWindowTransparency",
            winreg.REG_DWORD,
            0,
        ),
        Tweak(
            "Limpar inicializadores não essenciais",
            KEY_RUN,
            None,
            None,
            None,
            snapshot=True,
        ),
    ]
    game_tweaks = [GameTweak(g) for g in games]
    priority_tweaks = [GamePriorityTweak(g) for g in games]

    levels = {
        "leve": list(tweaks_leve),
        "equilibrado": list(tweaks_leve) + list(game_tweaks),
        "avancado": list(tweaks_leve) + list(game_tweaks) + list(priority_tweaks),
    }
    book = TweakBook()
    book.levels = levels
    book.game_tweaks = game_tweaks
    book.priority_tweaks = priority_tweaks
    return book


class TweakBook:
    def __init__(self):
        self.levels = {}
        self.game_tweaks = []
        self.priority_tweaks = []

    def apply_level(self, level):
        if level not in self.levels:
            raise ValueError(f"Nível desconhecido: {level}")
        for t in self.levels[level]:
            t.apply()

    def restore(self):
        for t in self.levels.get("leve", []):
            t.restore()
        for gt in self.game_tweaks:
            gt.restore()
        for pt in self.priority_tweaks:
            pt.restore()
