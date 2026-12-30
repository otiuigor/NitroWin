"""Painel de jogos. A arte vetorial e os controles funcionam sem acesso à rede."""
import math
import tkinter as tk
from tkinter import scrolledtext

BG_ROOT, BG_PANEL, BG_CARD, BG_CARD_H = "#0c0d14", "#12131e", "#181a28", "#282b40"
BG_INPUT, BORDER, TEXT_MAIN, TEXT_MUT = "#10111b", "#2e3144", "#f5f5ff", "#abb0c9"
ACCENT, ACCENT_D, ACCENT_STRONG = "#92f6d4", "#5443ba", "#654acf"
GREEN, RED_D, PURPLE = ACCENT, "#a33152", "#644bcd"
FONT, FONT_BOLD = ("Segoe UI", -14), ("Segoe UI", -14, "bold")
FONT_H1, FONT_H2, FONT_MONO = ("Segoe UI", -25, "bold"), ("Segoe UI", -17, "bold"), ("Consolas", -13)


def button(parent, label, command, *, primary=False, quiet=False):
    bg = ACCENT if primary else BG_CARD if quiet else BG_CARD_H
    fg = BG_ROOT if primary else TEXT_MAIN
    b = tk.Button(parent, text=label, command=command, bg=bg, fg=fg, bd=0,
                  activebackground="#baffeb" if primary else ACCENT_D,
                  activeforeground=fg, disabledforeground="#878ba3", relief="flat",
                  cursor="hand2", padx=14, pady=9, font=FONT_BOLD)
    b.bind("<Enter>", lambda _: b.configure(bg=b.cget("activebackground")) if b["state"] == "normal" else None)
    b.bind("<Leave>", lambda _: b.configure(bg=bg))
    return b


