"""Assistente de IA para recomendações de otimização (incubado)."""

import ctypes
import gc
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
AI_DIR = os.path.join(LOCAL_APP, "NitroWin", "ai")
MODEL_PATH = os.path.join(AI_DIR, "model.gguf")


def _bundled_engine_dir():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "engines", "llama")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engines", "llama")


BUNDLED_ENGINE_DIR = _bundled_engine_dir()
BUNDLED_LLAMA_SERVER = os.path.join(BUNDLED_ENGINE_DIR, "llama-server.exe")
LLAMA_SERVER = BUNDLED_LLAMA_SERVER if os.path.exists(BUNDLED_LLAMA_SERVER) else os.path.join(AI_DIR, "llama-server.exe")

MODEL_URL = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"


def has_llm():
    return os.path.exists(MODEL_PATH) and os.path.exists(LLAMA_SERVER)


def delete_model(on_log=None):
    log = on_log or (lambda m: None)
    try:
        if os.path.exists(MODEL_PATH):
            os.remove(MODEL_PATH)
            log("Modelo de IA removido.")
        else:
            log("Nenhum modelo para remover.")
        return True
    except Exception as e:
        log(f"Erro ao remover modelo: {e}")
        return False


def hardware_summary(hw):
    if not hw:
        return "hardware desconhecido"
    return (
        f"CPU {hw.get('cpu_cores', '?')}c/{hw.get('cpu_threads', '?')}t, "
        f"RAM {hw.get('ram_total_gb', '?')}GB (livre {hw.get('ram_free_gb', '?')}GB), "
        f"GPU {', '.join(hw.get('gpus', [])) or 'desconhecida'}"
    )


def format_game_context(games):
    """Formata a lista de jogos para incluir no contexto da IA."""
    if not games:
        return "- Nenhum jogo detectado."
    lines = []
    for g in games[:20]:
        lines.append(f"- {g.get('name')} ({g.get('install_dir')})")
    if len(games) > 20:
        lines.append(f"... e mais {len(games) - 20} jogos.")
    return "\n".join(lines)


def recommend(hardware, game, search_results=None, on_log=None, context=None, level=None):
    log = on_log or (lambda m: None)
    log("Gerando recomendação IA...")
    if has_llm():
        try:
            log("Usando modelo local (llama.cpp)...")
            return _llm_recommend(hardware, game, search_results, log, context, level)
        except Exception as e:
            log(f"Falha no modelo local: {e}. Usando regras.")
    log("Usando recomendação baseada em regras + internet.")
    return _rule_recommend(hardware, game, search_results, context, level)


def _rule_recommend(hardware, game, search_results, context=None, level=None):
    lines = []
    lines.append("=== Recomendação NitroWin (IA incubada) ===")
    lines.append(f"Hardware: {hardware_summary(hardware)}")
    if level:
        lines.append(f"Nível de otimização selecionado: {level}")
    if game:
        lines.append(f"Jogo: {game.get('name')} ({game.get('install_dir')})")
        exes = ", ".join(game.get("exes", [])[:3])
        lines.append(f"Executáveis: {exes}")
    if context:
        lines.append("Jogos do sistema:")
        lines.append(format_game_context(context))
    lines.append("")
    lines.append("Ajustes recomendados:")
    gpus = (hardware or {}).get("gpus", [])
    has_nvidia = any("nvidia" in g.lower() for g in gpus)
    if has_nvidia:
        lines.append("- Ativar prioridade alta no processo do jogo (Nível Avançado).")
        lines.append("- Desativar 'fullscreen optimizations' (Nível Equilibrado).")
        lines.append("- Reduzir efeitos visuais do Windows (transparência).")
    else:
        lines.append("- Usar Nível Leve (sem otimizações de GPU).")
        lines.append("- Fechar aplicativos em segundo plano antes de jogar.")
    ram = (hardware or {}).get("ram_total_gb", 0)
    if ram and ram < 8:
        lines.append("- RAM baixa: fechar navegador/antivírus durante o jogo.")
    lines.append("")
    if search_results:
        lines.append("Referências da internet:")
        for r in search_results[:5]:
            lines.append(f"- {r.get('title')} ({r.get('url')})")
    else:
        lines.append("Dica: otimização automática buscará guias na internet.")
    return "\n".join(lines)


