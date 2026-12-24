"""Operações de registro via winreg (Windows)."""

import subprocess
import winreg

REG_HKCU = winreg.HKEY_CURRENT_USER
REG_HKLM = winreg.HKEY_LOCAL_MACHINE

_HIVE_PREFIX = {REG_HKCU: "HKCU", REG_HKLM: "HKLM"}


def _full_subkey(root, subkey):
    return _HIVE_PREFIX.get(root, "HKCU") + "\\" + subkey


def open_key(root, subkey, access=winreg.KEY_READ | winreg.KEY_WRITE):
    return winreg.OpenKey(root, subkey, 0, access)


def get_value(root, subkey, name, default=None, vtype=None):
    try:
        with open_key(root, subkey) as k:
            try:
                val, cur_vt = winreg.QueryValueEx(k, name)
            except OSError:
                return False, default
            if vtype is not None and cur_vt != vtype:
                return False, default
            return True, val
    except FileNotFoundError:
        return False, default
    except OSError:
        return False, default


def set_value(root, subkey, name, value, vtype=winreg.REG_SZ):
    vtype_name = {winreg.REG_SZ: "REG_SZ", winreg.REG_DWORD: "REG_DWORD", winreg.REG_EXPAND_SZ: "REG_EXPAND_SZ"}.get(vtype, "REG_SZ")
    cmd = ["reg", "add", _full_subkey(root, subkey), "/v", name, "/t", vtype_name, "/d", str(value), "/f"]
    try:
        subprocess.run(cmd, capture_output=True, timeout=10)
        return True
    except Exception:
        return False


def delete_value(root, subkey, name):
    cmd = ["reg", "delete", _full_subkey(root, subkey), "/v", name, "/f"]
    try:
        subprocess.run(cmd, capture_output=True, timeout=10)
        return True
    except Exception:
        return False


def snapshot_subkey(root, subkey):
    result = {}
    try:
        k = open_key(root, subkey)
    except FileNotFoundError:
        return result
    try:
        i = 0
        while True:
            try:
                _name, val, vt = winreg.EnumValue(k, i)
            except OSError:
                break
            result[_name] = (vt, val)
            i += 1
    finally:
        try:
            k.Close()
        except Exception:
            pass
    return result


def clear_subkey(root, subkey):
    try:
        k = open_key(root, subkey)
    except FileNotFoundError:
        return
    try:
        names = []
        i = 0
        while True:
            try:
                name, _val, _vt = winreg.EnumValue(k, i)
            except OSError:
                break
            names.append(name)
            i += 1
        for name in names:
            try:
                winreg.DeleteValue(k, name)
            except OSError:
                pass
    finally:
        try:
            k.Close()
        except Exception:
            pass


def restore_subkey(root, subkey, snapshot):
    clear_subkey(root, subkey)
    for name, (vt, val) in snapshot.items():
        set_value(root, subkey, name, val, vtype=vt)
