"""Assistente de IA local + Monitoramento Inteligente em Tempo Real (RAM & Jogos)."""

import ctypes
import gc
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

from . import hardware as hw
from .tweaks import GamePriorityTweak, PRIORITY_HIGH

LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
AI_DIR = os.path.join(LOCAL_APP, "NitroWin", "ai")
MODEL_PATH = os.path.join(AI_DIR, "model.gguf")
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _bundled_engine_dir():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "engines", "llama")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engines", "llama")


BUNDLED_ENGINE_DIR = _bundled_engine_dir()
BUNDLED_LLAMA_SERVER = os.path.join(BUNDLED_ENGINE_DIR, "llama-server.exe")
BUNDLED_VISION_CLI = os.path.join(BUNDLED_ENGINE_DIR, "llama-qwen2vl-cli.exe")
LLAMA_SERVER = BUNDLED_LLAMA_SERVER if os.path.exists(BUNDLED_LLAMA_SERVER) else os.path.join(AI_DIR, "llama-server.exe")
VISION_MODEL_PATH = os.path.join(AI_DIR, "vision.gguf")
VISION_MMPROJ_PATH = os.path.join(AI_DIR, "mmproj.gguf")


def has_vision_llm():
    return (
        os.path.exists(BUNDLED_VISION_CLI)
        and os.path.exists(VISION_MODEL_PATH)
        and os.path.exists(VISION_MMPROJ_PATH)
    )


def analyze_screen_with_vision(image_path, game_name="Jogo", on_log=None):
    """Usa o motor multimodal (llama-qwen2vl-cli.exe) para analisar a tela do jogo, se disponível."""
    log = on_log or (lambda m: None)
    if not image_path or not os.path.exists(image_path):
        return None
    if not has_vision_llm():
        return None
    try:
        log("[IA Visão] Analisando captura de tela do jogo...")
        prompt = (
            f"Analise esta tela do jogo {game_name}. Em 2 frases curtas em português, "
            "diga se há menu gráfico visível ou queda de nitidez/FPS e qual ajuste priorizar."
        )
        out = subprocess.run(
            [BUNDLED_VISION_CLI, "-m", VISION_MODEL_PATH, "--mmproj", VISION_MMPROJ_PATH,
             "--image", image_path, "-p", prompt, "-n", "90"],
            capture_output=True, text=True, timeout=30, creationflags=_NO_WINDOW,
        )
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()[-400:]
    except Exception as e:
        log(f"[IA Visão] Aviso: {e}")
    return None

MODEL_URL = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"

# Processos críticos do Windows que NUNCA devem ser tocados pelo liberador de RAM
PROTECTED_PROCS = {
    "system", "smss.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe",
    "svchost.exe", "dwm.exe", "explorer.exe", "winlogon.exe", "fontdrvhost.exe",
    "audiodg.exe", "memory compression", "registry", "idle", "python.exe", "pythonw.exe",
    "nitrowin.exe", "taskmgr.exe",
}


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


def hardware_summary(h):
    if not h:
        return "hardware desconhecido"
    return (
        f"{h.get('os_full', 'Windows')} | "
        f"CPU {h.get('cpu_name', '')} ({h.get('cpu_cores', '?')}c/{h.get('cpu_threads', '?')}t) | "
        f"RAM {h.get('ram_total_gb', '?')}GB (livre {h.get('ram_free_gb', '?')}GB) | "
        f"GPU {', '.join(h.get('gpus', [])) or 'desconhecida'}"
    )


def format_game_context(games):
    if not games:
        return "- Nenhum jogo detectado."
    lines = [f"- {g.get('name')} ({g.get('install_dir')})" for g in games[:20]]
    if len(games) > 20:
        lines.append(f"... e mais {len(games) - 20} jogos.")
    return "\n".join(lines)


def recommend(hardware, game, search_results=None, on_log=None, context=None, level=None):
    log = on_log or (lambda m: None)
    log("Gerando recomendação inteligente...")
    if has_llm():
        try:
            log("Usando modelo local (llama.cpp)...")
            return _llm_recommend(hardware, game, search_results, log, context, level)
        except Exception as e:
            log(f"Falha no modelo local: {e}. Usando motor de regras.")
    log("Usando recomendação baseada no seu hardware + Windows.")
    return _rule_recommend(hardware, game, search_results, context, level)


