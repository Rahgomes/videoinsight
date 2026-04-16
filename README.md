# VideoInsight

App para download e analise de videos com IA. Extrai audio via yt-dlp, transcreve com Whisper (Groq) e gera resumos/insights com LLaMA.

## Tech Stack

- **Runtime:** Python 3.11
- **UI:** Streamlit
- **Download:** yt-dlp + ffmpeg
- **IA:** Groq API (Whisper transcricao + LLaMA analise)
- **Deploy:** Docker + Azure DevOps pipeline

## Getting Started

### Docker (recomendado)

```bash
git clone https://github.com/Rahgomes/videoinsight.git
cd videoinsight
cp .env.example .env    # preencher GROQ_API_KEY
docker build -t videoinsight .
docker run -p 8501:8501 --env-file .env -v /tmp/videoinsight:/tmp/videoinsight videoinsight
```

Acesse http://localhost:8501

### Local

Prerequisites: Python 3.11+, ffmpeg instalado.

```bash
git clone https://github.com/Rahgomes/videoinsight.git
cd videoinsight
cp .env.example .env    # preencher GROQ_API_KEY
pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

### Registry privado

```bash
docker pull registry.ramongomessilva.com.br/videoinsight:latest
docker run -p 8501:8501 --env-file .env -v /tmp/videoinsight:/tmp/videoinsight registry.ramongomessilva.com.br/videoinsight:latest
```

## Variaveis de Ambiente

| Variavel | Descricao |
|---|---|
| `GROQ_API_KEY` | API key do Groq (obrigatoria) |
| `PROXY_URL` | Proxy para yt-dlp (opcional) |

## CI/CD

Pipeline Azure DevOps com deploy automatico no servidor via push na `main`. Imagens versionadas no registry privado.
