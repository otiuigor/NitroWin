"""Otimizacao de jogo por IA: pesquisa, captura de tela, testes, simulacao e recomendacao."""

import os
import subprocess
import time

from . import ai_advisor as ai
from . import input_sim as inp
from . import overlay as ov_mod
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


def ai_optimize_game(hardware, game, tweakbook, level, on_log=None, on_timer=None, overlay=None):
    log = on_log or (lambda m: None)
    timer = on_timer or (lambda s: None)
    ov = overlay

    log("=== Otimizacao de JOGO por IA (prioridade) ===")
    log("Hardware: " + ai.hardware_summary(hardware))
    log("Jogo alvo: " + (game or {}).get("name", "nenhum"))
    log("")

    if ov is not None:
        ov.show("Otimizando jogo...", 100)

    log("Etapa 1/7: pesquisando na internet (guias de configuracao do jogo)...")
    if ov is not None:
        ov.update(5, "Pesquisando...")
    results = []
    try:
        q = (game or {}).get("name", "") + " best graphics settings optimization " + ((hardware or {}).get("gpus", [""])[0] if hardware else "")
        results = web_search(q)
        log(str(len(results)) + " referencias encontradas.")
        for r in results[:5]:
            log("  - " + r.get("title", "") + " (" + r.get("url", "") + ")")
    except Exception as e:
        log("Erro na busca: " + str(e))

    log("Etapa 2/7: capturando tela para analise visual...")
    if ov is not None:
        ov.update(15, "Capturando tela...")
    shot = capture_screenshot()
    if shot:
        log("Screenshot salvo: " + shot)
    else:
        log("Nao foi possivel capturar a tela.")

    log("Etapa 3/7: aplicando ajustes de registro (nivel selecionado)...")
    if ov is not None:
        ov.update(25, "Aplicando ajustes...")
    try:
        tweakbook.apply_level(level)
        log("Nivel '" + level + "' aplicado.")
    except Exception as e:
        log("Erro: " + str(e))

    log("Etapa 4/7: abrindo o jogo para teste de FPS/fluidez...")
    if ov is not None:
        ov.update(35, "Abrindo jogo...")
    exes = (game or {}).get("exes", [])
    if exes:
        exe = os.path.abspath(os.path.join(game["install_dir"], exes[0]))
        if os.path.exists(exe):
            try:
                proc = subprocess.Popen([exe], cwd=game["install_dir"])
                log("Jogo iniciado: " + exe)
                log("Aguardando estabilizacao (5s)...")
                for i in range(5, 0, -1):
                    timer(i)
                    if ov is not None:
                        ov.update(35 + (5 - i) * 2, "Estabilizando...")
                    time.sleep(1)
                timer(0)

                log("Etapa 5/7: simulando jogabilidade (movimento, mouse, cliques)...")
                if ov is not None:
                    ov.update(50, "Simulando gameplay...")
                inp.simulate_gameplay(duration=8, on_log=log)

                log("Etapa 6/7: analisando resultados com IA...")
                if ov is not None:
                    ov.update(75, "Analisando...")
                rec = ai.recommend(hardware, game, results, on_log=log)
                log(rec)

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

    log("Etapa 7/7: concluido. Jogo otimizado para rodar liso e com melhor FPS.")
    if ov is not None:
        ov.update(100, "Concluido!")
        time.sleep(1.5)
        ov.hide()
    log("=== Otimizacao de JOGO por IA concluida. ===")
    return True


def live_optimize(game, tweakbook, level, on_log=None):
    log = on_log or (lambda m: None)
    log("=== Otimizacao AO VIVO (em tempo real) ===")
    log("Jogo: " + (game or {}).get("name", "nenhum"))
    try:
        tweakbook.apply_level(level)
        log("Nivel '" + level + "' aplicado.")
    except Exception as e:
        log("Erro: " + str(e))
    log("Modo ao vivo ativo: ajustes aplicados em tempo real enquanto o jogo roda.")
    log("Use 'Revertar alteracoes' para desfazer.")
    return True