def _rule_recommend(hardware, game, search_results, context=None, level=None):
    lines = ["=== Recomendação NitroWin ==="]
    lines.append(f"Sistema: {hardware_summary(hardware)}")
    if level:
        lines.append(f"Perfil atual: {level.capitalize()}")
    if game:
        lines.append(f"Jogo selecionado: {game.get('name')}")
    lines.append("")
    lines.append("Recomendações práticas para o seu PC:")
    gpus = (hardware or {}).get("gpus", [])
    gpu_str = " ".join(gpus).lower()
    if "nvidia" in gpu_str or "rtx" in gpu_str or "gtx" in gpu_str:
        lines.append("• GPU NVIDIA detectada: ative HAGS (Agendamento de GPU) e Modo de Jogo.")
        lines.append("• Desative o Xbox Game DVR para eliminar micro-stuttering.")
    elif "radeon" in gpu_str or "amd" in gpu_str:
        lines.append("• GPU AMD detectada: use o perfil Equilibrado/Avançado com Modo de Jogo e MMCSS.")
    else:
        lines.append("• Recomendado perfil Leve + desativação de transparências e apps em segundo plano.")

    ram = (hardware or {}).get("ram_total_gb", 0)
    if ram and ram <= 16:
        lines.append(f"• Com {ram} GB de RAM, deixe o Assistente Ativo ligado para descarregar RAM de apps ociosos.")
    else:
        lines.append("• Excelente quantidade de RAM! Foque em prioridade de CPU (MMCSS) e plano Alto Desempenho.")

    if search_results:
        lines.append("")
        lines.append("Guias encontrados na internet:")
        for r in search_results[:4]:
            lines.append(f"• {r.get('title')} ({r.get('url')})")
    return "\n".join(lines)


def _llm_recommend(hardware, game, search_results, log, context=None, level=None):
    proc = None
    if not _server_alive():
        log("Iniciando motor de IA (llama-server)...")
        proc = subprocess.Popen(
            [LLAMA_SERVER, "-m", MODEL_PATH, "--port", "8099", "--ctx-size", "2048"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            cwd=os.path.dirname(LLAMA_SERVER), creationflags=_NO_WINDOW,
        )
        time.sleep(4)
    prompt = (
        "Você é um especialista em otimização de Windows 10/11 e jogos. "
        f"Hardware: {hardware_summary(hardware)}. "
        f"Perfil: {level or 'equilibrado'}. "
        f"Jogo: {(game or {}).get('name', 'uso geral')}. "
        "Dê 4 recomendações curtas, diretas e práticas em português."
    )
    if search_results:
        prompt += " Referências: " + "; ".join(r.get("title", "") for r in search_results[:3])
    data = json.dumps({"messages": [{"role": "user", "content": prompt}], "temperature": 0.4}).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8099/v1/chat/completions",
        data=data, headers={"Content-Type": "application/json"},
    )
    log("Consultando modelo local...")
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


