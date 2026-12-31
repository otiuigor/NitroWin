"""Motor de otimizações reversíveis para Windows 10 e Windows 11."""

import ctypes
import os
import re
import subprocess
import winreg

from . import registry_ops

REG_HKCU = registry_ops.REG_HKCU
REG_HKLM = registry_ops.REG_HKLM

KEY_PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
KEY_DESKTOP = r"Control Panel\Desktop"
KEY_WINDOW_METRICS = r"Control Panel\Desktop\WindowMetrics"
KEY_CONTENT_DELIVERY = r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
KEY_GAMEBAR = r"Software\Microsoft\GameBar"
KEY_GAMEDVR_STORE = r"System\GameConfigStore"
KEY_GAMEDVR_APP = r"Software\Microsoft\Windows\CurrentVersion\GameDVR"
KEY_MOUSE = r"Control Panel\Mouse"
KEY_BG_APPS = r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
KEY_APPTFLAGS_LAYERS = r"Software\Microsoft\Windows\CurrentVersion\AppCompatFlags\Layers"
KEY_HAGS = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
KEY_MMCSS_GAMES = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
KEY_MMCSS_SYS = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
KEY_PRIORITY_CTRL = r"SYSTEM\CurrentControlSet\Control\PriorityControl"
KEY_POWER_THROTTLE = r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling"
KEY_EXPLORER_ADV = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
KEY_SEARCH = r"Software\Microsoft\Windows\CurrentVersion\Search"
KEY_PRIVACY = r"Software\Microsoft\Windows\CurrentVersion\Privacy"
KEY_SIUF = r"Software\Microsoft\Siuf\Rules"

APPCOMPAT_DISABLE_FSO = "~ DISABLEDXMAXIMIZEDWINDOWEDMODE"

PRIORITY_HIGH = 0x00000080
PRIORITY_NORMAL = 0x00000020

PROCESS_SET_INFORMATION = 0x0200
PROCESS_QUERY_INFORMATION = 0x0400

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class MultiRegTweak:
    """Ajuste composto por uma ou mais chaves de registro, 100% reversível."""

    def __init__(self, tweak_id, name, category, description, impact, level,
                 entries, requires_admin=False, windows="Win 10 / 11"):
        self.id = tweak_id
        self.name = name
        self.category = category
        self.description = description
        self.impact = impact
        self.level = level
        self.entries = entries  # lista de (root, subkey, value_name, vtype, value)
        self.requires_admin = requires_admin
        self.windows = windows
        self._originals = []
        self.applied = False

    def apply(self):
        self._originals = []
        ok_any = False
        for root, key, val_name, vtype, val in self.entries:
            exists, orig = registry_ops.get_value(root, key, val_name, default=None)
            ok = registry_ops.set_value(root, key, val_name, val, vtype=vtype)
            if ok:
                self._originals.append((root, key, val_name, exists, orig, vtype))
                ok_any = True
        self.applied = ok_any
        return ok_any

    def restore(self):
        for root, key, val_name, exists, orig, vtype in self._originals:
            if exists:
                registry_ops.set_value(root, key, val_name, orig, vtype=vtype)
            else:
                registry_ops.delete_value(root, key, val_name)
        self._originals = []
        self.applied = False


