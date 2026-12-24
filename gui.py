"""Interface gráfica (Tkinter) do NitroWin."""

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

from winopt import hardware as hw
from winopt import games as gm
from winopt.tweaks import build_tweakbook
from winopt import backup as bk
from winopt.websearch import search
from winopt import ai_advisor as ai


class WinOptApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NitroWin")
        self.root.geometry("860x700")
        self.hardware_info = None
        self.games = []
        self.selected_games = []
        self.tweakbook = None
        self.selected_level = "leve"
        self.win_backup_path = None
        self.create_widgets()

    def create_widgets(self):
        frm = ttk.Frame(self.root, padding=5)
        frm.pack(fill="x")
        ttk.Button(frm, text="Escanear hardware", command=self.scan_hardware).grid(row=0, column=0, padx=5)
        ttk.Button(frm, text="Detectar jogos", command=self.detect_games).grid(row=0, column=1, padx=5)
        ttk.Button(frm, text="Baixar modelo de IA (~490 MB)", command=self.download_ai).grid(row=0, column=2, padx=5)

        frm = ttk.Frame(self.root, padding=5)
        frm.pack(fill="x")
        ttk.Button(frm, text="Aplicar otimização", command=self.apply_optimization).grid(row=0, column=0, padx=5)
        ttk.Button(frm, text="Recomendação IA", command=self.ai_recommend).grid(row=0, column=1, padx=5)
        ttk.Button(frm, text="Otimizar e iniciar (ao vivo)", command=self.live_optimize).grid(row=0, column=2, padx=5)
        ttk.Button(frm, text="Pesquisar na internet", command=self.research).grid(row=0, column=3, padx=5)
        ttk.Button(frm, text="Revertar alterações", command=self.revert).grid(row=0, column=4, padx=5)

        frm = ttk.Frame(self.root, padding=5)
        frm.pack(fill="x")
        self.level_var = tk.StringVar(value="leve")
        for i, lv in enumerate(("leve", "equilibrado", "avancado")):
            ttk.Radiobutton(frm, text=lv.capitalize(), variable=self.level_var, value=lv).grid(row=0, column=i, padx=5)

        frm = ttk.Frame(self.root, padding=5)
        frm.pack(fill="both", expand=True)
        self.games_list = ttk.Listbox(frm, height=8)
        self.games_list.pack(side="left", fill="y", padx=5)
        self.text = scrolledtext.ScrolledText(frm, height=22)
        self.text.pack(side="right", fill="both", expand=True, padx=5)

    def log(self, msg):
        self.text.insert("end", msg + "\n")
        self.text.see("end")

    def scan_hardware(self):
        hw_info = hw.scan()
        self.hardware_info = hw_info
        self.log(f"Hardware: {hw_info}")

    def detect_games(self):
        self.games = gm.detect_games()
        for g in self.games:
            self.log(f"Jogo detectado: {g['name']} ({g['install_dir']})")
        self.games_list.delete(0, tk.END)
        for g in self.games:
            self.games_list.insert(tk.END, g["name"])

    def get_selected_games(self):
        sel = []
        for i in range(self.games_list.size()):
            if self.games_list.selection_includes(i):
                sel.append(self.games[i])
        return sel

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
        except Exception as e:
            self.log(f"Erro ao aplicar nível: {e}")
            messagebox.showerror("Erro", str(e))

    def ai_recommend(self):
        games = self.get_selected_games()
        game = games[0] if games else None
        results = search(f"{game['name'] if game else 'Windows'} otimização desempenho {(self.hardware_info or {}).get('gpus', [''])[0]}")
        rec = ai.recommend(self.hardware_info, game, results)
        self.log(rec)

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
            else:
                self.root.after(0, lambda: messagebox.showerror("IA", "Falha ao baixar o modelo. Verifique sua conexão."))

        threading.Thread(target=worker, daemon=True).start()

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


def main():
    root = tk.Tk()
    app = WinOptApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