def ai_decide_optimization(hardware, game, telemetry=None, user_feedback="initial", on_log=None):
    """Usa o modelo de IA local (llama.cpp) para decidir o plano de otimização em JSON estruturado."""
    log = on_log or (lambda m: None)
    gpu_live = telemetry or hw.get_gpu_live_stats() or {}
    ram = hw.get_ram_stats()

    # Fallback determinístico inteligente (usado se o modelo local não estiver baixado)
    default_profile = "balanced"
    if user_feedback == "max_fps":
        default_profile = "max_fps"
    elif user_feedback == "quality_sharp":
        default_profile = "quality_sharp"
    elif user_feedback == "stability":
        default_profile = "stability"
    elif ram["percent"] >= 75 or (gpu_live.get("gpu_util", 0) >= 92):
        default_profile = "max_fps"

    decision = {
        "profile": default_profile,
        "trim_ram": True,
        "high_priority": True,
        "reason": (
            f"Análise automática: RAM em {ram['percent']}% ({ram['free_gb']} GB livres)"
            + (f", GPU em {gpu_live['gpu_util']}% ({gpu_live['vram_used_mb']}/{gpu_live['vram_total_mb']} MB VRAM, {gpu_live['gpu_temp_c']}°C)" if gpu_live else "")
            + f". Perfil escolhido: {default_profile}."
        ),
        "source": "regras",
    }

    if not has_llm():
        return decision

    proc = None
    try:
        if not _server_alive():
            log("[IA Local] Iniciando motor llama.cpp para análise profunda...")
            proc = subprocess.Popen(
                [LLAMA_SERVER, "-m", MODEL_PATH, "--port", "8099", "--ctx-size", "2048"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                cwd=os.path.dirname(LLAMA_SERVER), creationflags=_NO_WINDOW,
            )
            time.sleep(3.5)

        prompt = (
            "Você é o motor interno de otimização do NitroWin. Responda APENAS com um JSON válido contendo: "
            '{"profile": "balanced"|"max_fps"|"quality_sharp"|"stability", "trim_ram": true|false, '
            '"high_priority": true|false, "reason": "explicacao curta em portugues"}.\n'
            f"Hardware: {hardware_summary(hardware)}\n"
            f"RAM atual: {ram['percent']}% usada ({ram['free_gb']} GB livres)\n"
            f"GPU ao vivo: {json.dumps(gpu_live)}\n"
            f"Jogo: {(game or {}).get('name', 'Windows')}\n"
            f"Pedido do usuário: {user_feedback}"
        )
        data = json.dumps({
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 180,
        }).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:8099/v1/chat/completions",
            data=data, headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=35) as resp:
            out = json.loads(resp.read())
        raw = out["choices"][0]["message"]["content"].strip()
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            parsed = json.loads(raw[start:end + 1])
            if parsed.get("profile") in ("balanced", "max_fps", "quality_sharp", "stability"):
                decision["profile"] = parsed["profile"]
            if isinstance(parsed.get("trim_ram"), bool):
                decision["trim_ram"] = parsed["trim_ram"]
            if isinstance(parsed.get("high_priority"), bool):
                decision["high_priority"] = parsed["high_priority"]
            if parsed.get("reason"):
                decision["reason"] = str(parsed["reason"])
            decision["source"] = "llama.cpp"
            log("[IA Local] Decisão estruturada gerada pelo modelo local.")
    except Exception as e:
        log(f"[IA Local] Fallback seguro ativado ({e}).")
    finally:
        if proc:
            try:
                proc.terminate()
            except Exception:
                pass
    return decision


def live_optimize(game, tweakbook, level, on_log=None):
    log = on_log or (lambda m: None)
    if not game:
        log("Nenhum jogo selecionado.")
        return False
    log(f"Aplicando perfil '{level}' e iniciando {game.get('name')}...")
    try:
        tweakbook.apply_level(level)
    except Exception as e:
        log(f"Aviso ao aplicar perfil: {e}")
    exes = game.get("exes", [])
    if not exes:
        log("Nenhum executável encontrado para o jogo.")
        return False
    exe = os.path.abspath(os.path.join(game["install_dir"], exes[0]))
    if not os.path.exists(exe):
        log(f"Executável não encontrado: {exe}")
        return False
    try:
        proc = subprocess.Popen([exe], cwd=game["install_dir"])
        GamePriorityTweak.set_priority(proc.pid, PRIORITY_HIGH)
        log(f"Jogo iniciado com prioridade ALTA: {os.path.basename(exe)} (PID {proc.pid})")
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
    log("Baixando modelo de IA (~490 MB). Aguarde...")
    try:
        _download_file(MODEL_URL, MODEL_PATH, on_progress)
        log("Modelo baixado com sucesso.")
        return True
    except Exception as e:
        log(f"Erro ao baixar modelo: {e}")
        return False


def setup_ai(on_log=None, on_progress=None):
    log = on_log or (lambda m: None)
    if not os.path.exists(LLAMA_SERVER):
        log("Motor de IA (llama-server.exe) não encontrado no pacote.")
        return False
    log("Motor de IA embutido: OK.")
    return download_model(on_progress=on_progress, on_log=log)