class PowerPlanTweak:
    """Ativa Desempenho Máximo Absoluto (Ultimate Performance 24/7): CPU 100%, PCIe/USB sem economia, telas e PC NUNCA desligam."""

    ULTIMATE_TEMPLATE = "e9a42b02-d5df-448d-aa00-03f14749eb61"

    def __init__(self):
        self.id = "power_high_perf"
        self.name = "Energia: Desempenho Máximo Absoluto 24/7 (Telas Nunca Desligam)"
        self.category = "Energia & CPU"
        self.description = (
            "Ativa o plano Desempenho Máximo (Ultimate Performance), trava CPU em 100% sem redução de clock, "
            "desativa economia de PCIe/USB/Disco e configura o PC e as telas para NUNCA desligarem ou suspenderem."
        )
        self.impact = "Alto"
        self.level = "equilibrado"
        self.requires_admin = False
        self.windows = "Win 10 / 11"
        self._prev_guid = None
        self.applied = False

    @staticmethod
    def _run_powercfg(args):
        try:
            return subprocess.run(
                ["powercfg"] + args,
                capture_output=True, text=True, timeout=8, creationflags=_NO_WINDOW,
            )
        except Exception:
            return None

    @classmethod
    def _get_active_guid(cls):
        out = cls._run_powercfg(["/getactivescheme"])
        if out and out.stdout:
            m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", out.stdout)
            return m.group(1) if m else None
        return None

    @classmethod
    def _find_or_create_ultimate_guid(cls):
        out = cls._run_powercfg(["/list"])
        high_guid = None
        ultimate_guid = None
        if out and out.stdout:
            for line in out.stdout.splitlines():
                m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", line)
                if not m:
                    continue
                low = line.lower()
                if "desempenho máximo" in low or "ultimate performance" in low:
                    ultimate_guid = m.group(1)
                elif "alto desempenho" in low or "high performance" in low:
                    high_guid = m.group(1)
        if not ultimate_guid:
            dup = cls._run_powercfg(["-duplicatescheme", cls.ULTIMATE_TEMPLATE])
            if dup and dup.stdout:
                m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", dup.stdout)
                if m:
                    ultimate_guid = m.group(1)
        return ultimate_guid or high_guid or "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

    def apply(self):
        self._prev_guid = self._get_active_guid()
        target = self._find_or_create_ultimate_guid()
        res = self._run_powercfg(["/setactive", target])
        if not res or res.returncode != 0:
            return False

        # Telas, suspensão, hibernação e discos: NUNCA desligar (0 = nunca)
        for setting in (
            ["/change", "monitor-timeout-ac", "0"],
            ["/change", "monitor-timeout-dc", "0"],
            ["/change", "standby-timeout-ac", "0"],
            ["/change", "standby-timeout-dc", "0"],
            ["/change", "hibernate-timeout-ac", "0"],
            ["/change", "hibernate-timeout-dc", "0"],
            ["/change", "disk-timeout-ac", "0"],
            ["/change", "disk-timeout-dc", "0"],
            # CPU 100% mínimo e máximo
            ["/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMIN", "100"],
            ["/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX", "100"],
            # PCI Express Link State Power Management: Desligado (máximo para GPU/NVMe)
            ["/setacvalueindex", "SCHEME_CURRENT", "SUB_PCIEXPRESS", "ASPM", "0"],
            # Suspensão seletiva de USB: Desativada
            ["/setacvalueindex", "SCHEME_CURRENT", "2a737441-1930-4402-8d77-b2bebba308a3",
             "48e6b7a6-50f5-4782-a5d4-53bb8f07e226", "0"],
            ["/setactive", "SCHEME_CURRENT"],
        ):
            self._run_powercfg(setting)

        # Garante via API do Windows que tela e sistema permaneçam sempre acordados
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)
        except Exception:
            pass

        self.applied = True
        return True

    def restore(self):
        if self._prev_guid:
            self._run_powercfg(["/setactive", self._prev_guid])
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        except Exception:
            pass
        self.applied = False


class GameTweak:
    """Desativa Otimizações de Tela Cheia (FSO) para os executáveis do jogo."""

    def __init__(self, game):
        self.game = game
        self.exes = game.get("exes", [])
        self.applied = False

    def _exe_abs(self, exe):
        base = os.path.abspath(self.game["install_dir"])
        return os.path.abspath(os.path.join(base, exe))

    def apply(self):
        changed = False
        base = os.path.abspath(self.game["install_dir"])
        for exe in self.exes:
            full = self._exe_abs(exe)
            if not full.startswith(base):
                continue
            ok = registry_ops.set_value(
                REG_HKCU, KEY_APPTFLAGS_LAYERS, full, APPCOMPAT_DISABLE_FSO,
                vtype=winreg.REG_SZ,
            )
            if ok:
                self.applied = True
                changed = True
        return changed

    def restore(self):
        for exe in self.exes:
            full = self._exe_abs(exe)
            registry_ops.delete_value(REG_HKCU, KEY_APPTFLAGS_LAYERS, full)
        self.applied = False


