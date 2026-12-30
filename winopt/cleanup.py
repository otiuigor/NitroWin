"""Detecção de arquivos órfãos (para a limpeza de Windows).

Varre diretórios com lixo típico (Temp do Windows, Temp do usuário) e retorna
arquivos que não pertencem a nenhum programa instalado (conforme o registro
de desinstalação) nem à própria instalação do NitroWin.
"""

import os
from winopt.games import get_uninstall_list


def _installed_dirs():
    dirs = []
    for _name, loc in get_uninstall_list():
        if loc and os.path.isdir(loc):
            dirs.append(os.path.normpath(loc).lower())
    return dirs


def _is_orphan(path, installed_dirs):
    norm = os.path.normpath(path).lower()
    for d in installed_dirs:
        if norm.startswith(d + os.sep):
            return False
    return True


def find_orphan_files():
    """Retorna lista de caminhos de arquivos órfãos."""
    junk_dirs = []
    win_temp = os.path.join("C:", os.sep, "Windows", "Temp")
    junk_dirs.append(win_temp)
    user_temp = os.environ.get("TEMP")
    if user_temp and os.path.isdir(user_temp):
        junk_dirs.append(user_temp)

    installed = _installed_dirs()
    orphans = []
    seen = set()
    for d in junk_dirs:
        if not os.path.isdir(d):
            continue
        for root, dirs, files in os.walk(d):
            for f in files:
                p = os.path.join(root, f)
                if p not in seen:
                    seen.add(p)
                    if _is_orphan(p, installed):
                        orphans.append(p)
    return orphans
