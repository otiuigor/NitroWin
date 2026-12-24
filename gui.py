"""Interface gráfica (Tkinter) do NitroWin."""

import os
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog, simpledialog

from winopt import hardware as hw
from winopt import games as gm
from winopt.tweaks import build_tweakbook
from winopt import backup as bk
from winopt.websearch import search
from winopt import ai_advisor as ai

# Paleta (estilo Local IA)
BG_ROOT = "#090d16"
BG_SIDEBAR = "#0e1422"
BG_CARD = "#131b2e"
BG_CARD_HOVER = "#19233c"
BG_INPUT = "#0b101d"
BORDER = "#23304d"
TEXT_MAIN = "#e2e8f0"
TEXT_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
ACCENT_STRONG = "#0284c7"
GREEN = "#22c55e"
YELLOW = "#eab308"
RED = "#ef4444"
PURPLE = "#a855f7"


class WinOptApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NitroWin")
        self.root.geometry("1120x760")
        self.root.configure(bg=BG_ROOT)
        self.hardware_info = None
        self.games = []
        self.selected_games = []
        self.tweakbook = None
        self.selected_level = "leve"
        self.win_backup_path = None
        self.current_section = None
        self.sections = {}
        self.assistant = ai.RealtimeAssistant(on_log=self._assistant_log)
        self.assistant_running = False
        self.setup_styles()
        self.create_layout()
        self.show_section("dashboard")
        self._update_ai_status()

    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(".", background=BG_ROOT, foreground=TEXT_MAIN, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG_ROOT)
        style.configure("Sidebar.TFrame", background=BG_SIDEBAR)
        style.configure("Card.TFrame", background=BG_CARD, relief="flat")
        style.configure("TLabel", background=BG_ROOT, foreground=TEXT_MAIN)
        style.configure("Muted.TLabel", background=BG_ROOT, foreground=TEXT_MUTED, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG_ROOT, foreground=TEXT_MAIN, font=("Segoe UI", 16, "bold"))
        style.configure("CardTitle.TLabel", background=BG_CARD, foreground=TEXT_MAIN, font=("Segoe UI", 12, "bold"))
        style.configure("TButton", background=BG_CARD, foreground=TEXT_MAIN, borderwidth=0, focusthickness=0, padding=8)
        style.map("TButton", background=[("active", BG_CARD_HOVER)])
        style.configure("Primary.TButton", background=ACCENT_STRONG, foreground="#ffffff", padding=10)
        style.map("Primary.TButton", background=[("active", ACCENT)])
        style.configure("Success.TButton", background=GREEN, foreground="#0b101d", padding=10)
        style.map("Success.TButton", background=[("active", "#16a34a")])
        style.configure("Danger.TButton", background=RED, foreground="#ffffff", padding=10)
        style.map("Danger.TButton", background=[("active", "#dc2626")])
        style.configure("TRadiobutton", background=BG_ROOT, foreground=TEXT_MAIN)
        style.configure("TEntry", fieldbackground=BG_INPUT, foreground=TEXT_MAIN, bordercolor=BORDER)
        style.configure("Vertical.TScrollbar", background=BG_CARD, troughcolor=BG_ROOT, arrowcolor=TEXT_MUTED)

    def create_layout(self):
        self.sidebar = ttk.Frame(self.root, style="Sidebar.TFrame", width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = ttk.Frame(self.sidebar, style="Sidebar.TFrame")
        brand.pack(fill="x", padx=12, pady=(16, 8))
        tk.Label(brand, text="NitroWin", bg=BG_SIDEBAR, fg=TEXT_MAIN, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(brand, text="Otimizador v0.0.4", bg=BG_SIDEBAR, fg=ACCENT, font=("Segoe UI", 9)).pack(anchor="w")

        nav_items = [
            ("dashboard", " Visão Geral"),
            ("hardware", " Hardware"),
            ("games", " Jogos"),
            ("optimize", " Otimização"),
            ("ai", " IA & Busca"),
        ]
        self._nav_buttons = {}
        for key, label in nav_items:
            btn = tk.Button(self.sidebar, text=label, anchor="w", font=("Segoe UI", 11),
                            bg=BG_SIDEBAR, fg=TEXT_MUTED, activebackground=BG_CARD, activeforeground=TEXT_MAIN,
                            relief="flat", bd=0, padx=16, pady=10, cursor="hand2",
                            command=lambda k=key: self.show_section(k))
            btn.pack(fill="x", pady=2)
            self._nav_buttons[key] = btn

        # assistente toggle no rodapé da sidebar
        self.assistant_btn = tk.Button(self.sidebar, text=" Assistente: OFF", anchor="w", font=("Segoe UI", 10, "bold"),
                                       bg=BG_SIDEBAR, fg=TEXT_MUTED, activebackground=BG_CARD, activeforeground=TEXT_MAIN,
                                       relief="flat", bd=0, padx=16, pady=10, cursor="hand2",
                                       command=self.toggle_assistant)
        self.assistant_btn.pack(side="bottom", fill="x", pady=(0, 4))
        tk.Label(self.sidebar, text="Motor IA: embutido", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=12, pady=(0, 8))

        self.main = ttk.Frame(self.root)
        self.main.pack(side="left", fill="both", expand=True)

        self.content = ttk.Frame(self.main)
        self.content.pack(fill="both", expand=True, padx=16, pady=16)

        log_frame = ttk.Frame(self.main)
        log_frame.pack(fill="x", padx=16, pady=(0, 12))
        tk.Label(log_frame, text="Log de atividade", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.text = scrolledtext.ScrolledText(log_frame, height=9, bg=BG_INPUT, fg=TEXT_MAIN,
                                            insertbackground=TEXT_MAIN, font=("Consolas", 9),
                                            relief="flat", borderwidth=1)
        self.text.pack(fill="x")

        self._build_dashboard()
        self._build_hardware()
        self._build_games()
        self._build_optimize()
        self._build_ai()

    def _card(self, parent, title=None):
        f = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        if title:
            tk.Label(f, text=title, bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        return f

    def _section_frame(self, key):
        f = ttk.Frame(self.content)
        self.sections[key] = f
        return f

    def show_section(self, key):
        for k, f in self.sections.items():
            f.pack_forget()
        self.sections[key].pack(fill="both", expand=True)
        self.current_section = key
        for k, btn in self._nav_buttons.items():
            btn.configure(bg=BG_CARD if k == key else BG_SIDEBAR,
                          fg=TEXT_MAIN if k == key else TEXT_MUTED)

    def log(self, msg):
        self.text.insert("end", msg + "\n")
        self.text.see("end")

    def _assistant_log(self, msg):
        self.root.after(0, lambda m=msg: self.log(m))

    def _update_ai_status(self):
        if ai.has_llm():
            self.ai_status_label.config(text="Motor: embutido (llama.cpp). Modelo: BAIXADO e pronto.", fg=GREEN)
            self.download_btn.config(state="disabled", bg="#334155", fg=TEXT_MUTED)
            self.delete_btn.config(state="normal")
        else:
            self.ai_status_label.config(text="Motor: embutido (llama.cpp). Modelo: NÃO baixado.", fg=YELLOW)
            self.download_btn.config(state="normal", bg=PURPLE, fg="#ffffff")
            self.delete_btn.config(state="disabled")

    # ---------- Dashboard ----------
    def _build_dashboard(self):
        f = self._section_frame("dashboard")
        tk.Label(f, text="Visão Geral", bg=BG_ROOT, fg=TEXT_MAIN, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Otimize seu Windows e seus jogos com segurança e reversibilidade.", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        card = self._card(f, "Hardware detectado")
        card.pack(fill="x", pady=6)
        self.hw_label = tk.Label(card, text="Clique em 'Escanear hardware' para detectar.", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 10), justify="left")
        self.hw_label.pack(anchor="w", padx=12, pady=(0, 10))

        card2 = self._card(f, "Ações rápidas")
        card2.pack(fill="x", pady=6)
        btns = tk.Frame(card2, bg=BG_CARD)
        btns.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(btns, text="Escanear hardware", bg=ACCENT_STRONG, fg="#fff", relief="flat", padx=12, pady=6, command=self.scan_hardware).pack(side="left", padx=(0, 8))
        tk.Button(btns, text="Detectar jogos", bg=BG_CARD_HOVER, fg=TEXT_MAIN, relief="flat", padx=12, pady=6, command=self.detect_games).pack(side="left", padx=(0, 8))
        tk.Button(btns, text="Revertar tudo", bg=RED, fg="#fff", relief="flat", padx=12, pady=6, command=self.revert).pack(side="left")

    # ---------- Hardware ----------
    def _build_hardware(self):
        f = self._section_frame("hardware")
        tk.Label(f, text="Hardware", bg=BG_ROOT, fg=TEXT_MAIN, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Varredura de CPU, RAM e GPU para ajustar a otimização.", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        card = self._card(f, "Detalhes")
        card.pack(fill="x", pady=6)
        self.hw_detail = tk.Label(card, text="Nenhum dado ainda.", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 10), justify="left")
        self.hw_detail.pack(anchor="w", padx=12, pady=(0, 10))
        tk.Button(card, text="Escanear novamente", bg=ACCENT_STRONG, fg="#fff", relief="flat", padx=12, pady=6, command=self.scan_hardware).pack(anchor="w", padx=12, pady=(0, 10))

    # ---------- Jogos ----------
    def _build_games(self):
        f = self._section_frame("games")
        tk.Label(f, text="Jogos", bg=BG_ROOT, fg=TEXT_MAIN, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Detectados automaticamente + adição manual por pasta.", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        card = self._card(f, "Lista de jogos")
        card.pack(fill="both", expand=True, pady=6)
        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.games_list = tk.Listbox(body, height=14, bg=BG_INPUT, fg=TEXT_MAIN, selectbackground=ACCENT_STRONG,
                                    relief="flat", borderwidth=0, font=("Segoe UI", 10))
        self.games_list.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(body, command=self.games_list.yview)
        sb.pack(side="left", fill="y")
        self.games_list.config(yscrollcommand=sb.set)

        actions = tk.Frame(card, bg=BG_CARD)
        actions.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(actions, text="Detectar automaticamente", bg=ACCENT_STRONG, fg="#fff", relief="flat", padx=10, pady=6, command=self.detect_games).pack(side="left", padx=(0, 6))
        tk.Button(actions, text="Adicionar manualmente (pasta)", bg=BG_CARD_HOVER, fg=TEXT_MAIN, relief="flat", padx=10, pady=6, command=self.add_game_manual).pack(side="left", padx=(0, 6))
        tk.Button(actions, text="Remover selecionado", bg=RED, fg="#fff", relief="flat", padx=10, pady=6, command=self.remove_game).pack(side="left")

    # ---------- Otimização ----------
    def _build_optimize(self):
        f = self._section_frame("optimize")
        tk.Label(f, text="Otimização", bg=BG_ROOT, fg=TEXT_MAIN, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Escolha o nível e aplique. Reversível a qualquer momento.", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        card = self._card(f, "Nível de pré-personalização")
        card.pack(fill="x", pady=6)
        lvl = tk.Frame(card, bg=BG_CARD)
        lvl.pack(fill="x", padx=12, pady=(0, 10))
        self.level_var = tk.StringVar(value="leve")
        for lv, desc in (("leve", "Leve — transparência + limpeza de inicializadores"),
                         ("equilibrado", "Equilibrado — + desativa fullscreen optimizations dos jogos"),
                         ("avancado", "Avançado — + prioridade alta nos processos dos jogos")):
            tk.Radiobutton(lvl, text=desc, variable=self.level_var, value=lv, bg=BG_CARD, fg=TEXT_MAIN,
                           selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN,
                           font=("Segoe UI", 10)).pack(anchor="w", pady=2)

        card2 = self._card(f, "Ações")
        card2.pack(fill="x", pady=6)
        acts = tk.Frame(card2, bg=BG_CARD)
        acts.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(acts, text="Aplicar otimização", bg=GREEN, fg="#0b101d", relief="flat", padx=14, pady=8, command=self.apply_optimization).pack(side="left", padx=(0, 8))
        tk.Button(acts, text="Otimizar com IA (testes)", bg=ACCENT_STRONG, fg="#fff", relief="flat", padx=14, pady=8, command=self.ai_optimize_game).pack(side="left", padx=(0, 8))
        tk.Button(acts, text="Otimizar e iniciar (ao vivo)", bg=BG_CARD_HOVER, fg=TEXT_MAIN, relief="flat", padx=14, pady=8, command=self.live_optimize).pack(side="left", padx=(0, 8))
        tk.Button(acts, text="Revertar alterações", bg=RED, fg="#fff", relief="flat", padx=14, pady=8, command=self.revert).pack(side="left", padx=(0, 8))

    # ---------- IA ----------
    def _build_ai(self):
        f = self._section_frame("ai")
        tk.Label(f, text="IA & Busca", bg=BG_ROOT, fg=TEXT_MAIN, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(f, text="Recomendações inteligentes e pesquisa automática na internet.", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        card = self._card(f, "Modelo de IA (local)")
        card.pack(fill="x", pady=6)
        self.ai_status_label = tk.Label(card, text="Motor: embutido (llama.cpp). Modelo: verificando...", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 10))
        self.ai_status_label.pack(anchor="w", padx=12, pady=(0, 8))
        btns = tk.Frame(card, bg=BG_CARD)
        btns.pack(fill="x", padx=12, pady=(0, 10))
        self.download_btn = tk.Button(btns, text="Baixar modelo de IA (~490 MB)", bg=PURPLE, fg="#fff", relief="flat", padx=12, pady=6, command=self.download_ai)
        self.download_btn.pack(side="left", padx=(0, 8))
        self.delete_btn = tk.Button(btns, text="Apagar modelo de IA", bg=RED, fg="#fff", relief="flat", padx=12, pady=6, command=self.delete_ai)
        self.delete_btn.pack(side="left")

        card2 = self._card(f, "Recomendação")
        card2.pack(fill="x", pady=6)
        tk.Button(card2, text="Gerar recomendação IA", bg=ACCENT_STRONG, fg="#fff", relief="flat", padx=12, pady=6, command=self.ai_recommend).pack(anchor="w", padx=12, pady=(0, 10))

    # ---------- Ações ----------
    def scan_hardware(self):
        hw_info = hw.scan()
        self.hardware_info = hw_info
        self.hw_label.config(text=self._hw_text(hw_info), fg=TEXT_MAIN)
        self.hw_detail.config(text=self._hw_text(hw_info), fg=TEXT_MAIN)
        self.log(f"Hardware: {hw_info}")

    def _hw_text(self, h):
        return (f"CPU: {h['cpu_cores']} núcleos / {h['cpu_threads']} threads\n"
                f"RAM: {h['ram_total_gb']} GB (livre {h['ram_free_gb']} GB)\n"
                f"GPU: {', '.join(h['gpus']) if h['gpus'] else 'não detectada'}")

    def detect_games(self):
        self.games = gm.detect_games()
        self.games_list.delete(0, tk.END)
        for g in self.games:
            self.games_list.insert(tk.END, g["name"])
            self.log(f"Jogo detectado: {g['name']} ({g['install_dir']})")
        self.log(f"{len(self.games)} jogos detectados.")

    def add_game_manual(self):
        folder = filedialog.askdirectory(title="Selecione a pasta do jogo")
        if not folder:
            return
        name = simpledialog.askstring("Nome do jogo", "Nome do jogo:", initialvalue=os.path.basename(folder))
        if not name:
            name = os.path.basename(folder)
        try:
            exes = [f for f in os.listdir(folder) if f.lower().endswith(".exe")]
        except OSError:
            exes = []
        game = {"name": name, "install_dir": folder, "exes": exes}
        self.games.append(game)
        self.games_list.insert(tk.END, name)
        self.log(f"Jogo adicionado manualmente: {name} ({folder}) — {len(exes)} executáveis.")

    def remove_game(self):
        sel = self.games_list.curselection()
        if not sel:
            return
        idx = sel[0]
        name = self.games_list.get(idx)
        del self.games[idx]
        self.games_list.delete(idx)
        self.log(f"Jogo removido: {name}")

    def get_selected_games(self):
        sel = self.games_list.curselection()
        return [self.games[i] for i in sel if i < len(self.games)]

    def apply_optimization(self):
        self.win_backup_path = bk.create_windows_backup()
        self.log(f"Backup do Windows criado: {self.win_backup_path}")
        self.selected_games = self.get_selected_games()
        level = self.level_var.get()
        if level in ("equilibrado", "avancado"):
            for g in self.selected_games:
                backup_dir = bk.ensure_game_backup(g)
                self.log(f"Backup do jogo criado: {g['name']} -> {backup_dir}")
        self.tweakbook = build_tweakbook(self.selected_games)
        try:
            self.tweakbook.apply_level(level)
            self.log(f"Nível aplicado: {level}")
            messagebox.showinfo("NitroWin", f"Otimização '{level}' aplicada com sucesso.")
        except Exception as e:
            self.log(f"Erro ao aplicar nível: {e}")
            messagebox.showerror("Erro", str(e))

    def ai_recommend(self):
        games = self.get_selected_games()
        game = games[0] if games else None
        self.log("Buscando guias na internet para o jogo selecionado...")
        try:
            results = search(f"{game['name'] if game else 'Windows'} best settings optimization {(self.hardware_info or {}).get('gpus', [''])[0]}")
            self.log(f"{len(results)} resultados encontrados.")
        except Exception as e:
            results = []
            self.log(f"Erro na busca: {e}")
        rec = ai.recommend(self.hardware_info, game, results, on_log=self.log)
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

        # janela de timer
        timer_win = tk.Toplevel(self.root)
        timer_win.title("Otimizando com IA")
        timer_win.geometry("320x160")
        timer_win.configure(bg=BG_ROOT)
        timer_win.transient(self.root)
        timer_win.grab_set()
        tk.Label(timer_win, text="Otimização por IA em andamento...", bg=BG_ROOT, fg=TEXT_MAIN, font=("Segoe UI", 12, "bold")).pack(pady=(16, 6))
        timer_label = tk.Label(timer_win, text="", bg=BG_ROOT, fg=ACCENT, font=("Segoe UI", 24, "bold"))
        timer_label.pack(pady=6)
        status_label = tk.Label(timer_win, text="Aguarde...", bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 9))
        status_label.pack(pady=4)

        def on_timer(seconds):
            self.root.after(0, lambda s=seconds: timer_label.config(text=f"{s}s" if s > 0 else "Concluído"))

        def worker():
            def on_log(m):
                self.root.after(0, lambda m=m: self.log(m))
            ai.ai_optimize_with_tests(self.hardware_info, game, self.tweakbook, level, on_log=on_log, on_timer=on_timer)
            self.root.after(0, lambda: timer_win.destroy())
            self.root.after(0, lambda: messagebox.showinfo("NitroWin", "Otimização por IA concluída."))

        threading.Thread(target=worker, daemon=True).start()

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
            messagebox.showinfo("IA", "O modelo de IA já está baixado.")
            return
        msg = (
            "O motor de IA (llama.cpp) já vem embutido no NitroWin.\n\n"
            "Para ativar recomendações inteligentes, é preciso baixar apenas o "
            "modelo de IA (~490 MB, Qwen2.5-0.5B). Ele analisa seu hardware e "
            "guias da internet para sugerir ajustes de desempenho e gráficos.\n\n"
            "O download é feito uma única vez e fica salvo em "
            "%LOCALAPPDATA%\\NitroWin\\ai.\n\n"
            "Deseja baixar agora?"
        )
        if not messagebox.askyesno("Baixar modelo de IA", msg):
            self.log("Download do modelo de IA cancelado pelo usuário.")
            return

        def worker():
            def on_progress(pct, downloaded, total):
                self.root.after(0, lambda: self.log(f"Progresso: {pct}% ({downloaded//(1024*1024)} MB / {total//(1024*1024)} MB)"))

            def on_log(m):
                self.root.after(0, lambda m=m: self.log(m))

            ok = ai.setup_ai(on_log=on_log, on_progress=on_progress)
            if ok:
                self.root.after(0, lambda: messagebox.showinfo("IA", "Modelo de IA baixado e configurado com sucesso!"))
                self.root.after(0, self._update_ai_status)
            else:
                self.root.after(0, lambda: messagebox.showerror("IA", "Falha ao baixar o modelo. Verifique sua conexão."))

        threading.Thread(target=worker, daemon=True).start()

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
            self.assistant_btn.config(text=" Assistente: OFF", fg=TEXT_MUTED, bg=BG_SIDEBAR)
        else:
            self.assistant.start()
            self.assistant_running = True
            self.assistant_btn.config(text=" Assistente: ON", fg=GREEN, bg=BG_SIDEBAR)

    def research(self):
        query = "otimização Windows 10 jogos desempenho"
        results = search(query)
        self.log(f"Resultados para: {query}")
        for r in results:
            self.log(f"- {r['title']} ({r['url']})")

    def revert(self):
        if self.win_backup_path and os.path.exists(self.win_backup_path):
            bk.restore_windows(self.win_backup_path)
            self.log("Windows restaurado do backup.")
        for g in self.selected_games:
            bk.restore_game(g)
            self.log(f"Jogo restaurado: {g['name']}")
        if self.tweakbook:
            self.tweakbook.restore()
            self.log("Ajustes de registro removidos.")
        messagebox.showinfo("NitroWin", "Alterações revertidas.")


def main():
    root = tk.Tk()
    app = WinOptApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