class GamePriorityTweak:
    """Eleva a prioridade de CPU do jogo em execução para Alta."""

    def __init__(self, game):
        self.game = game
        self.pids = set()

    @staticmethod
    def _get_pids(exe_name):
        try:
            out = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5, creationflags=_NO_WINDOW,
            )
            pids = set()
            for line in out.stdout.splitlines():
                parts = [p.strip('" ') for p in line.strip().split(",")]
                if len(parts) >= 2 and parts[1].isdigit():
                    pids.add(int(parts[1]))
            return pids
        except Exception:
            return set()

    @staticmethod
    def set_priority(pid, priority):
        try:
            handle = ctypes.windll.kernel32.OpenProcess(
                PROCESS_SET_INFORMATION | PROCESS_QUERY_INFORMATION, False, pid
            )
            if not handle:
                return False
            try:
                return bool(ctypes.windll.kernel32.SetPriorityClass(handle, priority))
            finally:
                ctypes.windll.kernel32.CloseHandle(handle)
        except Exception:
            return False

    def apply(self):
        changed = False
        for exe in self.game.get("exes", []):
            name = os.path.basename(exe)
            for pid in self._get_pids(name):
                if self.set_priority(pid, PRIORITY_HIGH):
                    self.pids.add(pid)
                    changed = True
        return changed

    def restore(self):
        for pid in self.pids:
            self.set_priority(pid, PRIORITY_NORMAL)
        self.pids.clear()