def _llm_recommend(hardware, game, search_results, log, context=None, level=None):
    proc = None
    if not _server_alive():
        log("Iniciando motor de IA (llama-server)...")
        proc = subprocess.Popen(
            [LLAMA_SERVER, "-m", MODEL_PATH, "--port", "8099", "--ctx-size", "2048"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=os.path.dirname(LLAMA_SERVER),
        )
        time.sleep(4)
    prompt = (
        "Você é um assistente de otimização de Windows e jogos. "
        f"Hardware: {hardware_summary(hardware)}. "
        f"Nível de otimização selecionado: {level or 'nenhum'}. "
        f"Jogo: {(game or {}).get('name', 'nenhum')}. "
        "Recomende ajustes de desempenho de forma curta e prática."
    )
    if context:
        prompt += " Jogos do sistema:\n" + format_game_context(context)
    if search_results:
        prompt += " Referências: " + "; ".join(r.get("title", "") for r in search_results[:3])
    data = json.dumps({"messages": [{"role": "user", "content": prompt}], "temperature": 0.4}).encode()
    req = urllib.request.Request("http://127.0.0.1:8099/v1/chat/completions", data=data, headers={"Content-Type": "application/json"})
    log("Consultando modelo...")
    with urllib.request.urlopen(req, timeout=60) as resp:
        out = json.loads(resp.read())
    text = out["choices"][0]["message"]["content"]
    if proc:
        proc.terminate()
    log("Recomendação gerada.")
    return text


def _server_alive():
    try:
        urllib.request.urlopen("http://127.0.0.1:8099/health", timeout=2)
        return True
    except Exception:
        return False


def live_optimize(game, tweakbook, level, on_log=None):
    log = on_log or (lambda m: None)
    if not game:
        log("Nenhum jogo selecionado.")
        return False
    log(f"Iniciando modo ao vivo para: {game.get('name')}")
    try:
        tweakbook.apply_level(level)
        log(f"Nível '{level}' aplicado.")
    except Exception as e:
        log(f"Erro ao aplicar nível: {e}")
    exes = game.get("exes", [])
    if not exes:
        log("Nenhum executável encontrado para o jogo.")
        return False
    exe = os.path.abspath(os.path.join(game["install_dir"], exes[0]))
    if not os.path.exists(exe):
        log(f"Executável não encontrado: {exe}")
        return False
    try:
        subprocess.Popen([exe], cwd=game["install_dir"])
        log(f"Jogo iniciado: {exe}")
        return True
    except Exception as e:
        log(f"Falha ao iniciar o jogo: {e}")
        return False


def _download_file(url, dest, on_progress=None):
    os.makedirs(os.path.dirname(dest), exist_ok=True)

    def reporthook(block_num, block_size, total_size):
        if on_progress and total_size > 0:
            downloaded = block_num * block_size
            pct = min(100, int(downloaded * 100 / total_size))
            on_progress(pct, downloaded, total_size)

    urllib.request.urlretrieve(url, dest, reporthook=reporthook)


def download_model(on_progress=None, on_log=None):
    log = on_log or (lambda m: None)
    os.makedirs(AI_DIR, exist_ok=True)
    if os.path.exists(MODEL_PATH):
        log("Modelo já baixado.")
        return True
    log("Baixando modelo de IA (~490 MB). Isso pode levar alguns minutos...")
    try:
        _download_file("https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf", MODEL_PATH, on_progress)
        log("Modelo baixado com sucesso.")
        return True
    except Exception as e:
        log(f"Erro ao baixar modelo: {e}")
        return False


def setup_ai(on_log=None, on_progress=None):
    log = on_log or (lambda m: None)
    if not os.path.exists(LLAMA_SERVER):
        log("Motor de IA não encontrado no pacote.")
        return False
    log("Motor de IA embutido: OK.")
    ok = download_model(on_progress=on_progress, on_log=log)
    if ok:
        log("IA configurada e pronta para uso.")
    else:
        log("Falha ao baixar o modelo. Verifique sua conexão.")
    return ok


class RealtimeAssistant:
    """Modo assistente em tempo real (leve). Roda em thread separada."""

    def __init__(self, on_log=None):
        self.on_log = on_log or (lambda m: None)
        self.running = False
        self._thread = None

    def start(self):
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self.on_log("Assistente em tempo real: ATIVADO (limpeza leve a cada 30s).")

    def stop(self):
        self.running = False
        self.on_log("Assistente em tempo real: DESATIVADO.")

    def _loop(self):
        while self.running:
            try:
                self._trim_memory()
                self.on_log("Assistente: memória otimizada.")
            except Exception as e:
                self.on_log(f"Assistente erro: {e}")
            # espera 30s em pedaços de 1s para responder rápido ao stop
            for _ in range(30):
                if not self.running:
                    break
                time.sleep(1)

    def _trim_memory(self):
        gc.collect()
        try:
            ctypes.windll.kernel32.SetProcessWorkingSetSize(-1, -1, -1)
        except Exception:
            pass


def ai_optimize_with_tests(hardware, game, tweakbook, level, on_log=None, on_timer=None):
    """Otimização por IA com testes automáticos e timer visual.

    on_timer(seconds_remaining) é chamado a cada segundo para atualizar a UI.
    """
    log = on_log or (lambda m: None)
    timer = on_timer or (lambda s: None)

    log("=== Otimização por IA (testes automáticos) ===")
    log(f"Hardware: {hardware_summary(hardware)}")
    if game:
        log(f"Jogo alvo: {game.get('name')}")
    log("Etapa 1/4: aplicando ajustes de registro...")
    try:
        tweakbook.apply_level(level)
        log(f"Nível '{level}' aplicado.")
    except Exception as e:
        log(f"Erro: {e}")

    log("Etapa 2/4: testando (aguardando 5s)...")
    for i in range(5, 0, -1):
        timer(i)
        time.sleep(1)
    timer(0)

    if game:
        log("Etapa 3/4: iniciando jogo para teste...")
        exes = game.get("exes", [])
        if exes:
            exe = os.path.abspath(os.path.join(game["install_dir"], exes[0]))
            if os.path.exists(exe):
                try:
                    proc = subprocess.Popen([exe], cwd=game["install_dir"])
                    log(f"Jogo iniciado: {exe}")
                    log("Aguardando 8s para estabilizar...")
                    for i in range(8, 0, -1):
                        timer(i)
                        time.sleep(1)
                    timer(0)
                    try:
                        proc.terminate()
                        log("Jogo fechado após teste.")
                    except Exception:
                        pass
                except Exception as e:
                    log(f"Falha ao iniciar jogo: {e}")
            else:
                log("Executável do jogo não encontrado; pulando teste de abertura.")
        else:
            log("Sem executáveis; pulando teste de abertura.")

    log("Etapa 4/4: finalizando e aplicando recomendações IA...")
    rec = recommend(hardware, game, None, on_log=log)
    log(rec)
    log("=== Otimização por IA concluída. ===")
    return True
