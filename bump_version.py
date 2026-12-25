"""Bump da versão do NitroWin.

Lê a versão atual (ex.: '0.0.5') e a incrementa no patch (0.0.5 -> 0.0.6),
atualizando todos os arquivos onde ela aparece.
"""

import re

FILES = [
    "gui.py",
    "README.md",
    "installer.iss",
    "winopt/__init__.py",
]

# Pequena função para extrair a versão atual
def read_current_version():
    with open("winopt/__init__.py", "r", encoding="utf-8") as f:
        m = re.search(r'__version__\s*=\s*"([^"]+)"', f.read())
    if not m:
        raise SystemExit("Não foi possível ler a versão atual de winopt/__init__.py")
    return m.group(1)

def bump(version):
    parts = version.split(".")
    parts[2] = str(int(parts[2]) + 1)
    return ".".join(parts)

def replace_in_file(path, old, new):
    with open(path, "r", encoding="utf-8", newline="") as f:
        content = f.read()
    if old not in content:
        print(f"AVISO: {path} não contém {old}")
        return
    content = content.replace(old, new)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    print(f"{path}: {old} -> {new}")

def main():
    current = read_current_version()
    new = bump(current)
    print(f"Bump: {current} -> {new}")
    for path in FILES:
        replace_in_file(path, current, new)

if __name__ == "__main__":
    main()
