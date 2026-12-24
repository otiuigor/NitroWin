# Windows Opt (v0.0.1)

Programa de otimização reversível do Windows 10/11.

## O que faz

- Escaneia hardware (CPU, RAM, GPU).
- Detecta jogos instalados (Steam, Epic, EA, GOG, Battle.net e registro de desinstalação).
- Oferece 3 níveis de pré-personalização:
  - **leve**: desativa transparência de janelas + limpeza de inicializadores não essenciais.
  - **equilibrado**: leve + desativa "fullscreen optimizations" nos jogos selecionados.
  - **avancado**: equilibrado + prioridade alta nos processos dos jogos.
- Os jogos selecionados são configurados conforme o hardware detectado.
- Backup automático antes de qualquer alteração:
  - Windows: exporta HKCU para `.reg` na pasta `backups/`.
  - Jogos: copia a pasta de instalação para dentro dela (`winopt-backup`).
- Botão "Revertar alterações" restaura o original (Windows e cada jogo).
- Botão "Pesquisar na internet" faz uma pesquisa sobre otimização de Windows/jogos.

## Interface (Tkinter)

- "Escanear hardware"
- "Detectar jogos"
- Selecionar nível (leve/equilibrado/avançado) e marcar jogos na lista
- "Aplicar otimização"
- "Pesquisar na internet"
- "Revertar alterações"

## Instalação

Zip disponível em Downloads: `WindowsOpt_0.0.1.zip` (ou `G:\Projetos\windows-opt\install.ps1`).

```powershell
pip install -r requirements.txt
python gui.py
```

## Estrutura

- `winopt/hardware.py` — varredura de CPU/RAM/GPU
- `winopt/games.py` — detecção de jogos
- `winopt/tweaks.py` — níveis de pré-personalização e ajustes de jogo
- `winopt/backup.py` — backup e reversão
- `winopt/registry_ops.py` — operações de registro
- `winopt/websearch.py` — pesquisa na internet
- `gui.py` — interface

## IA

A IA é limitada a responder aos botões do programa (não há chat livre). A pesquisa na internet é feita pelo módulo `websearch.py`.
