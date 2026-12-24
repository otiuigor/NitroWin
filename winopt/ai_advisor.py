"""Assistente de IA para recomendações de otimização (incubado)."""

import json
import os
import subprocess
import sys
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


def hardware_summary(hw):
    if not hw:
        return "hardware desconhecido"
    return (
        f"CPU {hw.get('cpu_cores', '?')}c/{hw.get('cpu_threads', '?')}t, "
        f"RAM {hw.get('ram_total_gb', '?')}GB (livre {hw.get('ram_free_gb', '?')}GB), "
        f"GPU {', '.join(hw.get('gpus', [])) or 'desconhecida'}"
    )


def recommend(hardware, game, search_results=None):
    if has_llm():
        try:
            return _llm_recommend(hardware, game, search_results)
        except Exception:
            pass
    return _rule_recommend(hardware, game, search_results)


def _rule_recommend(hardware, game, search_results):
    lines = []
    lines.append("=== Recomendação NitroWin (IA incubada) ===")
    lines.append(f"Hardware: {hardware_summary(hardware)}")
    if game:
        lines.append(f"Jogo: {game.get('name')} ({game.get('install_dir')})")
        exes = ", ".join(game.get("exes", [])[:3])
        lines.append(f"Executáveis: {exes}")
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
        lines.append("Dica: use 'Pesquisar na internet' para buscar guias específicos do jogo.")
    return "\n".join(lines)


def _llm_recommend(hardware, game, search_results):
    proc = None
    if not _server_alive():
        proc = subprocess.Popen(
            [LLAMA_SERVER, "-m", MODEL_PATH, "--port", "8099", "--ctx-size", "2048"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=os.path.dirname(LLAMA_SERVER),
        )
        time.sleep(4)
    prompt = (
        "Você é um assistente de otimização de Windows e jogos. "
        f"Hardware: {hardware_summary(hardware)}. "
        f"Jogo: {(game or {}).get('name', 'nenhum')}. "
        "Recomende ajustes de desempenho de forma curta e prática."
    )
    if search_results:
        prompt += " Referências: " + "; ".join(r.get("title", "") for r in search_results[:3])
    data = json.dumps({"messages": [{"role": "user", "content": prompt}], "temperature": 0.4}).encode()
    req = urllib.request.Request("http://127.0.0.1:8099/v1/chat/completions", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        out = json.loads(resp.read())
    text = out["choices"][0]["message"]["content"]
    if proc:
        proc.terminate()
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
    # motor já embutido (llama-server.exe no pacote)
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
