# Automação OCR de Vídeos — Caçador de Créditos

Ferramenta em Python que baixa episódios de programas de TV e **encontra sozinha os momentos em que um nome aparece nos créditos**. Ela lê o texto da tela com OCR, salva um print de cada aparição e descarta o vídeo depois. Assim não é preciso assistir horas de gravação procurando um crédito de poucos segundos.

Trabalho como editor de vídeo na TV e criei este projeto para automatizar uma tarefa que eu fazia na mão: localizar os episódios em que meu nome aparece nos créditos e guardar a prova em imagem.

## Como funciona

O projeto tem dois programas com interface gráfica (Tkinter) que trabalham em sequência:

```
Link do YouTube (vídeo ou playlist)
        │
        ▼
 downloader.py ──► baixa os vídeos para a pasta de entrada
        │
        ▼
 cacador_creditos.py ──► lê a tela com OCR a cada 2 s
        │
        ├── achou o nome  ──► salva o print do frame e apaga o vídeo bruto
        └── não achou     ──► mantém o vídeo e marca como analisado
```

### 1. `downloader.py` — Gerenciador de downloads
- Recebe o link de um vídeo ou de uma **playlist inteira** e monta uma fila de download (via `yt-dlp`).
- Faz downloads com vários fragmentos em paralelo e mostra o progresso na tabela.
- Guarda o estado de cada vídeo (Pendente, Baixado, Erro) em JSON, então dá para fechar o programa e continuar depois.
- Cruza a fila com a pasta de prints para **não baixar de novo episódios que já foram analisados**.
- Tem botões para tentar de novo os downloads com erro, remover itens e limpar a lista.

### 2. `cacador_creditos.py` — Caçador de créditos (OCR)
- Percorre cada vídeo pulando de 2 em 2 segundos e recorta só a **faixa inferior da tela**, onde ficam os créditos. Isso reduz a área lida e acelera o OCR.
- Trata a imagem com **OpenCV** (escala de cinza + limiarização) e passa o recorte para o **Tesseract**.
- Quando encontra o nome procurado, salva o frame original em resolução cheia, com o minuto e o segundo no nome do arquivo.
- **Qualidade do OCR ajustável** (25% a 100%): resoluções menores deixam a análise mais rápida.
- Mostra um "visor" com o frame atual e um log em tempo real. O log também é salvo em arquivo.
- Tem uma aba **Insights & Métricas** com o tempo médio por vídeo e o custo de processamento por minuto de vídeo.
- O status de cada vídeo fica em JSON, então os vídeos já analisados são pulados (a menos que você marque "forçar re-análise").

## Resultados até agora

Nos primeiros lotes, o robô analisou **23 episódios (cerca de 15 horas de vídeo)** e encontrou créditos em 5 deles. A média foi de **cerca de 41 segundos de processamento por minuto de vídeo**, tudo sem ninguém precisar assistir.

## Tecnologias

- **Python 3**
- **OpenCV**: leitura de vídeo, recorte e tratamento de imagem
- **Tesseract OCR** / `pytesseract`: reconhecimento de texto
- **yt-dlp**: download de vídeos e playlists
- **Tkinter** + **Pillow**: interface gráfica e pré-visualização dos frames
- **threading**: processamento em segundo plano, sem travar a interface
- **JSON**: persistência simples do estado

## Como rodar

1. Instale o [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (Windows). O código espera o executável em `C:\Program Files\Tesseract-OCR\tesseract.exe`. Se estiver em outro lugar, ajuste a linha `tesseract_cmd` em `cacador_creditos.py`.
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Baixe os vídeos:
   ```bash
   python downloader.py
   ```
4. Rode o caçador de créditos:
   ```bash
   python cacador_creditos.py
   ```

As pastas de entrada (vídeos) e de saída (prints) podem ser escolhidas pela interface, com o botão **Mudar**.

> ⚠️ **Atenção:** quando o caçador encontra o crédito, ele **apaga o vídeo original do disco** (o print fica salvo). Use uma pasta de trabalho, nunca a única cópia dos seus arquivos.

## Adaptando para outro nome

O texto procurado fica dentro de `processar_videos()`, em `cacador_creditos.py`. A área da tela que é lida também está lá (por padrão, de 70% a 95% da altura e de 15% a 85% da largura). Dá para adaptar os dois para qualquer outro crédito ou texto fixo na tela.

## Próximos passos

- Levar caminhos e nome procurado para um arquivo de configuração
- Pular trechos sem texto antes de chamar o OCR, para acelerar a análise
- Juntar os dois programas em uma única interface