def trim_system_ram(exclude_exes=None):
    """Libera RAM (Working Set) de processos ociosos de forma segura. Retorna MB liberados."""
    exclude = set(PROTECTED_PROCS)
    if exclude_exes:
        exclude.update(e.lower() for e in exclude_exes)

    before = hw.get_ram_stats()["free_gb"]
    gc.collect()
    psapi = getattr(ctypes.windll, "psapi", None)
    kernel32 = ctypes.windll.kernel32
    PROCESS_SET_QUOTA = 0x0100
    PROCESS_QUERY_LIMITED = 0x1000

    try:
        out = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5, creationflags=_NO_WINDOW,
        )
        for line in out.stdout.splitlines():
            parts = [p.strip('" ') for p in line.split(",")]
            if len(parts) < 2:
                continue
            name = parts[0].lower()
            if name in exclude or not parts[1].isdigit():
                continue
            pid = int(parts[1])
            handle = kernel32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_LIMITED, False, pid)
            if handle:
                try:
                    if psapi:
                        psapi.EmptyWorkingSet(handle)
                    else:
                        kernel32.SetProcessWorkingSetSize(handle, -1, -1)
                except Exception:
                    pass
                finally:
                    kernel32.CloseHandle(handle)
    except Exception:
        pass

    after = hw.get_ram_stats()["free_gb"]
    freed_mb = max(0, int(round((after - before) * 1024)))
    return freed_mb


class RealtimeAssistant:
    """Monitoramento ativo com IA: detecta jogos abertos, prioriza CPU e descarrega RAM."""

    def __init__(self, on_log=None, on_status=None):
        self.on_log = on_log or (lambda m: None)
        self.on_status = on_status or (lambda s: None)
        self.running = False
        self._thread = None
        self.known_games = []  # lista de dicts {name, exes}
        self.boosted_pids = set()
        self.active_game = None
        self.total_mb_freed = 0
        self.ram_threshold = 78  # % de uso de RAM que dispara limpeza automática

    def set_games(self, games):
        self.known_games = list(games or [])

    def start(self):
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self.on_log("Assistente IA Ativo: monitorando jogos, prioridade de CPU e memória RAM.")

    def stop(self):
        self.running = False
        self.active_game = None
        self.boosted_pids.clear()
        self.on_log("Assistente IA Ativo: DESLIGADO.")

    def _running_processes(self):
        procs = []
        try:
            out = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5, creationflags=_NO_WINDOW,
            )
            for line in out.stdout.splitlines():
                parts = [p.strip('" ') for p in line.split(",")]
                if len(parts) >= 2 and parts[1].isdigit():
                    procs.append((parts[0].lower(), int(parts[1])))
        except Exception:
            pass
        return procs

    def _check_games(self, procs):
        exe_map = {}
        for g in self.known_games:
            for ex in g.get("exes", []):
                exe_map[os.path.basename(ex).lower()] = g["name"]

        found_game = None
        for pname, pid in procs:
            if pname in exe_map:
                found_game = exe_map[pname]
                if pid not in self.boosted_pids:
                    if GamePriorityTweak.set_priority(pid, PRIORITY_HIGH):
                        self.boosted_pids.add(pid)
                        self.on_log(f"[Assistente IA] Jogo detectado: {found_game} -> Prioridade ALTA aplicada!")
                        freed = trim_system_ram(exclude_exes=[pname])
                        self.total_mb_freed += freed
                        if freed > 0:
                            self.on_log(f"[Assistente IA] {freed} MB de RAM liberados para {found_game}.")
        self.active_game = found_game

    def _loop(self):
        tick = 0
        while self.running:
            try:
                ram = hw.get_ram_stats()
                procs = self._running_processes()
                self._check_games(procs)

                # Limpeza automática se RAM passar do limite ou a cada 60s
                if ram["percent"] >= self.ram_threshold or (tick > 0 and tick % 6 == 0):
                    exclude = []
                    if self.active_game:
                        for g in self.known_games:
                            if g["name"] == self.active_game:
                                exclude = [os.path.basename(e) for e in g.get("exes", [])]
                    freed = trim_system_ram(exclude_exes=exclude)
                    if freed > 0:
                        self.total_mb_freed += freed
                        self.on_log(f"[Assistente IA] RAM otimizada automaticamente: +{freed} MB livres.")

                self.on_status({
                    "running": True,
                    "ram_percent": ram["percent"],
                    "ram_free_gb": ram["free_gb"],
                    "ram_total_gb": ram["total_gb"],
                    "active_game": self.active_game,
                    "total_mb_freed": self.total_mb_freed,
                })
                tick += 1
            except Exception as e:
                self.on_log(f"[Assistente IA] Aviso: {e}")

            for _ in range(10):
                if not self.running:
                    break
                time.sleep(1)
