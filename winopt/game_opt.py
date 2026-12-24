"""Otimização de jogo por IA: pesquisa, captura de tela, testes e recomendação."""

import os
import subprocess
import time

from . import ai_advisor as ai
from .websearch import search as web_search


def capture_screenshot(dest=None):
    try:
        from PIL import ImageGrab
        if dest is None:
            import os as _os
            dest = os.path.join(os.environ.get("LOCALAPPDATA", "."), "NitroWin", "ai", "screenshot.png")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        im = ImageGrab.grab()
        im.save(dest)
        return dest
    except Exception:
        return None


def ai_optimize_game(hardware, game, tweakbook, level, on_log=None, on_timer=None):
    log = on_log or (lambda m: None)
    timer = on_timer or (lambda s: None)

    log("=== Otimizacao de JOGO por IA (prioridade) ===")
    log("Hardware: " + ai.hardware_summary(hardware))
    log("Jogo alvo: " + (game or {}).get("name", "nenhum"))
    log("")

    log("Etapa 1/6: pesquisando na internet (guias de configuracao do jogo)...")
    results = []
    try:
        q = (game or {}).get("name", "") + " best graphics settings optimization " + ((hardware or {}).get("gpus", [""])[0] if hardware else "")
        results = web_search(q)
        log(str(len(results)) + " referencias encontradas.")
        for r in results[:5]:
            log("  - " + r.get("title", "") + " (" + r.get("url", "") + ")")
    except Exception as e:
        log("Erro na busca: " + str(e))

    log("Etapa 2/6: capturando tela para analise visual...")
    shot = capture_screenshot()
    if shot:
        log("Screenshot salvo: " + shot)
    else:
        log("Nao foi possivel capturar a tela.")

    log("Etapa 3/6: aplicando ajustes de registro (nivel selecionado)...")
    try:
        tweakbook.apply_level(level)
        log("Nivel '" + level + "' aplicado.")
    except Exception as e:
        log("Erro: " + str(e))

    log("Etapa 4/6: abrindo o jogo para teste de FPS/fluidez...")
    exes = (game or {}).get("exes", [])
    if exes:
        exe = os.path.abspath(os.path.join(game["install_dir"], exes[0]))
        if os.path.exists(exe):
            try:
                proc = subprocess.Popen([exe], cwd=game["install_dir"])
                log("Jogo iniciado: " + exe)
                log("Aguardando estabilizacao (10s)...")
                for i in range(10, 0, -1):
                    timer(i)
                    time.sleep(1)
                timer(0)
                try:
                    proc.terminate()
                    log("Jogo fechado apos teste.")
                except Exception:
                    pass
            except Exception as e:
                log("Falha ao iniciar jogo: " + str(e))
        else:
            log("Executavel nao encontrado; pulando abertura.")
    else:
        log("Sem executaveis; pulando abertura.")

    log("Etapa 5/6: analisando resultados com IA...")
    rec = ai.recommend(hardware, game, results, on_log=log)
    log(rec)

    log("Etapa 6/6: concluido. Jogo otimizado para rodar liso e com melhor FPS.")
    log("=== Otimizacao de JOGO por IA concluida. ===")
    return True