def get_system_tweaks():
    """Retorna o catálogo completo de otimizações do Windows 10 e 11."""
    return [
        # --- LEVE ---
        MultiRegTweak(
            tweak_id="disable_transparency",
            name="Desativar transparência (Acrylic / Mica)",
            category="Visual & Interface",
            description="Remove efeitos de transparência da barra de tarefas e janelas, reduzindo o uso da GPU pelo compositor do Windows (DWM).",
            impact="Médio",
            level="leve",
            entries=[
                (REG_HKCU, KEY_PERSONALIZE, "EnableTransparency", winreg.REG_DWORD, 0),
            ],
        ),
        MultiRegTweak(
            tweak_id="fast_menus",
            name="Acelerar menus e reduzir animações de janelas",
            category="Visual & Interface",
            description="Reduz o atraso de abertura de menus para 20ms e desativa animações lentas ao minimizar/maximizar janelas.",
            impact="Médio",
            level="leve",
            entries=[
                (REG_HKCU, KEY_DESKTOP, "MenuShowDelay", winreg.REG_SZ, "20"),
                (REG_HKCU, KEY_WINDOW_METRICS, "MinAnimate", winreg.REG_SZ, "0"),
            ],
        ),
        MultiRegTweak(
            tweak_id="disable_tips_ads",
            name="Desativar dicas, sugestões e anúncios do Windows",
            category="Privacidade & Fluidez",
            description="Desliga sugestões no Menu Iniciar e notificações promocionais que consomem recursos em segundo plano.",
            impact="Baixo",
            level="leve",
            entries=[
                (REG_HKCU, KEY_CONTENT_DELIVERY, "SubscribedContent-338389Enabled", winreg.REG_DWORD, 0),
                (REG_HKCU, KEY_CONTENT_DELIVERY, "SystemPaneSuggestionsEnabled", winreg.REG_DWORD, 0),
                (REG_HKCU, KEY_CONTENT_DELIVERY, "SoftLandingEnabled", winreg.REG_DWORD, 0),
            ],
        ),
        MultiRegTweak(
            tweak_id="enable_game_mode",
            name="Ativar Modo de Jogo do Windows (Game Mode)",
            category="Jogos & Latência",
            description="Prioriza CPU e GPU para jogos em tela cheia e pausa atualizações do Windows Update durante a partida.",
            impact="Alto",
            level="leve",
            entries=[
                (REG_HKCU, KEY_GAMEBAR, "AutoGameModeEnabled", winreg.REG_DWORD, 1),
            ],
        ),
        # --- EQUILIBRADO ---
        MultiRegTweak(
            tweak_id="disable_gamedvr",
            name="Desativar gravação em segundo plano (Xbox Game DVR)",
            category="Jogos & Latência",
            description="Impede o Windows de gravar continuamente a tela em segundo plano, eliminando quedas de FPS e micro-travamentos.",
            impact="Alto",
            level="equilibrado",
            entries=[
                (REG_HKCU, KEY_GAMEDVR_STORE, "GameDVR_Enabled", winreg.REG_DWORD, 0),
                (REG_HKCU, KEY_GAMEDVR_APP, "AppCaptureEnabled", winreg.REG_DWORD, 0),
            ],
        ),
        MultiRegTweak(
            tweak_id="disable_bg_apps",
            name="Desativar aplicativos UWP em segundo plano",
            category="Memória & CPU",
            description="Impede que aplicativos da Microsoft Store fiquem rodando ocultos consumindo RAM e ciclos de CPU.",
            impact="Médio",
            level="equilibrado",
            entries=[
                (REG_HKCU, KEY_BG_APPS, "GlobalUserDisabled", winreg.REG_DWORD, 1),
            ],
        ),
        PowerPlanTweak(),
        # --- AVANÇADO ---
        MultiRegTweak(
            tweak_id="mouse_raw",
            name="Desativar aceleração do mouse (Mira 1:1)",
            category="Jogos & Latência",
            description="Remove o aprimoramento de precisão do ponteiro do Windows para movimentos consistentes em jogos competitivos.",
            impact="Médio",
            level="avancado",
            entries=[
                (REG_HKCU, KEY_MOUSE, "MouseSpeed", winreg.REG_SZ, "0"),
                (REG_HKCU, KEY_MOUSE, "MouseThreshold1", winreg.REG_SZ, "0"),
                (REG_HKCU, KEY_MOUSE, "MouseThreshold2", winreg.REG_SZ, "0"),
            ],
        ),
        MultiRegTweak(
            tweak_id="mmcss_games",
            name="Prioridade máxima de CPU/GPU para Jogos (MMCSS)",
            category="Jogos & Latência",
            description="Ajusta o agendador multimídia do Windows (MMCSS) para dar prioridade máxima de GPU e CPU aos processos de jogos.",
            impact="Alto",
            level="avancado",
            requires_admin=True,
            entries=[
                (REG_HKLM, KEY_MMCSS_GAMES, "GPU Priority", winreg.REG_DWORD, 8),
                (REG_HKLM, KEY_MMCSS_GAMES, "Priority", winreg.REG_DWORD, 6),
                (REG_HKLM, KEY_MMCSS_GAMES, "Scheduling Category", winreg.REG_SZ, "High"),
            ],
        ),
        MultiRegTweak(
            tweak_id="network_throttling",
            name="Remover limitação de rede multimídia (Menor Ping)",
            category="Rede & Online",
            description="Desativa o Network Throttling Index do Windows para reduzir jitter e melhorar a estabilidade de pacotes em jogos online.",
            impact="Médio",
            level="avancado",
            requires_admin=True,
            entries=[
                (REG_HKLM, KEY_MMCSS_SYS, "NetworkThrottlingIndex", winreg.REG_DWORD, 0xFFFFFFFF),
            ],
        ),
        MultiRegTweak(
            tweak_id="enable_hags",
            name="Agendamento de GPU Acelerado por Hardware (HAGS)",
            category="GPU & Gráficos",
            description="Permite que a própria placa de vídeo gerencie sua fila de memória, reduzindo latência em GPUs modernas (requer reinício).",
            impact="Alto",
            level="avancado",
            requires_admin=True,
            windows="Win 10 2004+ / Win 11",
            entries=[
                (REG_HKLM, KEY_HAGS, "HwSchMode", winreg.REG_DWORD, 2),
            ],
        ),
        MultiRegTweak(
            tweak_id="disable_widgets",
            name="Desativar Widgets e WebView2 da Barra de Tarefas",
            category="Memória & RAM",
            description="Remove o painel de Widgets do Windows 11 que mantém processos WebView2 consumindo 200 a 400 MB de RAM em segundo plano.",
            impact="Alto",
            level="leve",
            windows="Windows 11",
            entries=[
                (REG_HKCU, KEY_EXPLORER_ADV, "TaskbarDa", winreg.REG_DWORD, 0),
            ],
        ),
        MultiRegTweak(
            tweak_id="disable_bing_search",
            name="Desativar pesquisa Bing/Web no Menu Iniciar",
            category="Privacidade & Fluidez",
            description="Faz o Menu Iniciar pesquisar apenas arquivos e apps locais, ficando instantâneo e sem consumir CPU/rede.",
            impact="Médio",
            level="leve",
            entries=[
                (REG_HKCU, KEY_SEARCH, "BingSearchEnabled", winreg.REG_DWORD, 0),
            ],
        ),
        MultiRegTweak(
            tweak_id="disable_telemetry_ui",
            name="Desativar experiências personalizadas e feedback",
            category="Privacidade & Fluidez",
            description="Reduz coleta de dados de diagnóstico e avisos de feedback do Windows que rodam em segundo plano.",
            impact="Baixo",
            level="equilibrado",
            entries=[
                (REG_HKCU, KEY_PRIVACY, "TailoredExperiencesWithDiagnosticDataEnabled", winreg.REG_DWORD, 0),
                (REG_HKCU, KEY_SIUF, "NumberOfSIUFInPeriod", winreg.REG_DWORD, 0),
            ],
        ),
        MultiRegTweak(
            tweak_id="win32_priority_sep",
            name="Prioridade de CPU para janela ativa (Win32PrioritySeparation)",
            category="Jogos & Latência",
            description="Configura o agendador do Windows (valor 38 / 0x26) para dar resposta mais rápida e estável ao jogo em primeiro plano, reduzindo micro-stuttering.",
            impact="Alto",
            level="avancado",
            requires_admin=True,
            entries=[
                (REG_HKLM, KEY_PRIORITY_CTRL, "Win32PrioritySeparation", winreg.REG_DWORD, 38),
            ],
        ),
        MultiRegTweak(
            tweak_id="disable_power_throttling",
            name="Desativar Power Throttling do Windows",
            category="Energia & CPU",
            description="Impede o Windows 10/11 de reduzir o clock e a energia de processos ativos para economizar bateria, mantendo FPS estáveis.",
            impact="Alto",
            level="avancado",
            requires_admin=True,
            entries=[
                (REG_HKLM, KEY_POWER_THROTTLE, "PowerThrottlingOff", winreg.REG_DWORD, 1),
            ],
        ),
    ]


