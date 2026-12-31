"""Motor comercial de Otimização Automatizada de Jogos por IA com ciclo de teste e feedback."""

import os
import re
import shutil
import subprocess
import time

from . import ai_advisor as ai
from . import backup as bk
from . import input_sim as inp
from .tweaks import build_tweakbook, GamePriorityTweak, PRIORITY_HIGH

PROFILES = {
    "balanced": {
        "title": "Equilibrado (FPS + Qualidade)",
        "level": "equilibrado",
        "tweaks": {
            "disable_transparency", "fast_menus", "enable_game_mode",
            "disable_gamedvr", "disable_bg_apps", "power_high_perf",
        },
        "summary": "Ativa Modo de Jogo, plano Alto Desempenho, desativa Game DVR e libera RAM.",
    },
    "max_fps": {
        "title": "Máximo FPS (Competitivo)",
        "level": "avancado",
        "tweaks": {
            "disable_transparency", "fast_menus", "disable_tips_ads",
            "disable_widgets", "disable_bing_search", "disable_telemetry_ui",
            "enable_game_mode", "disable_gamedvr", "disable_bg_apps",
            "power_high_perf", "mouse_raw", "mmcss_games",
            "network_throttling", "enable_hags", "win32_priority_sep",
            "disable_power_throttling",
        },
        "summary": "Aplica todos os ajustes de baixa latência (Win32PrioritySeparation, Power Throttling OFF, MMCSS, HAGS, Rede, Widgets OFF) + Prioridade ALTA + descarga de RAM.",
    },
    "quality_sharp": {
        "title": "Qualidade & Nitidez",
        "level": "equilibrado",
        "tweaks": {
            "enable_game_mode", "disable_gamedvr", "power_high_perf",
            "mmcss_games", "enable_hags",
        },
        "summary": "Mantém o visual do Windows intacto e prioriza estabilidade de GPU (HAGS + MMCSS) para máxima nitidez sem quedas.",
    },
    "stability": {
        "title": "Anti-Stuttering (Estabilidade)",
        "level": "avancado",
        "tweaks": {
            "disable_transparency", "enable_game_mode", "disable_gamedvr",
            "disable_bg_apps", "power_high_perf", "mmcss_games",
            "network_throttling",
        },
        "summary": "Foca em eliminar travamentos: desativa gravação em 2º plano, apps ocultos, throttling de rede e limpa RAM.",
    },
}


