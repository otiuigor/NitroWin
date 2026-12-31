"""NitroWin - Otimizador Moderno para Windows 10 e 11 com Assistente IA."""

import ctypes
import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog

import customtkinter as ctk
from PIL import Image

from winopt import __version__ as APP_VERSION
from winopt import hardware as hw
from winopt import games as gm
from winopt.tweaks import build_tweakbook, get_system_tweaks
from winopt import backup as bk
from winopt.websearch import search
from winopt import ai_advisor as ai
from winopt import game_opt
from winopt import overlay as ov_mod
from winopt import tray as tray_mod

# Paleta Obsidian Black & Crimson Red (Força & Inteligência)
C_BG = "#08080a"
C_SIDEBAR = "#0e0a0c"
C_CARD = "#151013"
C_CARD_ALT = "#24161b"
C_BORDER = "#3f1c24"
C_TEXT = "#f8fafc"
C_MUTED = "#a1949a"
C_ACCENT = "#ef4444"       # Crimson Red
C_ACCENT_H = "#dc2626"
C_GREEN = "#22c55e"        # Emerald Active
C_GREEN_H = "#16a34a"
C_AMBER = "#f59e0b"
C_RED = "#b91c1c"
C_RED_H = "#991b1b"
C_PURPLE = "#dc2626"


def _asset_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


class NitroWinApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title(f"NitroWin v{APP_VERSION} — Otimizador Windows 10 & 11")
        self.geometry("1180x760")
        self.minsize(1020, 680)
        self.configure(fg_color=C_BG)
        try:
            ico = _asset_path("icon.ico")
            if os.path.exists(ico):
                self.iconbitmap(ico)
        except Exception:
            pass

        # Estado
        self.hardware_info = None
        self.games = []
        self.selected_game_idx = None
        self.tweakbook = None
        self.tweak_vars = {}
        self.win_backup_path = None
        self.orphan_files = []
        self.assistant_running = False
        self.log_visible = False

        # Serviços
        self.assistant = ai.RealtimeAssistant(
            on_log=self._thread_log,
            on_status=self._thread_assistant_status,
        )
        self.overlay = ov_mod.OptimizationOverlay(self)
        self.tray = tray_mod.SystemTray(f"NitroWin v{APP_VERSION} — clique para abrir")
        self.tray.on_restore = lambda: self.after(0, self._restore_window)
        self.tray.on_quit = lambda: self.after(0, self.quit_app)
        self.tray.start()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Layout principal
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

        self.show_page("overview")
        self._refresh_ai_status()
        self.bind("<Control-Shift-Z>", lambda _e: self.action_revert())
        self.bind("<F9>", lambda _e: self.action_revert())
        self.after(200, self._start_initial_scan)
        self.after(2500, self._poll_live_ram)

    # =========================================================================
    # SIDEBAR & NAVEGAÇÃO
    # =========================================================================
    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=235, corner_radius=0, fg_color=C_SIDEBAR)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)

        # Logo com Emblema do Dragão
        logo_box = ctk.CTkFrame(sb, fg_color="transparent")
        logo_box.pack(fill="x", padx=18, pady=(20, 6))
        try:
            ico_png = _asset_path(os.path.join("assets", "dragon_icon.png"))
            if os.path.exists(ico_png):
                self._logo_img = ctk.CTkImage(Image.open(ico_png), size=(38, 38))
                ctk.CTkLabel(logo_box, text="", image=self._logo_img).pack(side="left", padx=(0, 10))
        except Exception:
            pass
        ctk.CTkLabel(
            logo_box, text="NITRO", font=ctk.CTkFont("Segoe UI", 22, "bold"),
            text_color=C_TEXT,
        ).pack(side="left")
        ctk.CTkLabel(
            logo_box, text="WIN", font=ctk.CTkFont("Segoe UI", 22, "bold"),
            text_color=C_ACCENT,
        ).pack(side="left", padx=(3, 0))

        self.os_badge = ctk.CTkLabel(
            sb, text="Detectando Windows...", font=ctk.CTkFont("Segoe UI", 12),
            text_color=C_MUTED, anchor="w",
        )
        self.os_badge.pack(fill="x", padx=20, pady=(0, 18))

        # Botões de navegação
        self.nav_buttons = {}
        nav_items = [
            ("overview", "  Visão Geral"),
            ("windows", "  Otimizar Windows"),
            ("games", "  Jogos & Turbo"),
            ("ai", "  Assistente IA & Limpeza"),
        ]
        for key, label in nav_items:
            btn = ctk.CTkButton(
                sb, text=label, anchor="w", height=42, corner_radius=10,
                font=ctk.CTkFont("Segoe UI", 14, "bold"),
                fg_color="transparent", hover_color=C_CARD_ALT, text_color=C_MUTED,
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(fill="x", padx=14, pady=4)
            self.nav_buttons[key] = btn

        # Espaçador
        ctk.CTkFrame(sb, fg_color="transparent").pack(fill="both", expand=True)

        # Card de status do Assistente IA na sidebar
        ai_box = ctk.CTkFrame(sb, fg_color=C_CARD, corner_radius=12, border_width=1, border_color=C_BORDER)
        ai_box.pack(fill="x", padx=14, pady=(0, 12))
        ctk.CTkLabel(
            ai_box, text="ASSISTENTE IA", font=ctk.CTkFont("Segoe UI", 11, "bold"),
            text_color=C_MUTED,
        ).pack(anchor="w", padx=12, pady=(10, 2))
        self.sb_ai_status = ctk.CTkLabel(
            ai_box, text="Desligado", font=ctk.CTkFont("Segoe UI", 13, "bold"),
            text_color=C_MUTED,
        )
        self.sb_ai_status.pack(anchor="w", padx=12, pady=(0, 8))
        self.sb_ai_btn = ctk.CTkButton(
            ai_box, text="Ativar Monitoramento", height=32, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_ACCENT, hover_color=C_ACCENT_H, text_color="#041016",
            command=self.toggle_assistant,
        )
        self.sb_ai_btn.pack(fill="x", padx=10, pady=(0, 10))

        # Botão sair
        ctk.CTkButton(
            sb, text="Encerrar NitroWin", height=34, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12),
            fg_color="transparent", hover_color="#2a1620", text_color=C_MUTED,
            command=self.quit_app,
        ).pack(fill="x", padx=14, pady=(0, 14))

    def _build_main_area(self):
        self.main_wrap = ctk.CTkFrame(self, fg_color=C_BG, corner_radius=0)
        self.main_wrap.grid(row=0, column=1, sticky="nsew")
        self.main_wrap.grid_rowconfigure(0, weight=1)
        self.main_wrap.grid_columnconfigure(0, weight=1)

        self.page_container = ctk.CTkFrame(self.main_wrap, fg_color=C_BG, corner_radius=0)
        self.page_container.grid(row=0, column=0, sticky="nsew", padx=24, pady=(20, 8))

        self.pages = {}
        self._build_page_overview()
        self._build_page_windows()
        self._build_page_games()
        self._build_page_ai()

        # Barra de progresso (oculta quando ocioso)
        self.busy_bar = ctk.CTkProgressBar(self.main_wrap, mode="indeterminate", height=4, progress_color=C_ACCENT)

        # Rodapé de atividade + log expansível
        footer = ctk.CTkFrame(self.main_wrap, fg_color=C_SIDEBAR, height=40, corner_radius=0)
        footer.grid(row=2, column=0, sticky="ew")
        self.log_toggle_btn = ctk.CTkButton(
            footer, text="Atividade ▴", width=110, height=28, corner_radius=6,
            fg_color=C_CARD, hover_color=C_CARD_ALT, text_color=C_TEXT,
            font=ctk.CTkFont("Segoe UI", 12, "bold"), command=self._toggle_log,
        )
        self.log_toggle_btn.pack(side="left", padx=14, pady=6)
        self.last_log_lbl = ctk.CTkLabel(
            footer, text="Pronto. Todas as otimizações são 100% reversíveis.",
            font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED, anchor="w",
        )
        self.last_log_lbl.pack(side="left", fill="x", expand=True, padx=(4, 10))
        ctk.CTkButton(
            footer, text="Manual / Ajuda (?)", width=135, height=28, corner_radius=6,
            fg_color=C_CARD_ALT, hover_color=C_ACCENT_H, text_color=C_TEXT,
            font=ctk.CTkFont("Segoe UI", 12, "bold"), command=self.show_manual,
        ).pack(side="right", padx=14, pady=6)

        self.log_box = ctk.CTkTextbox(
            self.main_wrap, height=130, fg_color="#070a10", text_color="#cbd5e1",
            font=ctk.CTkFont("Consolas", 12), corner_radius=0,
        )

    def show_page(self, key):
        for k, frame in self.pages.items():
            frame.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=C_CARD_ALT, text_color=C_ACCENT)
            else:
                btn.configure(fg_color="transparent", text_color=C_MUTED)

    def _toggle_log(self):
        if self.log_visible:
            self.log_box.grid_forget()
            self.log_toggle_btn.configure(text="Atividade ▴")
            self.log_visible = False
        else:
            self.log_box.grid(row=1, column=0, sticky="ew")
            self.log_toggle_btn.configure(text="Atividade ▾")
            self.log_visible = True

    def log(self, msg):
        if not msg:
            return
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        first = msg.splitlines()[0][:110]
        self.last_log_lbl.configure(text=first)

    def _thread_log(self, msg):
        self.after(0, lambda m=msg: self.log(m))

    def _set_busy(self, busy):
        if busy:
            self.busy_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 4))
            self.busy_bar.start()
        else:
            self.busy_bar.stop()
            self.busy_bar.grid_forget()

    def _run_async(self, func):
        def worker():
            self.after(0, lambda: self._set_busy(True))
            try:
                func()
            finally:
                self.after(0, lambda: self._set_busy(False))
        threading.Thread(target=worker, daemon=True).start()

    # =========================================================================
    # PÁGINA 1: VISÃO GERAL
    # =========================================================================
    def _build_page_overview(self):
        p = ctk.CTkScrollableFrame(self.page_container, fg_color="transparent")
        self.pages["overview"] = p

        # Banner Hero do Dragão (Força & Inteligência)
        hero = ctk.CTkFrame(p, fg_color="#0c0809", corner_radius=14, border_width=1, border_color=C_BORDER, height=175)
        hero.pack(fill="x", pady=(0, 16))
        hero.pack_propagate(False)
        try:
            bg_png = _asset_path(os.path.join("assets", "dragon_bg.png"))
            if os.path.exists(bg_png):
                raw_bg = Image.open(bg_png)
                w_img, h_img = raw_bg.size
                crop_h = int(w_img * 0.24)
                top_y = max(0, (h_img - crop_h) // 2)
                cropped = raw_bg.crop((0, top_y, w_img, top_y + crop_h))
                self._hero_img = ctk.CTkImage(cropped, size=(900, 175))
                bg_lbl = ctk.CTkLabel(hero, text="", image=self._hero_img)
                bg_lbl.place(relx=1.0, rely=0.5, anchor="e")
        except Exception:
            pass
        ctk.CTkLabel(
            hero, text="NITROWIN  //  FORÇA & INTELIGÊNCIA",
            font=ctk.CTkFont("Segoe UI", 11, "bold"), text_color=C_ACCENT, fg_color="transparent",
        ).place(x=24, y=28)
        ctk.CTkLabel(
            hero, text="Central de Desempenho",
            font=ctk.CTkFont("Segoe UI", 28, "bold"), text_color=C_TEXT, fg_color="transparent",
        ).place(x=24, y=52)
        ctk.CTkLabel(
            hero, text="Otimização completa para Windows 10 & 11 com IA ativa, prioridade para jogos e reversão em 1 clique.",
            font=ctk.CTkFont("Segoe UI", 12), text_color="#d6cfd2", fg_color="transparent",
        ).place(x=24, y=96)
        ctk.CTkLabel(
            hero, text=f"Versão {APP_VERSION}  •  100% Reversível (F9)",
            font=ctk.CTkFont("Consolas", 11), text_color=C_MUTED, fg_color="transparent",
        ).place(x=24, y=132)

        # Grid de 3 cards de hardware
        cards = ctk.CTkFrame(p, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 14))
        for i in range(3):
            cards.grid_columnconfigure(i, weight=1, uniform="hw")

        # Card CPU
        c_cpu = self._make_card(cards)
        c_cpu.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(c_cpu, text="PROCESSADOR", font=ctk.CTkFont("Segoe UI", 11, "bold"), text_color=C_MUTED).pack(anchor="w", padx=16, pady=(14, 4))
        self.ov_cpu_name = ctk.CTkLabel(c_cpu, text="Escaneando...", font=ctk.CTkFont("Segoe UI", 14, "bold"), text_color=C_TEXT, wraplength=240, justify="left")
        self.ov_cpu_name.pack(anchor="w", padx=16)
        self.ov_cpu_sub = ctk.CTkLabel(c_cpu, text="—", font=ctk.CTkFont("Segoe UI", 12), text_color=C_ACCENT)
        self.ov_cpu_sub.pack(anchor="w", padx=16, pady=(2, 14))

        # Card RAM (ao vivo)
        c_ram = self._make_card(cards)
        c_ram.grid(row=0, column=1, sticky="nsew", padx=5)
        ctk.CTkLabel(c_ram, text="MEMÓRIA RAM (AO VIVO)", font=ctk.CTkFont("Segoe UI", 11, "bold"), text_color=C_MUTED).pack(anchor="w", padx=16, pady=(14, 4))
        self.ov_ram_val = ctk.CTkLabel(c_ram, text="—", font=ctk.CTkFont("Segoe UI", 14, "bold"), text_color=C_TEXT)
        self.ov_ram_val.pack(anchor="w", padx=16)
        self.ov_ram_bar = ctk.CTkProgressBar(c_ram, height=8, progress_color=C_GREEN)
        self.ov_ram_bar.set(0)
        self.ov_ram_bar.pack(fill="x", padx=16, pady=(8, 4))
        self.ov_ram_sub = ctk.CTkLabel(c_ram, text="Monitoramento ativo", font=ctk.CTkFont("Segoe UI", 11), text_color=C_MUTED)
        self.ov_ram_sub.pack(anchor="w", padx=16, pady=(0, 12))

        # Card GPU
        c_gpu = self._make_card(cards)
        c_gpu.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        ctk.CTkLabel(c_gpu, text="PLACA DE VÍDEO", font=ctk.CTkFont("Segoe UI", 11, "bold"), text_color=C_MUTED).pack(anchor="w", padx=16, pady=(14, 4))
        self.ov_gpu_name = ctk.CTkLabel(c_gpu, text="Escaneando...", font=ctk.CTkFont("Segoe UI", 14, "bold"), text_color=C_TEXT, wraplength=240, justify="left")
        self.ov_gpu_name.pack(anchor="w", padx=16)
        self.ov_os_sub = ctk.CTkLabel(c_gpu, text="—", font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED)
        self.ov_os_sub.pack(anchor="w", padx=16, pady=(2, 14))

        # Card Ações Rápidas
        quick = self._make_card(p)
        quick.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            quick, text="Ações Rápidas", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT,
        ).pack(anchor="w", padx=18, pady=(14, 4))
        ctk.CTkLabel(
            quick,
            text="Use os atalhos abaixo para liberar memória agora ou abrir a lista completa de ajustes do Windows 10/11.",
            font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED,
        ).pack(anchor="w", padx=18, pady=(0, 12))

        qbtns = ctk.CTkFrame(quick, fg_color="transparent")
        qbtns.pack(fill="x", padx=18, pady=(0, 16))
        ctk.CTkButton(
            qbtns, text="Liberar RAM Agora", height=40, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_GREEN, hover_color=C_GREEN_H, text_color="#04120d",
            command=self.action_trim_ram_now,
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            qbtns, text="Otimizar Windows 10/11", height=40, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_ACCENT, hover_color=C_ACCENT_H, text_color="#041016",
            command=lambda: self.show_page("windows"),
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            qbtns, text="Reescanear Hardware", height=40, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_CARD_ALT, hover_color=C_BORDER, text_color=C_TEXT,
            command=lambda: self._run_async(self._scan_hardware_worker),
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            qbtns, text="Reverter Tudo (F9)", height=40, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_RED, hover_color=C_RED_H, text_color="#ffffff",
            command=self.action_revert,
        ).pack(side="left")

        # Card Explicativo (Como o NitroWin funciona)
        info = self._make_card(p)
        info.pack(fill="x")
        ctk.CTkLabel(
            info, text="Como o NitroWin melhora seu PC", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT,
        ).pack(anchor="w", padx=18, pady=(14, 8))
        tips = [
            ("1. Otimização Completa do Windows 10 e 11",
             "Ajusta transparências, animações, Modo de Jogo, Game DVR, plano de energia, MMCSS e HAGS — tudo documentado e 100% reversível."),
            ("2. Assistente IA Ativo em Segundo Plano",
             "Quando ligado, monitora continuamente a RAM e detecta quando um jogo abre, elevando a prioridade da CPU e descarregando memória de apps ociosos."),
            ("3. Backup Seguro e Instantâneo",
             "Antes de alterar qualquer chave do sistema, o NitroWin salva o estado anterior para você poder reverter com um clique."),
        ]
        for title, desc in tips:
            ctk.CTkLabel(info, text=title, font=ctk.CTkFont("Segoe UI", 13, "bold"), text_color=C_ACCENT).pack(anchor="w", padx=18, pady=(4, 0))
            ctk.CTkLabel(info, text=desc, font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED, wraplength=820, justify="left").pack(anchor="w", padx=18, pady=(0, 6))
        ctk.CTkFrame(info, height=8, fg_color="transparent").pack()

    # =========================================================================
    # PÁGINA 2: OTIMIZAR WINDOWS 10 & 11
    # =========================================================================
    def _build_page_windows(self):
        p = ctk.CTkFrame(self.page_container, fg_color="transparent")
        self.pages["windows"] = p

        # Cabeçalho + Botões de Ação
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))
        left = ctk.CTkFrame(top, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(left, text="Otimização do Windows 10 & 11", font=ctk.CTkFont("Segoe UI", 24, "bold"), text_color=C_TEXT).pack(anchor="w")
        ctk.CTkLabel(left, text="Escolha um perfil pronto ou marque exatamente quais ajustes deseja aplicar.", font=ctk.CTkFont("Segoe UI", 13), text_color=C_MUTED).pack(anchor="w")

        right = ctk.CTkFrame(top, fg_color="transparent")
        right.pack(side="right")
        ctk.CTkButton(
            right, text="Aplicar Selecionados", height=38, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_GREEN, hover_color=C_GREEN_H, text_color="#04120d",
            command=self.action_apply_windows,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            right, text="Reverter Tudo", height=38, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_RED, hover_color=C_RED_H, text_color="#ffffff",
            command=self.action_revert,
        ).pack(side="left")

        # Seletor de Perfis
        prof_card = self._make_card(p)
        prof_card.pack(fill="x", pady=(0, 12))
        self.level_var = ctk.StringVar(value="equilibrado")
        seg_row = ctk.CTkFrame(prof_card, fg_color="transparent")
        seg_row.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(seg_row, text="Perfil rápido:", font=ctk.CTkFont("Segoe UI", 13, "bold"), text_color=C_TEXT).pack(side="left", padx=(0, 12))
        self.profile_seg = ctk.CTkSegmentedButton(
            seg_row,
            values=["Leve", "Equilibrado (Gamer)", "Avançado (Máximo)"],
            command=self._on_profile_change,
            selected_color=C_ACCENT, selected_hover_color=C_ACCENT_H,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
        )
        self.profile_seg.set("Equilibrado (Gamer)")
        self.profile_seg.pack(side="left")
        self.profile_desc = ctk.CTkLabel(
            seg_row, text="Ideal para jogos: ativa Modo de Jogo, desativa Game DVR e ativa Alto Desempenho.",
            font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED,
        )
        self.profile_desc.pack(side="left", padx=14)

        # Lista rolável de otimizações com explicações individuais
        scroll = ctk.CTkScrollableFrame(p, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        self.all_tweaks = get_system_tweaks()
        self.tweak_vars = {}
        for tw in self.all_tweaks:
            row = self._make_card(scroll)
            row.pack(fill="x", pady=5)

            var = ctk.BooleanVar(value=(tw.level in ("leve", "equilibrado")))
            self.tweak_vars[tw.id] = var

            head = ctk.CTkFrame(row, fg_color="transparent")
            head.pack(fill="x", padx=14, pady=(10, 2))

            sw = ctk.CTkSwitch(
                head, text=tw.name, variable=var,
                font=ctk.CTkFont("Segoe UI", 14, "bold"), text_color=C_TEXT,
                progress_color=C_ACCENT,
            )
            sw.pack(side="left")

            # Badges
            imp_color = C_GREEN if tw.impact == "Alto" else C_AMBER if tw.impact == "Médio" else C_MUTED
            ctk.CTkLabel(
                head, text=f"Impacto: {tw.impact}", font=ctk.CTkFont("Segoe UI", 11, "bold"),
                text_color=imp_color, fg_color=C_CARD_ALT, corner_radius=6, padx=8, pady=2,
            ).pack(side="right", padx=(6, 0))
            ctk.CTkLabel(
                head, text=tw.category, font=ctk.CTkFont("Segoe UI", 11),
                text_color=C_MUTED, fg_color=C_CARD_ALT, corner_radius=6, padx=8, pady=2,
            ).pack(side="right", padx=(6, 0))
            if tw.requires_admin:
                ctk.CTkLabel(
                    head, text="Requer Admin", font=ctk.CTkFont("Segoe UI", 11, "bold"),
                    text_color=C_AMBER, fg_color="#2d2212", corner_radius=6, padx=8, pady=2,
                ).pack(side="right")

            ctk.CTkLabel(
                row, text=tw.description, font=ctk.CTkFont("Segoe UI", 12),
                text_color=C_MUTED, justify="left", wraplength=800,
            ).pack(anchor="w", padx=56, pady=(0, 10))

    def _on_profile_change(self, choice):
        if choice == "Leve":
            lvl = "leve"
            desc = "Ajustes visuais e de privacidade leves, sem mexer em energia ou drivers."
            allowed = ("leve",)
        elif choice.startswith("Equilibrado"):
            lvl = "equilibrado"
            desc = "Ideal para jogos: ativa Modo de Jogo, desativa Game DVR e ativa Alto Desempenho."
            allowed = ("leve", "equilibrado")
        else:
            lvl = "avancado"
            desc = "Desempenho máximo: inclui MMCSS, rede sem throttling, HAGS e mira 1:1."
            allowed = ("leve", "equilibrado", "avancado")
        self.level_var.set(lvl)
        self.profile_desc.configure(text=desc)
        for tw in self.all_tweaks:
            self.tweak_vars[tw.id].set(tw.level in allowed)

    # =========================================================================
    # PÁGINA 3: JOGOS & TURBO
    # =========================================================================
    def _build_page_games(self):
        p = ctk.CTkFrame(self.page_container, fg_color="transparent")
        self.pages["games"] = p

        ctk.CTkLabel(p, text="Central de Jogos & Turbo", font=ctk.CTkFont("Segoe UI", 24, "bold"), text_color=C_TEXT).pack(anchor="w")
        ctk.CTkLabel(p, text="Detecta jogos da Steam, Epic, GOG e launchers para aplicar prioridade de CPU e otimizações.", font=ctk.CTkFont("Segoe UI", 13), text_color=C_MUTED).pack(anchor="w", pady=(2, 14))

        body = ctk.CTkFrame(p, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        # Lista de jogos
        lib = self._make_card(body)
        lib.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ltop = ctk.CTkFrame(lib, fg_color="transparent")
        ltop.pack(fill="x", padx=16, pady=(14, 8))
        self.games_count_lbl = ctk.CTkLabel(ltop, text="Biblioteca (0)", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT)
        self.games_count_lbl.pack(side="left")
        ctk.CTkButton(
            ltop, text="Detectar Jogos", height=32, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_ACCENT, hover_color=C_ACCENT_H, text_color="#041016",
            command=lambda: self._run_async(self._detect_games_worker),
        ).pack(side="right")
        ctk.CTkButton(
            ltop, text="+ Pasta", width=80, height=32, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_CARD_ALT, hover_color=C_BORDER, text_color=C_TEXT,
            command=self.action_add_game_manual,
        ).pack(side="right", padx=6)

        list_wrap = ctk.CTkFrame(lib, fg_color="#0e1420", corner_radius=8)
        list_wrap.pack(fill="both", expand=True, padx=16, pady=(4, 16))
        self.games_listbox = tk.Listbox(
            list_wrap, bg="#0e1420", fg=C_TEXT, relief="flat", bd=0,
            font=("Segoe UI", 11), highlightthickness=0,
            selectbackground=C_ACCENT_H, selectforeground="#ffffff",
            activestyle="none", exportselection=False,
        )
        self.games_listbox.pack(fill="both", expand=True, padx=10, pady=10)
        self.games_listbox.bind("<<ListboxSelect>>", self._on_game_select)

        # Painel de ações do jogo selecionado
        side = self._make_card(body)
        side.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(side, text="Jogo Selecionado", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT).pack(anchor="w", padx=18, pady=(16, 4))
        self.sel_game_lbl = ctk.CTkLabel(side, text="Nenhum jogo selecionado", font=ctk.CTkFont("Segoe UI", 14, "bold"), text_color=C_ACCENT, wraplength=280, justify="left")
        self.sel_game_lbl.pack(anchor="w", padx=18, pady=(0, 4))
        self.sel_game_path = ctk.CTkLabel(side, text="Clique em 'Detectar Jogos' ou adicione uma pasta.", font=ctk.CTkFont("Segoe UI", 11), text_color=C_MUTED, wraplength=280, justify="left")
        self.sel_game_path.pack(anchor="w", padx=18, pady=(0, 16))

        self.btn_launch_opt = ctk.CTkButton(
            side, text="Otimizar e Iniciar Jogo", height=42, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_GREEN, hover_color=C_GREEN_H, text_color="#04120d",
            state="disabled", command=self.action_live_optimize,
        )
        self.btn_launch_opt.pack(fill="x", padx=18, pady=(0, 4))
        ctk.CTkLabel(side, text="Aplica os ajustes selecionados, limpa RAM e abre o jogo com prioridade ALTA na CPU.", font=ctk.CTkFont("Segoe UI", 11), text_color=C_MUTED, wraplength=280, justify="left").pack(anchor="w", padx=18, pady=(0, 14))

        self.btn_ai_opt = ctk.CTkButton(
            side, text="Analisar e Otimizar com IA", height=42, corner_radius=10,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_PURPLE, hover_color="#7c3aed", text_color="#ffffff",
            state="disabled", command=self.action_ai_optimize_game,
        )
        self.btn_ai_opt.pack(fill="x", padx=18, pady=(0, 4))
        ctk.CTkLabel(side, text="Busca guias de configuração na web para sua GPU e gera recomendações sob medida.", font=ctk.CTkFont("Segoe UI", 11), text_color=C_MUTED, wraplength=280, justify="left").pack(anchor="w", padx=18, pady=(0, 14))

        self.btn_remove_game = ctk.CTkButton(
            side, text="Remover da lista", height=32, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12),
            fg_color=C_CARD_ALT, hover_color="#3b1d28", text_color=C_MUTED,
            state="disabled", command=self.action_remove_game,
        )
        self.btn_remove_game.pack(fill="x", padx=18, pady=(8, 16))

    # =========================================================================
    # PÁGINA 4: ASSISTENTE IA & LIMPEZA
    # =========================================================================
    def _build_page_ai(self):
        p = ctk.CTkScrollableFrame(self.page_container, fg_color="transparent")
        self.pages["ai"] = p

        ctk.CTkLabel(p, text="Assistente IA & Limpeza do Windows", font=ctk.CTkFont("Segoe UI", 24, "bold"), text_color=C_TEXT).pack(anchor="w")
        ctk.CTkLabel(p, text="Monitoramento inteligente em segundo plano, recomendações por IA local e limpeza de arquivos temporários.", font=ctk.CTkFont("Segoe UI", 13), text_color=C_MUTED).pack(anchor="w", pady=(2, 14))

        # Card 1: Monitoramento Ativo com IA
        mon = self._make_card(p)
        mon.pack(fill="x", pady=(0, 12))
        mtop = ctk.CTkFrame(mon, fg_color="transparent")
        mtop.pack(fill="x", padx=18, pady=(14, 6))
        ctk.CTkLabel(mtop, text="Monitoramento Ativo em Segundo Plano (Modo Turbo)", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT).pack(side="left")
        self.ai_page_switch = ctk.CTkSwitch(
            mtop, text="Ativo", font=ctk.CTkFont("Segoe UI", 13, "bold"),
            progress_color=C_GREEN, command=self.toggle_assistant,
        )
        self.ai_page_switch.pack(side="right")

        ctk.CTkLabel(
            mon,
            text="Quando ativado, o NitroWin vigia o sistema em segundo plano: detecta automaticamente quando você abre um jogo, sobe a prioridade dele para ALTA na CPU e descarrega a RAM de programas ociosos sempre que a memória passar de 78%.",
            font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED, wraplength=820, justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 10))

        self.mon_stats_lbl = ctk.CTkLabel(
            mon, text="Status: Desligado  |  Jogo ativo: Nenhum  |  RAM liberada na sessão: 0 MB",
            font=ctk.CTkFont("Consolas", 12), text_color=C_ACCENT,
        )
        self.mon_stats_lbl.pack(anchor="w", padx=18, pady=(0, 14))

        # Card 2: IA Local (llama.cpp) + Recomendação
        llm = self._make_card(p)
        llm.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(llm, text="Consultor de IA Local (llama.cpp)", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT).pack(anchor="w", padx=18, pady=(14, 4))
        self.ai_model_lbl = ctk.CTkLabel(llm, text="Verificando modelo local...", font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED)
        self.ai_model_lbl.pack(anchor="w", padx=18, pady=(0, 10))

        lbtns = ctk.CTkFrame(llm, fg_color="transparent")
        lbtns.pack(fill="x", padx=18, pady=(0, 10))
        ctk.CTkButton(
            lbtns, text="Gerar Recomendação para Meu PC", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_ACCENT, hover_color=C_ACCENT_H, text_color="#041016",
            command=lambda: self._run_async(self._ai_recommend_worker),
        ).pack(side="left", padx=(0, 10))
        self.btn_dl_ai = ctk.CTkButton(
            lbtns, text="Baixar Modelo Local (~490 MB)", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_PURPLE, hover_color="#7c3aed",
            command=self.action_download_ai,
        )
        self.btn_dl_ai.pack(side="left", padx=(0, 8))
        self.btn_del_ai = ctk.CTkButton(
            lbtns, text="Apagar Modelo", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_CARD_ALT, hover_color=C_RED_H, text_color=C_MUTED,
            command=self.action_delete_ai,
        )
        self.btn_del_ai.pack(side="left")

        self.ai_output = ctk.CTkTextbox(llm, height=130, fg_color="#0e1420", text_color=C_TEXT, font=ctk.CTkFont("Segoe UI", 12))
        self.ai_output.pack(fill="x", padx=18, pady=(0, 14))
        self.ai_output.insert("end", "Clique em 'Gerar Recomendação para Meu PC' para receber sugestões personalizadas de acordo com sua CPU, RAM, GPU e jogo selecionado.")

        # Card 3: Limpeza de Arquivos Temporários
        cln = self._make_card(p)
        cln.pack(fill="x")
        ctk.CTkLabel(cln, text="Limpeza de Arquivos Temporários e Órfãos", font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=C_TEXT).pack(anchor="w", padx=18, pady=(14, 4))
        ctk.CTkLabel(
            cln, text="Varre pastas temporárias do Windows e do usuário em busca de arquivos acumulados que não pertencem a programas instalados.",
            font=ctk.CTkFont("Segoe UI", 12), text_color=C_MUTED, wraplength=820, justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 10))
        cbtns = ctk.CTkFrame(cln, fg_color="transparent")
        cbtns.pack(fill="x", padx=18, pady=(0, 14))
        ctk.CTkButton(
            cbtns, text="Procurar Arquivos Temporários", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_CARD_ALT, hover_color=C_BORDER, text_color=C_TEXT,
            command=lambda: self._run_async(self._find_orphans_worker),
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            cbtns, text="Limpar Arquivos Encontrados", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=C_RED, hover_color=C_RED_H, text_color="#ffffff",
            command=self.action_delete_orphans,
        ).pack(side="left")

    def _make_card(self, parent):
        return ctk.CTkFrame(parent, fg_color=C_CARD, corner_radius=12, border_width=1, border_color=C_BORDER)

    # =========================================================================
    # AÇÕES & WORKERS
    # =========================================================================
    def _start_initial_scan(self):
        self._run_async(self._scan_hardware_worker)

    def _scan_hardware_worker(self):
        info = hw.scan()
        self.hardware_info = info
        self.after(0, lambda: self._update_hardware_ui(info))

    def _update_hardware_ui(self, h):
        admin_txt = "Admin" if h.get("is_admin") else "Modo Padrão"
        self.os_badge.configure(text=f"{h.get('os_name', 'Windows')}  •  {admin_txt}")
        self.ov_cpu_name.configure(text=h.get("cpu_name", "Processador"))
        self.ov_cpu_sub.configure(text=f"{h.get('cpu_cores')} núcleos físicos  •  {h.get('cpu_threads')} threads")
        gpu = h["gpus"][0] if h.get("gpus") else "GPU integrada / não detectada"
        self.ov_gpu_name.configure(text=gpu)
        self.ov_os_sub.configure(text=h.get("os_full", "Windows 10/11"))
        self._update_ram_ui(hw.get_ram_stats())
        self.log(f"Hardware detectado: {ai.hardware_summary(h)}")

    def _update_ram_ui(self, r):
        pct = r["percent"]
        self.ov_ram_val.configure(text=f"{r['used_gb']} / {r['total_gb']} GB ({pct}%)")
        self.ov_ram_bar.set(pct / 100.0)
        color = C_RED if pct >= 82 else C_AMBER if pct >= 68 else C_GREEN
        self.ov_ram_bar.configure(progress_color=color)
        self.ov_ram_sub.configure(text=f"{r['free_gb']} GB livres disponíveis agora")

    def _poll_live_ram(self):
        try:
            self._update_ram_ui(hw.get_ram_stats())
        except Exception:
            pass
        self.after(3000, self._poll_live_ram)

    def action_trim_ram_now(self):
        def worker():
            self._thread_log("Liberando memória RAM de processos ociosos...")
            freed = ai.trim_system_ram()
            self._thread_log(f"Limpeza concluída! +{freed} MB de RAM liberados.")
            self.after(0, lambda: self._update_ram_ui(hw.get_ram_stats()))
        self._run_async(worker)

    def action_apply_windows(self):
        selected_ids = {tid for tid, var in self.tweak_vars.items() if var.get()}
        if not selected_ids:
            messagebox.showinfo("NitroWin", "Marque pelo menos uma otimização para aplicar.")
            return
        level = self.level_var.get()

        def worker():
            self.win_backup_path = bk.create_windows_backup()
            self._thread_log(f"Backup seguro criado em: {self.win_backup_path}")
            self.tweakbook = build_tweakbook(self.games)
            applied, skipped = self.tweakbook.apply_level("avancado", selected_ids=selected_ids)
            self._thread_log(f"Otimização concluída: {len(applied)} ajuste(s) aplicado(s).")
            if skipped:
                self._thread_log(f"Ignorados (execute como Admin para aplicar): {', '.join(skipped)}")
            self.after(0, lambda: messagebox.showinfo(
                "NitroWin",
                f"{len(applied)} otimização(ões) aplicada(s) com sucesso!\n"
                + (f"\n{len(skipped)} ajuste(s) exigem executar como Administrador." if skipped else ""),
            ))
        self._run_async(worker)

    def action_revert(self):
        def worker():
            if self.tweakbook:
                self.tweakbook.restore()
                self._thread_log("Ajustes do NitroWin revertidos para o estado original.")
            if self.win_backup_path and os.path.exists(self.win_backup_path):
                bk.restore_windows(self.win_backup_path)
                self._thread_log("Backup de registro restaurado.")
            self.after(0, lambda: messagebox.showinfo("NitroWin", "Todas as alterações foram revertidas."))
        self._run_async(worker)

    def _detect_games_worker(self):
        self._thread_log("Procurando jogos instalados (Steam, Epic, GOG, Launchers)...")
        found = gm.detect_games()
        self.games = found
        self.assistant.set_games(found)
        self.after(0, self._refresh_games_list)
        self._thread_log(f"{len(found)} jogo(s) detectado(s).")

    def _refresh_games_list(self):
        self.games_listbox.delete(0, tk.END)
        for g in self.games:
            src = g.get("source", "")
            label = f"{g['name']}  [{src}]" if src else g["name"]
            self.games_listbox.insert(tk.END, label)
        self.games_count_lbl.configure(text=f"Biblioteca ({len(self.games)})")
        self._on_game_select()

    def _on_game_select(self, _event=None):
        sel = self.games_listbox.curselection()
        if not sel or sel[0] >= len(self.games):
            self.selected_game_idx = None
            self.sel_game_lbl.configure(text="Nenhum jogo selecionado")
            self.sel_game_path.configure(text="Selecione um jogo na biblioteca ao lado.")
            for b in (self.btn_launch_opt, self.btn_ai_opt, self.btn_remove_game):
                b.configure(state="disabled")
            return
        idx = sel[0]
        self.selected_game_idx = idx
        g = self.games[idx]
        self.sel_game_lbl.configure(text=g["name"])
        self.sel_game_path.configure(text=g["install_dir"])
        for b in (self.btn_launch_opt, self.btn_ai_opt, self.btn_remove_game):
            b.configure(state="normal")

    def action_add_game_manual(self):
        folder = filedialog.askdirectory(title="Selecione a pasta do jogo")
        if not folder:
            return
        name = simpledialog.askstring("Nome do jogo", "Nome do jogo:", initialvalue=os.path.basename(folder)) or os.path.basename(folder)
        exes = [f for f in os.listdir(folder) if f.lower().endswith(".exe")]
        self.games.append({"name": name, "install_dir": folder, "exes": exes, "source": "Manual"})
        self.assistant.set_games(self.games)
        self._refresh_games_list()
        self.log(f"Jogo adicionado: {name}")

    def action_remove_game(self):
        if self.selected_game_idx is None:
            return
        name = self.games[self.selected_game_idx]["name"]
        del self.games[self.selected_game_idx]
        self.assistant.set_games(self.games)
        self._refresh_games_list()
        self.log(f"Jogo removido da lista: {name}")

    def action_live_optimize(self):
        if self.selected_game_idx is None:
            return
        game = self.games[self.selected_game_idx]
        level = self.level_var.get()
        def worker():
            ai.trim_system_ram()
            book = build_tweakbook([game])
            ai.live_optimize(game, book, level, on_log=self._thread_log)
        self._run_async(worker)

    def action_ai_optimize_game(self):
        if self.selected_game_idx is None:
            return
        game = self.games[self.selected_game_idx]
        session = game_opt.AIGameOptimizerSession(self.hardware_info, game, on_log=self._thread_log)

        win = ctk.CTkToplevel(self)
        win.title(f"Otimização Guiada por IA — {game['name']}")
        win.geometry("620x540")
        win.configure(fg_color=C_BG)
        win.transient(self)
        win.grab_set()

        ctk.CTkLabel(
            win, text=f"Otimização Automatizada: {game['name']}",
            font=ctk.CTkFont("Segoe UI", 20, "bold"), text_color=C_TEXT,
        ).pack(anchor="w", padx=22, pady=(18, 2))
        status_lbl = ctk.CTkLabel(
            win, text="A IA está analisando seu PC e aplicando o melhor perfil inicial...",
            font=ctk.CTkFont("Segoe UI", 12), text_color=C_ACCENT,
        )
        status_lbl.pack(anchor="w", padx=22, pady=(0, 12))

        info_box = ctk.CTkTextbox(win, height=150, fg_color=C_CARD, text_color=C_TEXT, font=ctk.CTkFont("Segoe UI", 12))
        info_box.pack(fill="x", padx=22, pady=(0, 12))

        # Controles do jogo (Abrir / Fechar para teste)
        test_row = ctk.CTkFrame(win, fg_color="transparent")
        test_row.pack(fill="x", padx=22, pady=(0, 14))
        btn_open = ctk.CTkButton(
            test_row, text="Testar Jogo com IA (Não toque no mouse)", height=38, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_GREEN, hover_color=C_GREEN_H, text_color="#04120d",
            state="disabled", command=lambda: self._run_async(lambda: session.run_automated_test(overlay=self.overlay)),
        )
        btn_open.pack(side="left", expand=True, fill="x", padx=(0, 8))
        btn_close = ctk.CTkButton(
            test_row, text="Fechar Jogo", height=38, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_CARD_ALT, hover_color=C_BORDER, text_color=C_TEXT,
            state="disabled", command=lambda: self._run_async(session.close_game),
        )
        btn_close.pack(side="left", expand=True, fill="x")

        # Pergunta de feedback guiado
        ctk.CTkLabel(
            win, text="Como o jogo ficou para você? Escolha uma opção para a IA ajustar:",
            font=ctk.CTkFont("Segoe UI", 13, "bold"), text_color=C_TEXT,
        ).pack(anchor="w", padx=22, pady=(0, 8))

        fb_frame = ctk.CTkFrame(win, fg_color="transparent")
        fb_frame.pack(fill="x", padx=22)

        def apply_and_show(profile_key):
            btn_open.configure(state="disabled")
            btn_close.configure(state="disabled")
            status_lbl.configure(text="IA aplicando otimizações e analisando seu hardware...")
            def worker():
                session.close_game()
                res = session.apply_profile(profile_key)
                prof = res["profile"]
                txt = (
                    f"Perfil ativo: {prof['title']}\n"
                    f"O que foi feito: {prof['summary']}\n"
                    f"Ajustes aplicados: {res['applied_count']}  |  RAM liberada: +{res['freed_mb']} MB\n\n"
                    f"{res['ai_note']}"
                )
                def done():
                    status_lbl.configure(text=f"Pronto! Perfil '{prof['title']}' ativo. Abra o jogo para testar.")
                    info_box.delete("1.0", "end")
                    info_box.insert("end", txt)
                    btn_open.configure(state="normal")
                    btn_close.configure(state="normal")
                self.after(0, done)
            self._run_async(worker)

        ctk.CTkButton(
            fb_frame, text="Está ótimo! Manter assim e concluir", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_ACCENT, hover_color=C_ACCENT_H, text_color="#041016",
            command=lambda: (win.destroy(), messagebox.showinfo("NitroWin", f"Otimização mantida para {game['name']}!")),
        ).pack(fill="x", pady=3)

        row_adj = ctk.CTkFrame(fb_frame, fg_color="transparent")
        row_adj.pack(fill="x", pady=3)
        ctk.CTkButton(
            row_adj, text="Quero mais FPS", height=34, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"), fg_color=C_CARD_ALT, hover_color=C_BORDER,
            command=lambda: apply_and_show("max_fps"),
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(
            row_adj, text="Mais Qualidade / Nitidez", height=34, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"), fg_color=C_CARD_ALT, hover_color=C_BORDER,
            command=lambda: apply_and_show("quality_sharp"),
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(
            row_adj, text="Está travando (Stuttering)", height=34, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12, "bold"), fg_color=C_CARD_ALT, hover_color=C_BORDER,
            command=lambda: apply_and_show("stability"),
        ).pack(side="left", expand=True, fill="x")

        ctk.CTkButton(
            fb_frame, text="Reverter tudo para o original", height=32, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 12), fg_color="transparent", hover_color="#3b1d28", text_color=C_RED,
            command=lambda: (session.revert_all(), win.destroy(), messagebox.showinfo("NitroWin", "Alterações revertidas.")),
        ).pack(fill="x", pady=(6, 0))

        # Inicia automaticamente com o melhor perfil escolhido pela IA
        initial_prof = session.choose_initial_profile()
        apply_and_show(initial_prof)

    def toggle_assistant(self):
        if self.assistant_running:
            self.assistant.stop()
            self.assistant_running = False
            self.sb_ai_status.configure(text="Desligado", text_color=C_MUTED)
            self.sb_ai_btn.configure(text="Ativar Monitoramento", fg_color=C_ACCENT, text_color="#041016")
            self.ai_page_switch.deselect()
            self.mon_stats_lbl.configure(text="Status: Desligado  |  Jogo ativo: Nenhum")
        else:
            self.assistant.set_games(self.games)
            self.assistant.start()
            self.assistant_running = True
            self.sb_ai_status.configure(text="Ativo (Monitorando)", text_color=C_GREEN)
            self.sb_ai_btn.configure(text="Desligar Monitoramento", fg_color=C_CARD_ALT, text_color=C_TEXT)
            self.ai_page_switch.select()

    def _thread_assistant_status(self, st):
        def upd():
            game_txt = st.get("active_game") or "Nenhum"
            freed = st.get("total_mb_freed", 0)
            self.mon_stats_lbl.configure(
                text=f"Status: ATIVO  |  RAM: {st['ram_percent']}% ({st['ram_free_gb']} GB livres)  |  Jogo ativo: {game_txt}  |  RAM liberada: {freed} MB"
            )
        self.after(0, upd)

    def _refresh_ai_status(self):
        if ai.has_llm():
            self.ai_model_lbl.configure(text="Modelo local Qwen2.5-0.5B instalado e pronto (llama.cpp).", text_color=C_GREEN)
            self.btn_dl_ai.configure(state="disabled")
            self.btn_del_ai.configure(state="normal")
        else:
            self.ai_model_lbl.configure(text="Motor embutido pronto. Modelo local opcional (~490 MB) não baixado — recomendações por regras já funcionam.", text_color=C_AMBER)
            self.btn_dl_ai.configure(state="normal")
            self.btn_del_ai.configure(state="disabled")

    def _ai_recommend_worker(self):
        game = self.games[self.selected_game_idx] if self.selected_game_idx is not None else None
        rec = ai.recommend(self.hardware_info, game, None, on_log=self._thread_log, context=self.games, level=self.level_var.get())
        def show():
            self.ai_output.delete("1.0", "end")
            self.ai_output.insert("end", rec)
        self.after(0, show)

    def action_download_ai(self):
        if not messagebox.askyesno("Baixar Modelo IA", "Deseja baixar o modelo local Qwen2.5-0.5B (~490 MB) para recomendações offline?"):
            return
        def worker():
            ok = ai.setup_ai(on_log=self._thread_log)
            self.after(0, self._refresh_ai_status)
            if ok:
                self.after(0, lambda: messagebox.showinfo("NitroWin", "Modelo local baixado com sucesso!"))
            else:
                self.after(0, lambda: messagebox.showerror("NitroWin", "Falha ao baixar modelo. Verifique a conexão."))
        self._run_async(worker)

    def action_delete_ai(self):
        if not messagebox.askyesno("Apagar Modelo", "Remover o modelo de IA local baixado?"):
            return
        ai.delete_model(on_log=self.log)
        self._refresh_ai_status()

    def _find_orphans_worker(self):
        import winopt.cleanup as cleanup_mod
        self._thread_log("Procurando arquivos temporários e órfãos...")
        self.orphan_files = cleanup_mod.find_orphan_files()
        self._thread_log(f"{len(self.orphan_files)} arquivo(s) temporário(s) encontrado(s).")

    def action_delete_orphans(self):
        if not self.orphan_files:
            messagebox.showinfo("Limpeza", "Clique primeiro em 'Procurar Arquivos Temporários'.")
            return
        if not messagebox.askyesno("Confirmar Limpeza", f"Excluir {len(self.orphan_files)} arquivo(s) temporário(s)?"):
            return
        def worker():
            removed = 0
            for p in self.orphan_files:
                try:
                    os.remove(p)
                    removed += 1
                except OSError:
                    pass
            self.orphan_files = []
            self._thread_log(f"Limpeza concluída: {removed} arquivo(s) removido(s).")
        self._run_async(worker)

    def show_manual(self):
        """Abre o Manual do Usuário integrado dentro do NitroWin."""
        win = ctk.CTkToplevel(self)
        win.title(f"Manual do NitroWin v{APP_VERSION}")
        win.geometry("760x600")
        win.configure(fg_color=C_BG)
        win.transient(self)

        ctk.CTkLabel(
            win, text="Manual Oficial do NitroWin",
            font=ctk.CTkFont("Segoe UI", 20, "bold"), text_color=C_ACCENT,
        ).pack(anchor="w", padx=20, pady=(16, 4))

        box = ctk.CTkTextbox(
            win, fg_color=C_CARD, text_color=C_TEXT,
            font=ctk.CTkFont("Segoe UI", 13), wrap="word",
        )
        box.pack(fill="both", expand=True, padx=20, pady=(4, 14))

        manual_text = "Manual não encontrado."
        mpath = _asset_path("MANUAL_NITROWIN.md")
        if os.path.exists(mpath):
            try:
                with open(mpath, "r", encoding="utf-8") as f:
                    manual_text = f.read()
            except Exception:
                pass
        box.insert("1.0", manual_text)
        box.configure(state="disabled")

        ctk.CTkButton(
            win, text="Fechar Manual", height=36, corner_radius=8,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C_ACCENT, hover_color=C_ACCENT_H, text_color="#ffffff",
            command=win.destroy,
        ).pack(pady=(0, 14))

    def _on_close(self):
        self.withdraw()
        self.log("NitroWin minimizado para a bandeja do sistema.")

    def _restore_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def quit_app(self):
        try:
            if self.assistant_running:
                self.assistant.stop()
            self.tray.stop()
        except Exception:
            pass
        try:
            self.quit()
            self.destroy()
        except Exception:
            pass


_INSTANCE_MUTEX = None


def _acquire_single_instance():
    """Garante que apenas uma instância do NitroWin rode por vez no Windows."""
    global _INSTANCE_MUTEX
    kernel32 = ctypes.windll.kernel32
    _INSTANCE_MUTEX = kernel32.CreateMutexW(None, False, "Local\\NitroWinSingleInstanceMutex")
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        try:
            user32 = ctypes.windll.user32
            hwnd = user32.FindWindowW(None, f"NitroWin v{APP_VERSION} — Otimizador Windows 10 & 11")
            if hwnd:
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                user32.SetForegroundWindow(hwnd)
        except Exception:
            pass
        return False
    return True


def main():
    if getattr(sys, "frozen", False):
        os.chdir(os.path.dirname(sys.executable))
    else:
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if not _acquire_single_instance():
        return
    app = NitroWinApp()
    app.mainloop()


if __name__ == "__main__":
    main()
