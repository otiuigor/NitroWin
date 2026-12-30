"""Motor comercial de Otimização Automatizada de Jogos por IA com ciclo de teste e feedback."""

import os
import subprocess
import time

from . import ai_advisor as ai
from . import backup as bk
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
        self.on_log(f"[IA] {len(applied)} otimização(ões) aplicada(s).")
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

    def revert_all(self):
        """Reverte todas as otimizações da sessão."""
        self.close_game()
        self.tweakbook.restore()
        if self.backup_path and os.path.exists(self.backup_path):
            bk.restore_windows(self.backup_path)
        self.on_log("[IA] Todas as otimizações da sessão foram revertidas para o original.")