def build_tweakbook(games):
    sys_tweaks = get_system_tweaks()
    game_tweaks = [GameTweak(g) for g in games]
    priority_tweaks = [GamePriorityTweak(g) for g in games]

    leve = [t for t in sys_tweaks if t.level == "leve"]
    equilibrado = [t for t in sys_tweaks if t.level in ("leve", "equilibrado")] + list(game_tweaks)
    avancado = list(sys_tweaks) + list(game_tweaks) + list(priority_tweaks)

    book = TweakBook()
    book.system_tweaks = sys_tweaks
    book.levels = {
        "leve": leve,
        "equilibrado": equilibrado,
        "avancado": avancado,
    }
    book.game_tweaks = game_tweaks
    book.priority_tweaks = priority_tweaks
    return book


class TweakBook:
    def __init__(self):
        self.system_tweaks = []
        self.levels = {}
        self.game_tweaks = []
        self.priority_tweaks = []

    def apply_level(self, level, selected_ids=None):
        if level not in self.levels:
            raise ValueError(f"Nível desconhecido: {level}")
        applied = []
        skipped = []
        items = self.levels[level]
        for t in items:
            tid = getattr(t, "id", None)
            if selected_ids is not None and tid is not None and tid not in selected_ids:
                continue
            ok = t.apply()
            name = getattr(t, "name", t.__class__.__name__)
            if ok:
                applied.append(name)
            else:
                skipped.append(name)
        return applied, skipped

    def restore(self):
        for t in self.system_tweaks:
            if t.applied:
                t.restore()
        for gt in self.game_tweaks:
            gt.restore()
        for pt in self.priority_tweaks:
            pt.restore()
