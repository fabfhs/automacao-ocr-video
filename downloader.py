import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import yt_dlp
import json
import os
import threading
import re

# Arquivo que servirá como nosso "Banco de Dados"
BANCO_DE_DADOS = 'banco_videos.json'


def carregar_banco():
    if os.path.exists(BANCO_DE_DADOS):
        with open(BANCO_DE_DADOS, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def salvar_banco(dados):
    with open(BANCO_DE_DADOS, 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)


class DownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Gerenciador de Downloads TURBO - TV & Edição")
        self.root.geometry("950x600")

        self.db = carregar_banco()

        # Caminhos Padrão
        self.pasta_saida = tk.StringVar(value=r"D:\Videos_TV")
        self.pasta_prints = r"D:\Prints_Fabricio"

        # --- CONFIGURAÇÃO DA INTERFACE ---
        frame_top = tk.Frame(root, pady=10, padx=10)
        frame_top.pack(fill="x")

        tk.Label(frame_top, text="Link (Vídeo ou Playlist):").pack(side="left")
        self.entrada_url = tk.Entry(frame_top, width=50)
        self.entrada_url.pack(side="left", padx=10)

        tk.Button(frame_top, text="Adicionar à Lista", bg="blue", fg="white", command=self.iniciar_adicao).pack(
            side="left")

        # Contadores de Resumo
        frame_resumo = tk.Frame(root, pady=5, padx=10)
        frame_resumo.pack(fill="x")

        self.lbl_total = tk.Label(frame_resumo, text="Total: 0", font=("Arial", 9, "bold"), fg="black")
        self.lbl_total.pack(side="left", padx=10)

        self.lbl_baixados = tk.Label(frame_resumo, text="Baixados: 0", font=("Arial", 9, "bold"), fg="green")
        self.lbl_baixados.pack(side="left", padx=10)

        # Novo contador para os Prints!
        self.lbl_analisados = tk.Label(frame_resumo, text="Já Analisados: 0", font=("Arial", 9, "bold"), fg="purple")
        self.lbl_analisados.pack(side="left", padx=10)

        self.lbl_pendentes = tk.Label(frame_resumo, text="Pendentes: 0", font=("Arial", 9, "bold"), fg="orange")
        self.lbl_pendentes.pack(side="left", padx=10)

        self.lbl_erros = tk.Label(frame_resumo, text="Erros: 0", font=("Arial", 9, "bold"), fg="red")
        self.lbl_erros.pack(side="left", padx=10)

        # Tabela (Treeview)
        frame_tabela = tk.Frame(root, padx=10)
        frame_tabela.pack(fill="both", expand=True)

        colunas = ("id", "titulo", "status")
        self.tabela = ttk.Treeview(frame_tabela, columns=colunas, show="headings", selectmode="extended")
        self.tabela.heading("id", text="ID do Vídeo")
        self.tabela.heading("titulo", text="Título")
        self.tabela.heading("status", text="Status")

        self.tabela.column("id", width=100, anchor="center")
        self.tabela.column("titulo", width=500)
        self.tabela.column("status", width=200, anchor="center")
        self.tabela.pack(fill="both", expand=True)

        # Botões de Ação Inferiores
        frame_bottom = tk.Frame(root, pady=10, padx=10)
        frame_bottom.pack(fill="x")

        tk.Label(frame_bottom, text="Salvar em:").pack(side="left")
        tk.Entry(frame_bottom, textvariable=self.pasta_saida, state="readonly", width=30).pack(side="left", padx=5)
        tk.Button(frame_bottom, text="Mudar Pasta", command=self.escolher_pasta).pack(side="left")

        # Botões de Gerenciamento
        tk.Button(frame_bottom, text="Limpar Tudo", command=self.limpar_tudo, bg="red", fg="white").pack(side="right",
                                                                                                         padx=5)
        tk.Button(frame_bottom, text="Remover Selecionado", command=self.remover_selecionado).pack(side="right", padx=5)

        tk.Button(frame_bottom, text="Tentar Erros Novamente", command=self.reprocessar_erros, bg="orange",
                  fg="black").pack(side="right", padx=15)

        self.btn_baixar = tk.Button(frame_bottom, text="Baixar Pendentes (Modo Turbo)", bg="green", fg="white",
                                    font=("Arial", 10, "bold"), command=self.iniciar_download)
        self.btn_baixar.pack(side="right", padx=5)

        self.atualizar_tabela()

    def obter_ids_ja_analisados(self):
        # Varre a pasta de prints e extrai o ID de dentro dos colchetes [ ]
        ids_impressos = set()
        if os.path.exists(self.pasta_prints):
            for arquivo in os.listdir(self.pasta_prints):
                if arquivo.lower().endswith(('.jpg', '.png')):
                    # A mágica do regex: procura o que está entre [ e ]
                    match = re.search(r'\[(.*?)\]', arquivo)
                    if match:
                        ids_impressos.add(match.group(1))
        return ids_impressos

    def atualizar_contadores(self):
        total = len(self.db)
        baixados = sum(1 for v in self.db.values() if v['status'] == 'Baixado')
        erros = sum(1 for v in self.db.values() if v['status'] == 'Erro')
        analisados = sum(1 for v in self.db.values() if 'Print OK' in v['status'])

        pendentes = total - baixados - erros - analisados

        self.lbl_total.config(text=f"Total: {total}")
        self.lbl_baixados.config(text=f"Baixados: {baixados}")
        self.lbl_analisados.config(text=f"Já Analisados: {analisados}")
        self.lbl_pendentes.config(text=f"Pendentes: {pendentes}")
        self.lbl_erros.config(text=f"Erros: {erros}")

    def escolher_pasta(self):
        pasta = filedialog.askdirectory()
        if pasta:
            self.pasta_saida.set(pasta)

    def atualizar_tabela(self):
        for item in self.tabela.get_children():
            self.tabela.delete(item)

        for video_id, info in self.db.items():
            self.tabela.insert("", "end", iid=video_id, values=(video_id, info['titulo'], info['status']))

        self.atualizar_contadores()

    def iniciar_adicao(self):
        url = self.entrada_url.get().strip()
        if not url: return

        self.entrada_url.delete(0, tk.END)
        threading.Thread(target=self.adicionar_url, args=(url,), daemon=True).start()

    def adicionar_url(self, url):
        ydl_opts = {
            'extract_flat': True,
            'quiet': True,
            'http_headers': {'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8'}
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                videos = info['entries'] if 'entries' in info else [info]

                # Lê a pasta D:\Prints_Fabricio antes de adicionar os vídeos
                ids_impressos = self.obter_ids_ja_analisados()

                novos = 0
                for video in videos:
                    if not video: continue
                    v_id = video.get('id')
                    titulo = video.get('title', 'Sem título')

                    if v_id and v_id not in self.db:
                        # Cruza a informação da playlist com o que já foi achado pelo Caçador
                        if v_id in ids_impressos:
                            status_inicial = 'Já Analisado (Print OK)'
                        else:
                            status_inicial = 'Pendente'
                            novos += 1

                        self.db[v_id] = {
                            'url': video.get('url', f"https://www.youtube.com/watch?v={v_id}"),
                            'titulo': titulo,
                            'status': status_inicial
                        }

                salvar_banco(self.db)
                self.root.after(0, self.atualizar_tabela)

        except Exception as e:
            print(f"Erro ao adicionar URL: {e}")

    def remover_selecionado(self):
        selecionados = self.tabela.selection()
        if not selecionados: return
        for v_id in selecionados:
            if v_id in self.db: del self.db[v_id]
        salvar_banco(self.db)
        self.atualizar_tabela()

    def limpar_tudo(self):
        if messagebox.askyesno("Confirmar", "Apagar TODOS os vídeos da lista?"):
            self.db.clear()
            salvar_banco(self.db)
            self.atualizar_tabela()

    def reprocessar_erros(self):
        mudou = False
        for v_id, info in self.db.items():
            if info['status'] == 'Erro':
                self.db[v_id]['status'] = 'Pendente'
                mudou = True

        if mudou:
            salvar_banco(self.db)
            self.atualizar_tabela()
            messagebox.showinfo("Sucesso",
                                "Vídeos com erro foram marcados como Pendentes. Clique em Baixar para tentar novamente.")
        else:
            messagebox.showinfo("Aviso", "Não há vídeos com Erro na lista.")

    def iniciar_download(self):
        self.btn_baixar.config(state="disabled", text="Processando...")
        threading.Thread(target=self.processar_downloads, daemon=True).start()

    def processar_downloads(self):
        pasta = self.pasta_saida.get()
        os.makedirs(pasta, exist_ok=True)

        pendentes = {k: v for k, v in self.db.items() if v['status'] == 'Pendente'}

        for v_id, info in pendentes.items():
            url = info['url']

            self.db[v_id]['status'] = 'Preparando...'
            self.root.after(0, lambda vid=v_id: self.tabela.set(vid, "status", "Preparando..."))

            def hook_progresso(d):
                if d['status'] == 'downloading':
                    porcentagem_suja = d.get('_percent_str', '0%')
                    porcentagem_limpa = re.sub(r'\x1b\[[0-9;]*m', '', porcentagem_suja).strip()
                    texto = f"Baixando... {porcentagem_limpa}"

                    if self.db[v_id]['status'] != texto:
                        self.db[v_id]['status'] = texto
                        self.root.after(0, lambda vid=v_id, st=texto: self.tabela.set(vid, "status", st))

            ydl_opts = {
                'format': 'bv/b',
                'outtmpl': os.path.join(pasta, '%(title)s [%(id)s].%(ext)s'),
                'quiet': True,
                'no_warnings': True,
                'concurrent_fragment_downloads': 10,
                'http_headers': {'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8'},
                'progress_hooks': [hook_progresso]
            }

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                self.db[v_id]['status'] = 'Baixado'
                self.root.after(0, lambda vid=v_id: self.tabela.set(vid, "status", "Baixado"))

            except Exception as e:
                print(f"Erro ao baixar {info['titulo']}: {e}")
                self.db[v_id]['status'] = 'Erro'
                self.root.after(0, lambda vid=v_id: self.tabela.set(vid, "status", "Erro"))

            salvar_banco(self.db)
            self.root.after(0, self.atualizar_contadores)

        self.root.after(0, lambda: self.btn_baixar.config(state="normal", text="Baixar Pendentes (Modo Turbo)"))


if __name__ == "__main__":
    root = tk.Tk()
    app = DownloaderApp(root)
    root.mainloop()