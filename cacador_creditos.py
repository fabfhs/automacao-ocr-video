import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import cv2
import pytesseract
import os
import threading
import time
import json
from datetime import datetime
from PIL import Image, ImageTk

# ==========================================
# CONFIGURAÇÃO TESSERACT
# ==========================================
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

BANCO_CACADOR = 'banco_cacador.json'


def carregar_banco():
    if os.path.exists(BANCO_CACADOR):
        with open(BANCO_CACADOR, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def salvar_banco(dados):
    with open(BANCO_CACADOR, 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)


class CacadorCreditosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Caçador de Créditos OCR - Versão PRO")
        self.root.geometry("1000x700")

        self.db = carregar_banco()
        self.imagem_atual = None

        # Variáveis de Caminho e Configuração
        self.pasta_entrada = tk.StringVar(value=r"D:\Videos_TV")
        self.pasta_saida = tk.StringVar(value=r"D:\Prints_Fabricio")
        self.reanalisar_var = tk.BooleanVar(value=False)
        self.qualidade_var = tk.StringVar(value="50%")  # Qualidade Padrão

        # --- CRIANDO AS ABAS ---
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.aba_esteira = ttk.Frame(self.notebook)
        self.aba_insights = ttk.Frame(self.notebook)

        self.notebook.add(self.aba_esteira, text="🎥 Esteira de Análise")
        self.notebook.add(self.aba_insights, text="📊 Insights & Métricas")

        self.construir_aba_esteira()
        self.construir_aba_insights()

        self.sincronizar_pasta_com_banco()

    def construir_aba_esteira(self):
        frame_pastas = tk.Frame(self.aba_esteira, pady=5)
        frame_pastas.pack(fill="x")

        tk.Label(frame_pastas, text="Pasta Entrada (Vídeos):", font=("Arial", 9, "bold")).grid(row=0, column=0,
                                                                                               sticky="w")
        tk.Entry(frame_pastas, textvariable=self.pasta_entrada, state="readonly", width=45).grid(row=0, column=1,
                                                                                                 padx=5, pady=2)
        tk.Button(frame_pastas, text="Mudar", command=lambda: self.escolher_pasta(self.pasta_entrada)).grid(row=0,
                                                                                                            column=2)

        tk.Label(frame_pastas, text="Pasta Saída (Prints):", font=("Arial", 9, "bold")).grid(row=1, column=0,
                                                                                             sticky="w")
        tk.Entry(frame_pastas, textvariable=self.pasta_saida, state="readonly", width=45).grid(row=1, column=1, padx=5,
                                                                                               pady=2)
        tk.Button(frame_pastas, text="Mudar", command=lambda: self.escolher_pasta(self.pasta_saida)).grid(row=1,
                                                                                                          column=2)

        # Nova linha de opções com Qualidade e Forçar Análise
        frame_opcoes = tk.Frame(self.aba_esteira)
        frame_opcoes.pack(fill="x", pady=5)

        tk.Checkbutton(frame_opcoes, text="Forçar re-análise de vídeos já marcados como 'Analisado'",
                       variable=self.reanalisar_var).pack(side="left", padx=5)

        tk.Label(frame_opcoes, text="Qualidade OCR (Velocidade):", font=("Arial", 9, "bold")).pack(side="left",
                                                                                                   padx=(20, 5))
        combo_qual = ttk.Combobox(frame_opcoes, textvariable=self.qualidade_var, values=["25%", "50%", "75%", "100%"],
                                  state="readonly", width=8)
        combo_qual.pack(side="left")

        # Painel Central
        frame_central = tk.Frame(self.aba_esteira)
        frame_central.pack(fill="both", expand=True, pady=5)

        frame_tabela = tk.Frame(frame_central)
        frame_tabela.pack(side="left", fill="both", expand=True)

        colunas = ("video", "status")
        self.tabela = ttk.Treeview(frame_tabela, columns=colunas, show="headings", height=8)

        # MÁGICA DA ORDENAÇÃO NOS CABEÇALHOS
        self.tabela.heading("video", text="Nome do Vídeo ↕", command=lambda: self.ordenar_coluna("video", False))
        self.tabela.heading("status", text="Tag de Status ↕", command=lambda: self.ordenar_coluna("status", False))

        self.tabela.column("video", width=300)
        self.tabela.column("status", width=350)
        self.tabela.pack(fill="both", expand=True)

        frame_thumb = tk.Frame(frame_central, width=320, height=200, bg="black")
        frame_thumb.pack(side="right", padx=10, fill="y")
        frame_thumb.pack_propagate(False)

        tk.Label(frame_thumb, text="Visor da Esteira", bg="black", fg="white").pack(pady=5)
        self.label_thumb = tk.Label(frame_thumb, bg="gray")
        self.label_thumb.pack(expand=True)

        self.btn_iniciar = tk.Button(self.aba_esteira, text="🚀 INICIAR CAÇADA", bg="darkred", fg="white",
                                     font=("Arial", 12, "bold"), command=self.iniciar_processamento)
        self.btn_iniciar.pack(pady=5, fill="x")

        self.log_text = scrolledtext.ScrolledText(self.aba_esteira, height=8, bg="black", fg="lightgreen",
                                                  font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)

    def ordenar_coluna(self, col, reverse):
        # Puxa tudo que está na tabela e organiza alfabeticamente
        l = [(self.tabela.set(k, col), k) for k in self.tabela.get_children('')]
        l.sort(reverse=reverse)

        # Move os itens na interface
        for index, (val, k) in enumerate(l):
            self.tabela.move(k, '', index)

        # Troca a direção (Crescente <-> Decrescente) pro próximo clique
        self.tabela.heading(col, command=lambda: self.ordenar_coluna(col, not reverse))

    def construir_aba_insights(self):
        tk.Label(self.aba_insights, text="Métricas de Desempenho do Robô", font=("Arial", 16, "bold")).pack(pady=20)

        frame_cards = tk.Frame(self.aba_insights)
        frame_cards.pack(fill="x", padx=50)

        self.lbl_media_video = tk.Label(frame_cards, text="--\nTempo médio por Vídeo", font=("Arial", 12), bg="#e0e0e0",
                                        width=30, height=4, relief="ridge")
        self.lbl_media_video.pack(side="left", padx=20, expand=True)

        self.lbl_media_minuto = tk.Label(frame_cards, text="--\nTempo de Análise por Min. de Vídeo", font=("Arial", 12),
                                         bg="#e0e0e0", width=30, height=4, relief="ridge")
        self.lbl_media_minuto.pack(side="right", padx=20, expand=True)

        tk.Button(self.aba_insights, text="🔄 Atualizar Métricas", font=("Arial", 10),
                  command=self.atualizar_insights).pack(pady=30)

        self.atualizar_insights()

    def atualizar_insights(self):
        total_videos = 0
        total_tempo_analise = 0
        total_duracao_video = 0

        for info in self.db.values():
            if "Analisado" in info.get("status", ""):
                total_videos += 1
                total_tempo_analise += info.get("tempo_analise", 0)
                total_duracao_video += info.get("duracao_video", 0)

        if total_videos > 0:
            media_video = total_tempo_analise / total_videos
            min_v, seg_v = divmod(int(media_video), 60)
            texto_video = f"{min_v}m {seg_v}s" if min_v > 0 else f"{int(media_video)} segundos"

            minutos_totais_video = total_duracao_video / 60
            if minutos_totais_video > 0:
                media_minuto = total_tempo_analise / minutos_totais_video
                min_m, seg_m = divmod(int(media_minuto), 60)
                texto_minuto = f"{min_m}m {seg_m}s de processamento\npara cada 1 min de vídeo"
            else:
                texto_minuto = "N/A"

            self.lbl_media_video.config(text=f"{texto_video}\n(Média de tempo gasto por vídeo analisado)", fg="blue")
            self.lbl_media_minuto.config(text=f"{texto_minuto}\n(Custo de tempo x Tamanho do vídeo)", fg="green")
        else:
            self.lbl_media_video.config(text="Sem dados suficientes\nTempo médio por Vídeo", fg="black")
            self.lbl_media_minuto.config(text="Sem dados suficientes\nTempo de Análise por Min. de Vídeo", fg="black")

    def sincronizar_pasta_com_banco(self):
        for item in self.tabela.get_children():
            self.tabela.delete(item)

        entrada = self.pasta_entrada.get()
        if os.path.exists(entrada):
            formatos = ('.mp4', '.mkv', '.avi', '.mov', '.ts', '.webm')
            videos_na_pasta = [v for v in os.listdir(entrada) if v.lower().endswith(formatos)]

            for v in videos_na_pasta:
                if v not in self.db:
                    self.db[v] = {"status": "A ser analisado", "duracao_video": 0, "tempo_analise": 0}

            salvar_banco(self.db)

        for v, info in self.db.items():
            self.tabela.insert("", "end", iid=v, values=(v, info["status"]))

    def atualizar_imagem_interface(self, frame_cv2):
        rgb_image = cv2.cvtColor(frame_cv2, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_image)
        pil_image.thumbnail((300, 200), Image.Resampling.LANCZOS)

        self.imagem_atual = ImageTk.PhotoImage(pil_image)
        self.label_thumb.config(image=self.imagem_atual)

    def log(self, mensagem):
        self.log_text.insert(tk.END, mensagem + "\n")
        self.log_text.see(tk.END)
        try:
            with open("historico_logs_cacador.txt", "a", encoding="utf-8") as f:
                agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                if not mensagem.startswith("-") and not mensagem.startswith("="):
                    f.write(f"[{agora}] {mensagem}\n")
        except:
            pass

    def escolher_pasta(self, variavel_pasta):
        pasta = filedialog.askdirectory()
        if pasta:
            variavel_pasta.set(pasta)
            if variavel_pasta == self.pasta_entrada:
                self.sincronizar_pasta_com_banco()

    def iniciar_processamento(self):
        self.sincronizar_pasta_com_banco()
        if messagebox.askyesno("Atenção",
                               "O robô começará a varredura.\nVídeos COM correspondência serão EXCLUÍDOS do HD.\nVídeos SEM correspondência serão MANTIDOS.\nDeseja continuar?"):
            self.btn_iniciar.config(state="disabled", text="Processando...")
            threading.Thread(target=self.processar_videos, daemon=True).start()

    def processar_videos(self):
        entrada = self.pasta_entrada.get()
        saida = self.pasta_saida.get()
        os.makedirs(saida, exist_ok=True)

        # Pega a % da interface e transforma em fator matemático (Ex: "50%" vira 0.5)
        fator_str = self.qualidade_var.get().replace("%", "")
        fator_qualidade = int(fator_str) / 100.0

        formatos = ('.mp4', '.mkv', '.avi', '.mov', '.ts', '.webm')
        videos = [v for v in os.listdir(entrada) if v.lower().endswith(formatos)]

        if not videos:
            self.log("Nenhum vídeo pendente encontrado fisicamente na pasta.")
            self.root.after(0, lambda: self.btn_iniciar.config(state="normal", text="🚀 INICIAR CAÇADA"))
            return

        self.log(f"\n🎬 Iniciando lote (Qualidade OCR: {self.qualidade_var.get()}).")
        for nome_video in videos:
            status_atual = self.db[nome_video].get("status", "")
            if "Analisado" in status_atual and not self.reanalisar_var.get():
                self.log(f"⏩ Pulando {nome_video} (Já analisado).")
                continue

            caminho_video = os.path.join(entrada, nome_video)
            self.log(f"\n▶️ Analisando: {nome_video}")

            self.db[nome_video]["status"] = "Analisando"
            self.root.after(0, lambda v=nome_video: self.tabela.set(v, "status", "Analisando"))

            cap = cv2.VideoCapture(caminho_video)
            if not cap.isOpened():
                self.log(f"❌ Erro ao abrir {nome_video}.")
                continue

            largura = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            altura = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            duracao_total = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps if fps > 0 else 1

            y_inicio, y_fim = int(altura * 0.70), int(altura * 0.95)
            x_inicio, x_fim = int(largura * 0.15), int(largura * 0.85)

            ret, frame_inicial = cap.read()
            if ret:
                self.root.after(0, self.atualizar_imagem_interface, frame_inicial)

            segundo_atual = 0
            intervalo_pulo = 2
            qtd_encontrados = 0
            ultima_porcentagem = -1
            ultimo_frame_sucesso = None
            inicio_tempo = time.time()

            while segundo_atual <= duracao_total:
                cap.set(cv2.CAP_PROP_POS_MSEC, segundo_atual * 1000)
                ret, frame = cap.read()
                if not ret: break

                pct = int((segundo_atual / duracao_total) * 100)
                if pct % 1 == 0 and pct != ultima_porcentagem and pct > 0:
                    self.log(f"   ⏳ Varredura em {pct}%...")
                    ultima_porcentagem = pct

                pedaco_tela = frame[y_inicio:y_fim, x_inicio:x_fim]

                # APLICA A REDUÇÃO ESCOLHIDA NA INTERFACE
                if fator_qualidade < 1.0:
                    largura_red = int(pedaco_tela.shape[1] * fator_qualidade)
                    altura_red = int(pedaco_tela.shape[0] * fator_qualidade)
                    pedaco_tela_ocr = cv2.resize(pedaco_tela, (largura_red, altura_red))
                else:
                    pedaco_tela_ocr = pedaco_tela

                cinza = cv2.cvtColor(pedaco_tela_ocr, cv2.COLOR_BGR2GRAY)
                _, imagem_filtrada = cv2.threshold(cinza, 200, 255, cv2.THRESH_BINARY)

                texto = pytesseract.image_to_string(imagem_filtrada, config='--psm 6').lower()

                if "fabricio" in texto or "fabrício" in texto:
                    if "holanda" in texto:
                        minutos, segundos = divmod(segundo_atual, 60)
                        tempo_fmt = f"{minutos:02d}m{segundos:02d}s"

                        nome_print = f"Print_{nome_video.split('.')[0]}_{tempo_fmt}.jpg"
                        caminho_print = os.path.join(saida, nome_print)

                        # SALVA SEMPRE O FRAME ORIGINAL 100%
                        cv2.imwrite(caminho_print, frame)
                        qtd_encontrados += 1
                        ultimo_frame_sucesso = frame.copy()

                        self.log(f"   ✅ ACHEI O {qtd_encontrados}º! Salvo em {tempo_fmt}")
                        self.root.after(0, self.atualizar_imagem_interface, ultimo_frame_sucesso)

                        segundo_atual += 5
                        continue

                segundo_atual += intervalo_pulo

            cap.release()

            tempo_gasto = time.time() - inicio_tempo

            if qtd_encontrados > 0:
                tag_final = "Analisado (com correspondencia) - Bruto descartado"
            else:
                tag_final = "Analisado (sem correspondencia) - Arquivo mantido"

            self.db[nome_video]["status"] = tag_final
            self.db[nome_video]["duracao_video"] = duracao_total
            self.db[nome_video]["tempo_analise"] = tempo_gasto
            salvar_banco(self.db)

            self.root.after(0, lambda v=nome_video, t=tag_final: self.tabela.set(v, "status", t))
            self.root.after(0, self.atualizar_insights)

            if qtd_encontrados > 0:
                try:
                    os.remove(caminho_video)
                    self.log(f"   🗑️ Vídeo deletado fisicamente. Tag: {tag_final}")
                    self.root.after(0, lambda v=nome_video: self.tabela.delete(v))
                except Exception as e:
                    self.log(f"   ⚠️ Erro ao tentar deletar o vídeo: {e}")
            else:
                self.log(f"   📁 Vídeo mantido no HD para re-análise. Tag: {tag_final}")

        self.log("\n🏁 LOTE FINALIZADO!")
        self.root.after(0, lambda: self.btn_iniciar.config(state="normal", text="🚀 INICIAR CAÇADA"))


if __name__ == "__main__":
    root = tk.Tk()
    app = CacadorCreditosApp(root)
    root.mainloop()