class AIGameOptimizerSession:
    """Gerencia uma sessão automatizada de otimização de jogo conduzida pela IA."""

    def __init__(self, hardware, game, on_log=None):
        self.hardware = hardware or {}
        self.game = game
        self.on_log = on_log or (lambda m: None)
        self.tweakbook = build_tweakbook([game])
        self.current_profile = "balanced"
        self.game_proc = None
        self.backup_path = None
        self.iteration = 0
        self._ini_backups = []

    def _tune_game_ini_files(self, profile_key):
        """Procura arquivos GameUserSettings.ini (Unreal Engine) do jogo, faz backup e ajusta gráficos/FPS."""
        game_dir = self.game.get("install_dir", "")
        local_app = os.environ.get("LOCALAPPDATA", "")
        game_slug = re.sub(r"[^a-z0-9]", "", self.game.get("name", "").lower())
        candidates = []
        for root_dir in (game_dir, os.path.join(local_app, self.game.get("name", ""))):
            if not root_dir or not os.path.isdir(root_dir):
                continue
            for r, _dirs, files in os.walk(root_dir):
                for f in files:
                    if f.lower() == "gameusersettings.ini":
                        candidates.append(os.path.join(r, f))
                if len(candidates) >= 2:
                    break

        if not candidates:
            return 0

        # Valores alvo por perfil (0=Baixo, 1=Médio, 2=Alto, 3=Épico)
        if profile_key == "max_fps":
            sg = {"sg.ShadowQuality": "0", "sg.PostProcessQuality": "0", "sg.EffectsQuality": "0", "sg.ResolutionQuality": "85.000000"}
        elif profile_key == "quality_sharp":
            sg = {"sg.ShadowQuality": "2", "sg.PostProcessQuality": "2", "sg.EffectsQuality": "2", "sg.ResolutionQuality": "100.000000"}
        else:
            sg = {"sg.ShadowQuality": "1", "sg.PostProcessQuality": "1", "sg.EffectsQuality": "1", "sg.ResolutionQuality": "95.000000"}

        tuned = 0
        for ini_path in candidates:
            try:
                bak_path = ini_path + ".nitrowin.bak"
                if not os.path.exists(bak_path):
                    shutil.copy2(ini_path, bak_path)
                    self._ini_backups.append((ini_path, bak_path))
                with open(ini_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                new_content = content
                for key, val in sg.items():
                    pattern = rf"(?m)^({re.escape(key)}\s*=\s*).*$"
                    if re.search(pattern, new_content):
                        new_content = re.sub(pattern, rf"\g<1>{val}", new_content)
                if new_content != content:
                    with open(ini_path, "w", encoding="utf-8") as f:
                        f.write(new_content)
                    tuned += 1
                    self.on_log(f"[IA] Configuração interna do jogo ajustada: {os.path.basename(ini_path)}")
            except Exception:
                pass
        return tuned

    def choose_initial_profile(self):
        """A IA decide o melhor perfil inicial com base no hardware detectado."""
        ram = self.hardware.get("ram_total_gb", 16)
        gpus = " ".join(self.hardware.get("gpus", [])).lower()
        if ram <= 8:
            self.current_profile = "max_fps"
        elif any(k in gpus for k in ("rtx 40", "rtx 50", "rx 79", "rx 90")):
            self.current_profile = "quality_sharp"
        else:
            self.current_profile = "balanced"
        return self.current_profile

    def apply_profile(self, profile_key):
        """Aplica o perfil escolhido pela IA com backup automático."""
        if profile_key not in PROFILES:
            profile_key = "balanced"
        self.current_profile = profile_key
        prof = PROFILES[profile_key]
        self.iteration += 1

        if self.backup_path is None:
            self.backup_path = bk.create_windows_backup()
            bk.ensure_game_backup(self.game)
            self.on_log("[IA] Backup de segurança criado antes de alterar o sistema.")

        self.on_log(f"[IA] Aplicando perfil '{prof['title']}' para {self.game['name']}...")
        freed = ai.trim_system_ram()
        if freed > 0:
            self.on_log(f"[IA] Memória RAM liberada antes do teste: +{freed} MB.")

        applied, skipped = self.tweakbook.apply_level(prof["level"], selected_ids=prof["tweaks"])
        tuned_inis = self._tune_game_ini_files(profile_key)
        self.on_log(f"[IA] {len(applied)} otimização(ões) de Windows + {tuned_inis} arquivo(s) de configuração do jogo ajustado(s).")
        if skipped:
            self.on_log(f"[IA] {len(skipped)} ajuste(s) opcional(is) requerem Admin.")

        # Captura tela + telemetria em tempo real para a IA analisar
        from . import hardware as hw
        gpu_live = hw.get_gpu_live_stats()
        shot_path = None
        try:
            from PIL import ImageGrab
            shot_path = os.path.join(ai.AI_DIR, "last_game_screen.png")
            os.makedirs(ai.AI_DIR, exist_ok=True)
            ImageGrab.grab().save(shot_path)
        except Exception:
            shot_path = None

        vision_note = ai.analyze_screen_with_vision(shot_path, self.game.get("name", "Jogo"), on_log=self.on_log)
        decision = ai.ai_decide_optimization(
            self.hardware, self.game, telemetry=gpu_live,
            user_feedback=profile_key, on_log=self.on_log,
        )
        ai_note = f"[Motor: {decision['source']}] {decision['reason']}"
        if vision_note:
            ai_note += f"\n[Visão de Tela]: {vision_note}"
        return {
            "profile": prof,
            "applied_count": len(applied),
            "freed_mb": freed,
            "ai_note": ai_note,
            "gpu_live": gpu_live,
        }

    def launch_game(self):
        """Abre o jogo com prioridade ALTA na CPU."""
        exes = self.game.get("exes", [])
        if not exes:
            self.on_log("[IA] Executável do jogo não encontrado.")
            return False
        exe = os.path.abspath(os.path.join(self.game["install_dir"], exes[0]))
        if not os.path.exists(exe):
            self.on_log(f"[IA] Executável não existe: {exe}")
            return False
        try:
            self.game_proc = subprocess.Popen([exe], cwd=self.game["install_dir"])
            time.sleep(1.0)
            GamePriorityTweak.set_priority(self.game_proc.pid, PRIORITY_HIGH)
            self.on_log(f"[IA] Jogo aberto para teste com prioridade ALTA: {os.path.basename(exe)}")
            return True
        except Exception as e:
            self.on_log(f"[IA] Não foi possível abrir o jogo: {e}")
            return False

    def close_game(self):
        """Fecha o jogo aberto para teste, se ainda estiver em execução."""
        if self.game_proc and self.game_proc.poll() is None:
            try:
                self.game_proc.terminate()
                self.game_proc.wait(timeout=5)
                self.on_log("[IA] Jogo fechado após o teste.")
            except Exception:
                try:
                    self.game_proc.kill()
                except Exception:
                    pass
        self.game_proc = None

    def run_automated_test(self, overlay=None, stabilize_sec=6, test_sec=8):
        """Abre o jogo, exibe aviso 'NÃO TOQUE NO MOUSE', assume mouse/teclado para testar, captura tela e fecha."""
        if overlay is not None:
            overlay.show("⚠ NÃO TOQUE NO MOUSE OU TECLADO — IA TRABALHANDO...", 100)
            overlay.update(10, "Abrindo jogo com prioridade ALTA...")
        try:
            ok = self.launch_game()
            if not ok:
                return False
            self.on_log(f"[IA] NÃO TOQUE NO MOUSE! Aguardando {stabilize_sec}s para o jogo abrir...")
            for i in range(stabilize_sec):
                if overlay is not None:
                    overlay.update(15 + int((i + 1) * 25 / stabilize_sec), f"⚠ NÃO TOQUE NO MOUSE — Carregando jogo ({stabilize_sec - i}s)...")
                time.sleep(1)

            if overlay is not None:
                overlay.update(45, "⚠ NÃO TOQUE NO MOUSE — IA testando mouse, cliques e fluidez...")
            self.on_log("[IA] Assumindo mouse e teclado para testar desempenho dentro do jogo...")
            inp.simulate_gameplay(duration=test_sec, on_log=self.on_log)

            if overlay is not None:
                overlay.update(80, "⚠ NÃO TOQUE NO MOUSE — Lendo tela e telemetria...")
            try:
                from PIL import ImageGrab
                shot = os.path.join(ai.AI_DIR, "last_game_screen.png")
                os.makedirs(ai.AI_DIR, exist_ok=True)
                ImageGrab.grab().save(shot)
                self.on_log("[IA] Captura de tela do teste salva para análise.")
            except Exception:
                pass

            if overlay is not None:
                overlay.update(95, "Finalizando teste e fechando jogo...")
            self.close_game()
            self.on_log("[IA] Teste automatizado concluído! Você já pode usar o mouse.")
            return True
        finally:
            if overlay is not None:
                overlay.hide()

    def revert_all(self):
        """Reverte todas as otimizações da sessão (Windows + arquivos .ini do jogo)."""
        self.close_game()
        for ini_path, bak_path in self._ini_backups:
            try:
                if os.path.exists(bak_path):
                    shutil.copy2(bak_path, ini_path)
                    os.remove(bak_path)
            except Exception:
                pass
        self._ini_backups.clear()
        self.tweakbook.restore()
        if self.backup_path and os.path.exists(self.backup_path):
            bk.restore_windows(self.backup_path)
        self.on_log("[IA] Todas as otimizações da sessão foram revertidas para o original.")