def banner(parent):
    """Ilustração vetorial redimensionável, sem arquivos externos."""
    c = tk.Canvas(parent, height=156, bg="#201b3d", highlightthickness=0)
    c.pack(fill="x", pady=(0, 16))

    def draw(event):
        w, h = event.width, event.height
        if w < 50:
            return
        c.delete("all")
        for x in range(0, w, 5):
            f = x / w
            color = "#%02x%02x%02x" % (29+int(44*f), 25+int(18*f), 53+int(107*f))
            c.create_rectangle(x, 0, x+5, h, width=0, fill=color)
        if h<120:
            c.create_text(26,h//2,anchor="w",text="Central de jogos",font=("Segoe UI",-29,"bold"),fill=TEXT_MAIN)
            c.create_text(w-28,h//2,anchor="e",text="N I T R O   /   G A M I N G",font=FONT_BOLD,fill=ACCENT)
            return
        for i in range(22):
            x = w - 550 + 33*i
            c.create_line(x, h, x+130, 0, fill="#524397", width=1)
        for i in range(14):
            y = (17*i+11) % 150
            c.create_line(w-530+i*13, y, w-350+i*13, y, fill=["#6847bb", "#8675e5", "#5444ae"][i%3], width=2)
        # Silhueta em perspectiva, com reflexos e rodas independentes.
        left = w-432
        def shape(fill, *coords):
            c.create_polygon(*[v if i%2 else left+v for i, v in enumerate(coords)], fill=fill)
        c.create_oval(left, 116, left+411, 146, fill="#191632", outline="")
        shape("#130e23", 5,97, 26,72, 107,62, 164,31, 258,31, 325,64, 384,75, 403,113, 392,124, 26,125)
        shape("#9064fb", 6,92, 26,72, 118,55, 159,31, 240,27, 272,34, 330,64, 384,75, 395,96, 288,87, 122,105)
        shape("#c0afff", 23,74, 124,53, 159,31, 240,27, 274,34, 323,60, 266,39, 176,37, 114,65)
        shape("#211d42", 128,64, 175,37, 200,35, 184,64)
        shape("#101727", 191,64, 208,35, 259,38, 313,64)
        shape("#484677", 210,39, 254,40, 305,62, 255,52)
        shape("#e0d6ff", 310,64, 328,63, 385,75, 388,80)
        shape("#492494", 9,91, 166,83, 263,78, 149,110, 17,119)
        shape("#7855ee", 109,88, 266,75, 223,104, 122,117)
        shape("#201943", 149,115, 267,86, 254,112)
        shape(ACCENT, 119,120, 261,112, 237,119)
        shape("#090c16", 328,95, 397,91, 401,112, 343,114)
        shape(ACCENT, 329,81, 392,84, 384,90, 350,89)
        shape("#ff738f", 8,85, 50,82, 38,89, 8,91)
        shape("#100f1f", 26,76, 11,49, 19,49, 39,75)
        shape("#b1a1ff", 0,46, 82,46, 55,51, 0,51)
        for center in (76, 300):
            x, y = left+center, 111
            for radius, color in [(33,"#0c0c1c"),(24,"#6c64a0"),(21,"#211d36"),(6,ACCENT)]:
                c.create_oval(x-radius,y-radius,x+radius,y+radius,outline="",fill=color)
            for i in range(8):
                angle = i*math.pi/4
                c.create_line(x+7*math.cos(angle), y+7*math.sin(angle),
                              x+20*math.cos(angle+.23), y+20*math.sin(angle+.23), fill="#aaa1db",width=3)
        for y, text, font, color in [
                (31, "N I T R O   /   G A M I N G", ("Segoe UI", -12, "bold"), ACCENT),
                (74, "Central de jogos", ("Segoe UI", -36, "bold"), TEXT_MAIN),
                (117, "Escolha um jogo e ajuste o desempenho do seu PC.", FONT, "#d9d7ef")]:
            c.create_text(26,y,anchor="w",text=text,font=font,fill=color)
    c.bind("<Configure>", draw)
    return c


class DashboardMixin:
    def create_layout(self):
        bar = tk.Frame(self.root, bg=BG_PANEL)
        bar.pack(fill="x")
        mark = tk.Canvas(bar, width=35, height=34, bg=BG_PANEL, highlightthickness=0)
        mark.pack(side="left", padx=(24,6),pady=15)
        mark.create_polygon(0,29,9,5,16,5,21,18,26,5,34,5,25,29,18,29,13,16,8,29,fill=ACCENT)
        tk.Label(bar,text="NITRO",font=("Segoe UI",-19,"bold"),fg=TEXT_MAIN,bg=BG_PANEL).pack(side="left")
        tk.Label(bar,text="WIN",font=("Segoe UI",-19,"bold"),fg=ACCENT,bg=BG_PANEL).pack(side="left",padx=(0,32))
        self._nav_buttons = {}
        for key, label in (("jogos","Jogos"),("optimize","Windows"),("ai","Inteligência artificial")):
            nav = tk.Button(bar,text=label,command=lambda k=key:self.show_section(k),font=FONT_BOLD,
                            bd=0,padx=17,pady=9,cursor="hand2",activebackground=BG_CARD_H,
                            activeforeground=ACCENT,relief="flat")
            nav.pack(side="left",padx=3)
            self._nav_buttons[key] = nav
        button(bar,"Sair",self.quit_app,quiet=True).pack(side="right",padx=(6,22))
        self.assistant_btn = tk.Button(bar,text="Assistente desligado",bg=BG_PANEL,fg=TEXT_MUT,relief="flat",
                                       font=FONT_BOLD,bd=0,cursor="hand2",activebackground=BG_CARD_H,
                                       activeforeground=ACCENT,command=lambda:self._run(self.toggle_assistant))
        self.assistant_btn.pack(side="right",padx=8)
        self.main = tk.Frame(self.root,bg=BG_ROOT)
        self.main.pack(fill="both",expand=True,padx=24,pady=(18,12))
        footer = tk.Frame(self.main,bg=BG_ROOT)
        footer.pack(side="bottom",fill="x",pady=(10,0))
        self.details = button(footer,"Atividade  ▴",self.toggle_log,quiet=True)
        self.details.pack(side="left")
        self.last_log = tk.Label(footer,text="Pronto",font=FONT,fg=TEXT_MUT,bg=BG_ROOT,anchor="w")
        self.last_log.pack(side="left",fill="x",expand=True,padx=12)
        self.text = scrolledtext.ScrolledText(self.main,height=5,bg=BG_INPUT,fg=TEXT_MAIN,
                                              insertbackground=ACCENT,font=FONT_MONO,relief="flat",bd=0)
        self.busy_frame = tk.Frame(self.main,bg=BG_ROOT)
        self.busy_label = tk.Label(self.busy_frame,text="Processando…",bg=BG_ROOT,fg=TEXT_MUT,font=FONT)
        self.busy_label.pack(side="left")
        from tkinter import ttk
        self.busy_bar = ttk.Progressbar(self.busy_frame,mode="indeterminate",length=300)
        self.busy_bar.pack(side="left",padx=12)
        self.content = tk.Frame(self.main,bg=BG_ROOT)
        self.content.pack(fill="both",expand=True)
        self._build_jogos()
        self._build_windows()
        self._build_ai()

    def show_section(self, key):
        for f in self.sections.values():
            f.pack_forget()
        self.sections[key].pack(fill="both",expand=True)
        self.current_section = key
        for k, btn in self._nav_buttons.items():
            btn.configure(bg=BG_CARD_H if k==key else BG_PANEL,fg=ACCENT if k==key else TEXT_MUT)

    def toggle_log(self):
        if self.text.frame.winfo_manager():
            self.text.pack_forget()
            self.banner.configure(height=156)
            self.details.configure(text="Atividade  ▴")
        else:
            self.banner.configure(height=100)
            self.text.configure(height=3)
            self.text.pack(side="bottom",fill="x",before=self.content)
            self.text.see("end")
            self.details.configure(text="Atividade  ▾")

    def quit_app(self):
        if self.assistant_running:
            self.assistant.stop()
        self.tray.stop()
        self.root.destroy()

    def _build_jogos(self):
        section = self._section_frame("jogos")
        self.banner = banner(section)
        stats = tk.Frame(section,bg=BG_ROOT)
        stats.pack(fill="x",pady=(0,16))
        self.stats = []
        for i, label in enumerate(("PROCESSADOR", "MEMÓRIA RAM", "PLACA DE VÍDEO")):
            stats.columnconfigure(i,weight=(4 if i==2 else 3),uniform="stats")
            card = tk.Frame(stats,bg=BG_CARD)
            card.grid(row=0,column=i,sticky="nsew",padx=(0,12 if i<2 else 0))
            tk.Label(card,text=label,font=("Segoe UI",-11,"bold"),bg=BG_CARD,fg=TEXT_MUT).pack(anchor="w",padx=15,pady=(9,0))
            value = tk.Label(card,text="Lendo hardware…",anchor="w",font=FONT_BOLD,bg=BG_CARD,fg=TEXT_MAIN)
            value.pack(fill="x",padx=15,pady=(2,10))
            self.stats.append(value)
        body = tk.Frame(section,bg=BG_ROOT)
        body.pack(fill="both",expand=True)
        body.grid_rowconfigure(0,weight=1)
        for i in range(2):
            body.grid_columnconfigure(i,weight=3-i,uniform="panes")
        library = tk.Frame(body,bg=BG_CARD)
        library.grid(row=0,column=0,sticky="nsew",padx=(0,14))
        top = tk.Frame(library,bg=BG_CARD)
        top.pack(fill="x",padx=18,pady=(14,10))
        tk.Label(top,text="Biblioteca",font=FONT_H2,bg=BG_CARD,fg=TEXT_MAIN).pack(side="left")
        self.count_label=tk.Label(top,font=FONT,bg=BG_CARD,fg=TEXT_MUT)
        self.count_label.pack(side="left",padx=8)
        self.remove_btn=button(top,"Remover da lista",lambda:self._run(self.remove_game),quiet=True)
        self.remove_btn.pack(side="right")
        controls = tk.Frame(library,bg=BG_CARD)
        controls.pack(side="bottom",fill="x",padx=18,pady=14)
        for i,(label,fn) in enumerate((("Detectar jogos",self.detect_games),("+  Adicionar jogo",self.add_game_manual))):
            controls.columnconfigure(i,weight=1,uniform="games")
            button(controls,label,lambda f=fn:self._run(f),primary=i==0).grid(row=0,column=i,sticky="ew",padx=(0,8 if not i else 0))
        track = tk.Frame(library,bg=BG_INPUT)
        track.pack(fill="both",expand=True,padx=18)
        self.games_list=tk.Listbox(track,bg=BG_INPUT,fg=TEXT_MAIN,relief="flat",bd=0,font=FONT,
                                   highlightthickness=0,selectbackground=ACCENT_D,selectforeground=TEXT_MAIN,
                                   exportselection=False,activestyle="none")
        scroll=tk.Scrollbar(track,command=self.games_list.yview)
        self.games_list.config(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.games_list.pack(side="left",fill="both",expand=True,padx=12,pady=10)
        self.empty=tk.Label(track,text="Nenhum jogo na lista\nDetecte os jogos instalados ou adicione uma pasta.",
                            justify="center",font=FONT,fg=TEXT_MUT,bg=BG_INPUT)
        self.games_list.bind("<<ListboxSelect>>",lambda _:self.sync_library())
        side = tk.Frame(body,bg=BG_CARD)
        side.grid(row=0,column=1,sticky="nsew")
        tk.Label(side,text="Desempenho",font=FONT_H2,bg=BG_CARD,fg=TEXT_MAIN).pack(anchor="w",padx=20,pady=(20,10))
        self.selected_label=tk.Label(side,font=FONT_BOLD,bg=BG_CARD,fg=ACCENT,justify="left",anchor="w")
        self.selected_label.pack(fill="x",padx=20)
        self.game_buttons=[]
        for label,fn,detail in (("Otimizar com IA",self.ai_optimize_game,"Executa o jogo e mede a fluidez."),
                                ("Otimizar e iniciar",self.live_optimize,"Ajusta o desempenho durante a partida.")):
            b=button(side,label,lambda f=fn:self._run(f))
            b.pack(fill="x",padx=20,pady=(18,3))
            tk.Label(side,text=detail,font=FONT,bg=BG_CARD,fg=TEXT_MUT).pack(anchor="w",padx=20)
            self.game_buttons.append(b)
        self.sync_library()

    def sync_library(self):
        count=len(self.games)
        self.count_label.configure(text=str(count))
        if count:
            self.empty.place_forget()
        else:
            self.empty.place(relx=.5,rely=.5,anchor="center")
        selected=self.get_selected_games()
        self.selected_label.configure(text=selected[0]["name"] if selected else "Selecione um jogo na biblioteca")
        for b in [self.remove_btn,*self.game_buttons]:
            b.configure(state="normal" if selected else "disabled")
