"""Interface grafica (Tkinter) do NitroWin - otimizador Windows 10/11."""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog, simpledialog

from winopt import hardware as hw
from winopt import games as gm
from winopt.tweaks import build_tweakbook
from winopt import backup as bk
from winopt.websearch import search
from winopt import ai_advisor as ai
from winopt import game_opt
from winopt import overlay as ov_mod
from winopt import tray as tray_mod

# ---------- Paleta moderna (escura, jogos) ----------
BG_ROOT   = "#0b0d14"
BG_PANEL  = "#131722"
BG_CARD   = "#181c2a"
BG_CARD_H = "#1f2438"
BG_INPUT  = "#0f121c"
BORDER    = "#2a324a"
TEXT_MAIN = "#e8ecf4"
TEXT_MUT  = "#8b93a8"
ACCENT    = "#00e5ff"   # ciano jogos
ACCENT_D  = "#00b8d9"
ACCENT_STRONG = "#00d4ff"
GREEN     = "#00ff88"   # sucesso/aplicar
GREEN_D   = "#00cc6a"
RED       = "#ff4d4d"
RED_D     = "#e03e3e"
PURPLE    = "#b366ff"
YELLOW    = "#ffd166"

FONT      = ("Segoe UI", 11)
FONT_BOLD = ("Segoe UI", 11, "bold")
FONT_H1   = ("Segoe UI", 17, "bold")
FONT_H2   = ("Segoe UI", 13, "bold")
FONT_MONO = ("Consolas", 9)


class WinOptApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NitroWin - Otimizador Windows 10/11")
        self.root.geometry("1100x760")
        self.root.configure(bg=BG_ROOT)
        self.root.minsize(980, 700)

        self.hardware_info = None
        self.games = []
        self.selected_games = []
        self.tweakbook = None
        self.selected_level = "leve"
        self.win_backup_path = None
        self.orphan_files = None
        self.current_section = None
        self.sections = {}
        self.assistant = ai.RealtimeAssistant(on_log=self._assistant_log)
        self.assistant_running = False
        self.overlay = ov_mod.OptimizationOverlay(self.root)
        self.tray = tray_mod.SystemTray("NitroWin - rodando em segundo plano")
        self.tray.on_restore = lambda: self.root.after(0, self._restore_window)
        self.tray.start()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.setup_styles()
        self.create_layout()
        self.show_section("jogos")
        self.scan_hardware()
        self._update_ai_status()

    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=BG_ROOT)
        style.configure("TLabel", background=BG_ROOT, foreground=TEXT_MAIN)
        style.configure("TButton", background=BG_CARD, foreground=TEXT_MAIN,
                        borderwidth=0, focusthickness=0, padding=8)
        style.map("TButton", background=[("active", BG_CARD_H)])

    def create_layout(self):
        # Sidebar esquerda
        self.sidebar = tk.Frame(self.root, bg=BG_SIDEBAR if False else BG_PANEL, width=210)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo/titulo
        logo = tk.Frame(self.sidebar, bg=BG_PANEL)
        logo.pack(fill="x", padx=16, pady=(20, 10))
        tk.Label(logo, text="NITRO WIN", bg=BG_PANEL, fg=ACCENT,
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(logo, text="v0.0.5  Otimizador", bg=BG_PANEL, fg=TEXT_MUT,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 14))

        self._nav_buttons = {}
        nav_items = [
            ("jogos", " Jogos"),
            ("optimize", " Windows"),
            ("ai", " IA"),
        ]
        for key, label in nav_items:
            btn = tk.Button(self.sidebar, text=label, anchor="w", font=FONT_BOLD,
                            bg=BG_PANEL, fg=TEXT_MUT, activebackground=ACCENT,
                            activeforeground="#050505", relief="flat", bd=0,
                            padx=18, pady=13, cursor="hand2",
                            command=lambda k=key: self.show_section(k))
            btn.pack(fill="x", pady=3)
            self._nav_buttons[key] = btn

        # Separador e assistente no rodape da sidebar
        sep = tk.Frame(self.sidebar, bg=BORDER, height=1)
        sep.pack(fill="x", padx=16, pady=14)
        self.assistant_btn = tk.Button(self.sidebar, text=" Assistente: OFF", anchor="w",
                                       font=FONT_BOLD, bg=BG_PANEL, fg=TEXT_MUT,
                                       activebackground=BG_CARD_H, activeforeground=TEXT_MAIN,
                                       relief="flat", bd=0, padx=18, pady=10, cursor="hand2",
                                       command=lambda: self._run(self.toggle_assistant))
        self.assistant_btn.pack(fill="x", pady=(0, 4))
        tk.Label(self.sidebar, text="Motor IA embutido", bg=BG_PANEL, fg=TEXT_MUT,
                 font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=16, pady=(0, 16))

        # Area principal
        self.main = tk.Frame(self.root, bg=BG_ROOT)
        self.main.pack(side="left", fill="both", expand=True)

        self.content = tk.Frame(self.main, bg=BG_ROOT)
        self.content.pack(fill="both", expand=True, padx=18, pady=18)

        # Log inferior fixo
        log_frame = tk.Frame(self.main, bg=BG_ROOT)
        log_frame.pack(fill="x", padx=18, pady=(0, 16))
        tk.Label(log_frame, text="Log de atividade", bg=BG_ROOT, fg=TEXT_MUT,
                 font=("Segoe UI", 9)).pack(anchor="w")
        self.text = scrolledtext.ScrolledText(log_frame, height=5, bg=BG_INPUT, fg=TEXT_MAIN,
                                            insertbackground=ACCENT, font=FONT_MONO,
                                            relief="flat", borderwidth=1, highlightthickness=0,
                                            highlightbackground=BORDER)
        self.text.pack(fill="x", pady=(4, 0))

        # Barra de carregamento global (visivel apenas durante operacoes)
        self.busy_frame = tk.Frame(self.content, bg=BG_ROOT)
        self.busy_label = tk.Label(self.busy_frame, text="Aguarde...", bg=BG_ROOT, fg=TEXT_MUT, font=FONT)
        self.busy_bar = ttk.Progressbar(self.busy_frame, mode="indeterminate", length=300)
        self.busy_frame.pack(side="top", fill="x", padx=18, pady=(0, 8))
        self.busy_frame.pack_forget()

        self._build_jogos()
        self._build_windows()
        self._build_ai()

    def show_section(self, key):
        for k, f in self.sections.items():
            f.pack_forget()
        self.sections[key].pack(fill="both", expand=True, padx=10, pady=10)
        self.current_section = key
        for k, btn in self._nav_buttons.items():
            active = (k == key)
            btn.configure(bg=ACCENT_D if active else BG_PANEL,
                          fg="#050505" if active else TEXT_MUT)

    def log(self, msg):
        self.text.insert("end", msg + "\n")
        self.text.see("end")

    def _assistant_log(self, msg):
        self.root.after(0, lambda m=msg: self.log(m))

    def _on_close(self):
        self.root.withdraw()
        try:
            self.log("NitroWin minimizado para a bandeja do sistema (continua em segundo plano).")
        except Exception:
            pass

    def _restore_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _set_busy(self, busy):
        if busy:
            if not self.busy_frame.winfo_manager():
                self.busy_frame.pack(side="top", fill="x", padx=18, pady=(0, 8))
            try:
                self.busy_bar.start(15)
            except Exception:
                pass
        else:
            try:
                self.busy_bar.stop()
            except Exception:
                pass
            self.busy_frame.pack_forget()

    def _run(self, func):
        self._set_busy(True)
        try:
            func()
        finally:
            self._set_busy(False)

    def _update_ai_status(self):
        if ai.has_llm():
            self.ai_status.config(text="IA: pronta (modelo baixado)", fg=GREEN)
            self.download_btn.config(state="disabled", bg="#333a4a", fg=TEXT_MUT)
            self.delete_btn.config(state="normal")
        else:
            self.ai_status.config(text="IA: modelo nao baixado", fg=YELLOW)
            self.download_btn.config(state="normal", bg=PURPLE, fg="#fff")
            self.delete_btn.config(state="disabled")

    def _card(self, parent, title=None):
        f = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        if title:
            h = tk.Frame(f, bg=BG_CARD)
            h.pack(fill="x", padx=14, pady=(12, 6))
            tk.Label(h, text=title, bg=BG_CARD, fg=TEXT_MAIN, font=FONT_H2).pack(anchor="w")
        return f

    def _section_frame(self, key):
        f = tk.Frame(self.content, bg=BG_ROOT)
        self.sections[key] = f
        return f

    # ---------- Jogos ----------
    def _build_jogos(self):
        f = self._section_frame("jogos")
        tk.Label(f, text="Jogos", bg=BG_ROOT, fg=TEXT_MAIN, font=FONT_H1).pack(anchor="w", pady=(0, 4))
        tk.Label(f, text="Escolha um jogo e otimize-o com IA (pesquisa, tela, FPS/fluidez).",
                 bg=BG_ROOT, fg=TEXT_MUT, font=FONT).pack(anchor="w", pady=(0, 12))

        # Card lista
        card = self._card(f, "Jogos detectados")
        card.pack(fill="both", expand=True, pady=(0, 10))
        list_wrap = tk.Frame(card, bg=BG_CARD)
        list_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.games_list = tk.Listbox(list_wrap, height=11, bg=BG_INPUT, fg=TEXT_MAIN,
                                     selectbackground=ACCENT, selectforeground="#050505",
                                     relief="flat", borderwidth=0, font=FONT_MONO,
                                     highlightthickness=0, activestyle="none")
        self.games_list.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(list_wrap, command=self.games_list.yview, bg=BG_CARD, troughcolor=BG_CARD,
                          highlightthickness=0)
        sb.pack(side="left", fill="y")
        self.games_list.config(yscrollcommand=sb.set)

        # Acoes jogos
        acts = tk.Frame(card, bg=BG_CARD)
        acts.pack(fill="x", padx=14, pady=(0, 12))
        tk.Button(acts, text="Detectar jogos", bg=ACCENT_D, fg="#fff", relief="flat",
                  padx=14, pady=9, font=FONT_BOLD, command=lambda: self._run(self.detect_games)).pack(side="left", padx=(0, 8))
        tk.Button(acts, text="Adicionar manualmente", bg=BG_CARD_H, fg=TEXT_MAIN,
                  relief="flat", padx=14, pady=9, font=FONT_BOLD,
                  command=lambda: self._run(self.add_game_manual)).pack(side="left", padx=(0, 8))
        tk.Button(acts, text="Remover selecionado", bg=RED_D, fg="#fff", relief="flat",
                  padx=14, pady=9, font=FONT_BOLD, command=lambda: self._run(self.remove_game)).pack(side="left")
        self._jk_actions = acts

        # Botao otimizar jogo (IA) destacado
        opt = tk.Frame(card, bg=BG_CARD)
        opt.pack(fill="x", padx=14, pady=(0, 12))
        tk.Button(opt, text="Otimizar jogo selecionado (IA)", bg=GREEN, fg="#050505",
                  relief="flat", padx=18, pady=12, font=("Segoe UI", 13, "bold"),
                  command=lambda: self._run(self.ai_optimize_game)).pack(side="left", padx=(0, 8))
        tk.Button(opt, text="Otimizar e iniciar (ao vivo)", bg=ACCENT, fg="#fff",
                  relief="flat", padx=18, pady=12, font=("Segoe UI", 11, "bold"),
                  command=lambda: self._run(self.live_optimize)).pack(side="left")
        tk.Label(opt, text="IA: abre o jogo, simula gameplay e mede FPS. Ao vivo: aplica ajustes enquanto o jogo roda.",
                 bg=BG_CARD, fg=TEXT_MUT, font=("Segoe UI", 9)).pack(side="left", padx=(12, 0))

    # ---------- Windows ----------
    def _build_windows(self):
        f = self._section_frame("optimize")
        tk.Label(f, text="Otimizacao Windows", bg=BG_ROOT, fg=TEXT_MAIN, font=FONT_H1).pack(anchor="w", pady=(0, 4))
        tk.Label(f, text="Ajustes de sistema Windows 10/11 conforme hardware. Totalmente reversivel.",
                 bg=BG_ROOT, fg=TEXT_MUT, font=FONT).pack(anchor="w", pady=(0, 12))

        # Nivel
        card = self._card(f, "Nivel de otimizacao (Windows)")
        card.pack(fill="x", pady=(0, 10))
        lvl = tk.Frame(card, bg=BG_CARD)
        lvl.pack(fill="x", padx=14, pady=(0, 12))
        self.level_var = tk.StringVar(value="leve")
        for lv, desc in (("leve", "Leve - desativa transparencia + limpa inicializadores"),
                         ("equilibrado", "Equilibrado - + desativa fullscreen optimizations dos jogos"),
                         ("avancado", "Avancado - + prioridade alta nos processos dos jogos")):
            rb = tk.Radiobutton(lvl, text=desc, variable=self.level_var, value=lv,
                                bg=BG_CARD, fg=TEXT_MAIN, selectcolor=BG_INPUT,
                                activebackground=BG_CARD, activeforeground=TEXT_MAIN,
                                font=FONT)
            rb.pack(anchor="w", pady=3)

        # Acoes
        card2 = self._card(f, "Acoes (somente Windows)")
        card2.pack(fill="x", pady=(0, 10))
        acts = tk.Frame(card2, bg=BG_CARD)
        acts.pack(fill="x", padx=14, pady=(0, 12))
        tk.Button(acts, text="Aplicar otimizacao Windows", bg=GREEN, fg="#050505",
                  relief="flat", padx=18, pady=12, font=("Segoe UI", 12, "bold"),
                  command=lambda: self._run(self.apply_optimization)).pack(side="left", padx=(0, 10))
        tk.Button(acts, text="Revertar alteracoes", bg=RED_D, fg="#fff", relief="flat",
                  padx=18, pady=12, font=("Segoe UI", 11, "bold"), command=lambda: self._run(self.revert)).pack(side="left")

        # Hardware detectado
        card_hw = self._card(f, "Hardware detectado")
        card_hw.pack(fill="x", pady=(0, 10))
        hw_frame = tk.Frame(card_hw, bg=BG_CARD)
        hw_frame.pack(fill="x", padx=14, pady=(0, 12))
        self.hw_label = tk.Label(hw_frame, text="Nenhuma configuracao detectada.",
                                 bg=BG_CARD, fg=TEXT_MUT, font=FONT_MONO, justify="left")
        self.hw_label.pack(anchor="w")
        self.hw_detail = tk.Label(hw_frame, text="", bg=BG_CARD, fg=TEXT_MAIN, font=FONT_MONO, justify="left")
        self.hw_detail.pack(anchor="w", pady=(4, 0))

    # ---------- IA ----------
    def _build_ai(self):
        f = self._section_frame("ai")
        tk.Label(f, text="IA & Pesquisa", bg=BG_ROOT, fg=TEXT_MAIN, font=FONT_H1).pack(anchor="w", pady=(0, 4))
        tk.Label(f, text="Recomendacoes inteligentes com base no hardware e na internet.",
                 bg=BG_ROOT, fg=TEXT_MUT, font=FONT).pack(anchor="w", pady=(0, 12))

        card = self._card(f, "Modelo de IA (local, opcional)")
        card.pack(fill="x", pady=6)
        self.ai_status = tk.Label(card, text="Motor: embutido (llama.cpp). Modelo: verificando...",
                                  bg=BG_CARD, fg=TEXT_MUT, font=FONT)
        self.ai_status.pack(anchor="w", padx=14, pady=(0, 8))
        btns = tk.Frame(card, bg=BG_CARD)
        btns.pack(fill="x", padx=14, pady=(0, 10))
        self.download_btn = tk.Button(btns, text="Baixar modelo de IA (~490 MB)", bg=PURPLE,
                                      fg="#fff", relief="flat", padx=14, pady=9, font=FONT_BOLD,
                                      command=lambda: self._run(self.download_ai))
        self.download_btn.pack(side="left", padx=(0, 8))
        self.delete_btn = tk.Button(btns, text="Apagar modelo de IA", bg=RED_D, fg="#fff",
                                    relief="flat", padx=14, pady=9, font=FONT_BOLD,
                                    command=lambda: self._run(self.delete_ai))
        self.delete_btn.pack(side="left")

        card2 = self._card(f, "Gerar recomendacao IA")
        card2.pack(fill="x", pady=6)
        tk.Button(card2, text="Gerar recomendacao IA", bg=ACCENT_STRONG, fg="#fff",
                  relief="flat", padx=18, pady=11, font=("Segoe UI", 12, "bold"),
                  command=lambda: self._run(self.ai_recommend)).pack(anchor="w", padx=14, pady=(0, 10))

        card3 = self._card(f, "Configuracoes detectadas (usadas pela IA)")
        card3.pack(fill="x", pady=6)
        cfg = tk.Frame(card3, bg=BG_CARD)
        cfg.pack(fill="x", padx=14, pady=(0, 12))
        btn_cfg = tk.Frame(cfg, bg=BG_CARD)
        btn_cfg.pack(fill="x", pady=(0, 8))
        tk.Button(btn_cfg, text="Escanear hardware", bg=ACCENT_D, fg="#fff",
                  relief="flat", padx=14, pady=8, font=FONT_BOLD,
                  command=lambda: self._run(self.scan_hardware)).pack(side="left", padx=(0, 8))
        tk.Button(btn_cfg, text="Detectar jogos", bg=ACCENT_D, fg="#fff",
                  relief="flat", padx=14, pady=8, font=FONT_BOLD,
                  command=lambda: self._run(self.detect_games)).pack(side="left")
        self.cfg_text = tk.Label(cfg, text="Nenhuma configuracao detectada ainda.",
                                 bg=BG_CARD, fg=TEXT_MUT, font=FONT_MONO,
                                 justify="left")
        self.cfg_text.pack(anchor="w", padx=14, pady=(8, 0))
        self._update_cfg_text()

        card4 = self._card(f, "Limpeza de Windows (IA)")
        card4.pack(fill="x", pady=6)
        tk.Button(card4, text="Procurar arquivos órfãos", bg=RED_D, fg="#fff",
                  relief="flat", padx=18, pady=11, font=("Segoe UI", 12, "bold"),
                  command=lambda: self._run(self.find_orphan_files)).pack(anchor="w", padx=14, pady=(0, 10))
        tk.Button(card4, text="Excluir arquivos órfãos aprovados", bg=GREEN, fg="#050505",
                  relief="flat", padx=18, pady=11, font=("Segoe UI", 12, "bold"),
                  command=lambda: self._run(self.delete_orphan_files)).pack(anchor="w", padx=14, pady=(0, 10))

    # ---------- Acoes ----------
    def scan_hardware(self):
        self.hardware_info = hw.scan()
        self.hw_label.config(text=self._hw_text(self.hardware_info), fg=TEXT_MAIN)
        self.hw_detail.config(text=self._hw_text(self.hardware_info), fg=TEXT_MAIN)
        self.log("Hardware: " + str(self.hardware_info))
        self._update_cfg_text()

    def _hw_text(self, h):
        return ("CPU: " + str(h["cpu_cores"]) + " nucleos / " + str(h["cpu_threads"]) + " threads\n"
                "RAM: " + str(h["ram_total_gb"]) + " GB (livre " + str(h["ram_free_gb"]) + " GB)\n"
                "GPU: " + (", ".join(h["gpus"]) if h["gpus"] else "nao detectada"))

    def detect_games(self):
        self.games = gm.detect_games()
        self.games_list.delete(0, tk.END)
        for g in self.games:
            self.games_list.insert(tk.END, g["name"])
            self.log("Jogo detectado: " + g["name"] + " (" + g["install_dir"] + ")")
        self.log(str(len(self.games)) + " jogos detectados.")
        self._update_cfg_text()

    def _update_cfg_text(self):
        linhas = []
        if self.hardware_info:
            linhas.append("Hardware: " + str(self.hardware_info.get("cpu_cores", 0)) + " nucleos, "
                          + str(self.hardware_info.get("ram_total_gb", 0)) + " GB RAM, "
                          + (self.hardware_info.get("gpus", [""])[0] if self.hardware_info.get("gpus") else "sem GPU"))
        else:
            linhas.append("Hardware: nao escaneado")
        if self.games:
            nomes = ", ".join(g["name"] for g in self.games[:5])
            if len(self.games) > 5:
                nomes += " e mais " + str(len(self.games) - 5)
            linhas.append("Jogos: " + nomes)
        else:
            linhas.append("Jogos: nao detectados")
        self.cfg_text.config(text="\n".join(linhas))

    def find_orphan_files(self):
        try:
            import winopt.cleanup as cleanup_mod
            orphans = cleanup_mod.find_orphan_files()
        except Exception as e:
            self.log("Erro ao procurar arquivos órfãos: " + str(e))
            return
        if not orphans:
            self.log("Nenhum arquivo órfão encontrado.")
            return
        self.orphan_files = orphans
        self.log(str(len(orphans)) + " arquivo(s) órfão(ãos) encontrado(s):")
        for p in orphans[:50]:
            self.log(" - " + p)
        if len(orphans) > 50:
            self.log("... e mais " + str(len(orphans) - 50) + " arquivo(s).")

    def delete_orphan_files(self):
        orphans = getattr(self, "orphan_files", None)
        if not orphans:
            self.log("Nenhum arquivo órfão aprovado para exclusão.")
            return
        msg = ("Deseja realmente excluir " + str(len(orphans))
               + " arquivo(s) órfão(ãos)?")
        if not messagebox.askyesno("Confirmar exclusão", msg):
            self.log("Exclusão cancelada pelo usuário.")
            return
        removed = 0
        for p in orphans:
            try:
                os.remove(p)
                removed += 1
                self.log("Removido: " + p)
            except OSError as e:
                self.log("Falha ao remover " + p + ": " + str(e))
        if removed:
            self.log(str(removed) + " arquivo(s) removido(s).")

    def add_game_manual(self):
        folder = filedialog.askdirectory(title="Selecione a pasta do jogo")
        if not folder:
            return
        name = simpledialog.askstring("Nome do jogo", "Nome do jogo:",
                                      initialvalue=os.path.basename(folder))
        if not name:
            name = os.path.basename(folder)
        try:
            exes = [f for f in os.listdir(folder) if f.lower().endswith(".exe")]
        except OSError:
            exes = []
        game = {"name": name, "install_dir": folder, "exes": exes}
        self.games.append(game)
        self.games_list.insert(tk.END, name)
        self.log("Jogo adicionado manualmente: " + name + " (" + folder + ") - "
                 + str(len(exes)) + " executaveis.")

    def remove_game(self):
        sel = self.games_list.curselection()
        if not sel:
            return
        idx = sel[0]
        name = self.games_list.get(idx)
        del self.games[idx]
        self.games_list.delete(idx)
        self.log("Jogo removido: " + name)

    def get_selected_games(self):
        sel = self.games_list.curselection()
        return [self.games[i] for i in sel if i < len(self.games)]

    def apply_optimization(self):
        self.win_backup_path = bk.create_windows_backup()
        self.log("Backup do Windows criado: " + str(self.win_backup_path))
        self.selected_games = self.get_selected_games()
        level = self.level_var.get()
        if level in ("equilibrado", "avancado"):
            for g in self.selected_games:
                backup_dir = bk.ensure_game_backup(g)
                self.log("Backup do jogo criado: " + g["name"] + " -> " + backup_dir)
        self.tweakbook = build_tweakbook(self.selected_games)
        try:
            self.tweakbook.apply_level(level)
            self.log("Nivel aplicado: " + level)
            messagebox.showinfo("NitroWin", "Otimizacao '" + level + "' aplicada com sucesso.")
        except Exception as e:
            self.log("Erro ao aplicar nivel: " + str(e))
            messagebox.showerror("Erro", str(e))

    def ai_recommend(self):
        games = self.get_selected_games()
        game = games[0] if games else None
        self.log("Buscando guias na internet para o jogo selecionado...")
        try:
            results = search((game["name"] if game else "Windows") + " best settings optimization "
                             + ((self.hardware_info or {}).get("gpus", [""])[0] if self.hardware_info else ""))
            self.log(str(len(results)) + " resultados encontrados.")
        except Exception as e:
            results = []
            self.log("Erro na busca: " + str(e))
        rec = ai.recommend(self.hardware_info, game, results, on_log=self.log,
                           context=self.games, level=self.level_var.get())
        self.log(rec)

    def ai_optimize_game(self):
        games = self.get_selected_games()
        if not games:
            messagebox.showwarning("Aviso", "Selecione um jogo na lista.")
            return
        game = games[0]
        level = self.level_var.get()
        if self.tweakbook is None:
            self.tweakbook = build_tweakbook(self.selected_games if self.selected_games else [game])

        timer_win = tk.Toplevel(self.root)
        timer_win.title("Otimizando jogo com IA")
        timer_win.geometry("380x190")
        timer_win.configure(bg=BG_ROOT)
        timer_win.transient(self.root)
        timer_win.grab_set()
        tk.Label(timer_win, text="Otimizacao de JOGO por IA", bg=BG_ROOT,
                 fg=TEXT_MAIN, font=("Segoe UI", 13, "bold")).pack(pady=(16, 4))
        tk.Label(timer_win, text="Pesquisando, capturando tela, testando FPS...",
                 bg=BG_ROOT, fg=TEXT_MUT, font=FONT).pack(pady=(0, 10))
        timer_label = tk.Label(timer_win, text="", bg=BG_ROOT, fg=GREEN,
                               font=("Segoe UI", 26, "bold"))
        timer_label.pack(pady=4)
        status_label = tk.Label(timer_win, text="Aguarde...", bg=BG_ROOT, fg=TEXT_MUT,
                                font=FONT)
        status_label.pack(pady=4)

        def on_timer(seconds):
            self.root.after(0, lambda s=seconds: timer_label.config(
                text=(str(s) + "s" if s > 0 else "Concluido")))

        def worker():
            def on_log(m):
                self.root.after(0, lambda m=m: self.log(m))
            game_opt.ai_optimize_game(self.hardware_info, game, self.tweakbook, level,
                                      on_log=on_log, on_timer=on_timer, overlay=self.overlay)
            self.root.after(0, lambda: timer_win.destroy())
            self.root.after(0, lambda: messagebox.showinfo("NitroWin",
                "Otimizacao de jogo por IA concluida."))

        def run_worker():
            self.root.after(0, lambda: self._set_busy(True))
            try:
                worker()
            finally:
                self.root.after(0, lambda: self._set_busy(False))

        threading.Thread(target=run_worker, daemon=True).start()

    def live_optimize(self):
        games = self.get_selected_games()
        if not games:
            messagebox.showwarning("Aviso", "Selecione um jogo na lista.")
            return
        game = games[0]
        level = self.level_var.get()
        if self.tweakbook is None:
            self.tweakbook = build_tweakbook(self.selected_games if self.selected_games else [game])
        ai.live_optimize(game, self.tweakbook, level, on_log=self.log)

    def download_ai(self):
        if ai.has_llm():
            messagebox.showinfo("IA", "O modelo de IA ja esta baixado.")
            return
        msg = ("O motor de IA (llama.cpp) ja vem embutido no NitroWin.\n\n"
               "Para ativar recomendacoes inteligentes, e necessario baixar apenas o\n"
               "modelo de IA (~490 MB, Qwen2.5-0.5B). Ele analisa seu hardware e guias\n"
               "da internet para sugerir ajustes de desempenho e graficos.\n\n"
               "O download e feito uma unica vez e fica salvo em %LOCALAPPDATA%\\\\NitroWin\\\\ai.\n\n"
               "Deseja baixar agora?")
        if not messagebox.askyesno("Baixar modelo de IA", msg):
            self.log("Download do modelo de IA cancelado pelo usuario.")
            return

        def worker():
            def on_progress(pct, downloaded, total):
                self.root.after(0, lambda: self.log(
                    "Progresso: " + str(pct) + "% (" + str(downloaded // (1024 * 1024))
                    + " MB / " + str(total // (1024 * 1024)) + " MB)"))

            def on_log(m):
                self.root.after(0, lambda m=m: self.log(m))

            ok = ai.setup_ai(on_log=on_log, on_progress=on_progress)
            if ok:
                self.root.after(0, lambda: messagebox.showinfo(
                    "IA", "Modelo de IA baixado e configurado com sucesso!"))
                self.root.after(0, self._update_ai_status)
            else:
                self.root.after(0, lambda: messagebox.showerror(
                    "IA", "Falha ao baixar o modelo. Verifique sua conexao."))

        def run_worker():
            self.root.after(0, lambda: self._set_busy(True))
            try:
                worker()
            finally:
                self.root.after(0, lambda: self._set_busy(False))

        threading.Thread(target=run_worker, daemon=True).start()

    def delete_ai(self):
        if not messagebox.askyesno("Apagar modelo de IA", "Remover o modelo de IA baixado?"):
            return
        ok = ai.delete_model(on_log=self.log)
        if ok:
            self._update_ai_status()
            messagebox.showinfo("IA", "Modelo de IA removido.")

    def toggle_assistant(self):
        if self.assistant_running:
            self.assistant.stop()
            self.assistant_running = False
            self.assistant_btn.config(text=" Assistente: OFF", fg=TEXT_MUT, bg=BG_PANEL)
        else:
            self.assistant.start()
            self.assistant_running = True
            self.assistant_btn.config(text=" Assistente: ON", fg=GREEN, bg=BG_PANEL)

    def revert(self):
        if self.win_backup_path and os.path.exists(self.win_backup_path):
            bk.restore_windows(self.win_backup_path)
            self.log("Windows restaurado do backup.")
        for g in self.selected_games:
            bk.restore_game(g)
            self.log("Jogo restaurado: " + g["name"])
        if self.tweakbook:
            self.tweakbook.restore()
            self.log("Ajustes de registro removidos.")
        messagebox.showinfo("NitroWin", "Alteracoes revertidas.")


def main():
    if getattr(sys, "frozen", False):
        os.chdir(os.path.dirname(sys.executable))
    else:
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    root = tk.Tk()
    app = WinOptApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
