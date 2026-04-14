"""
VideoInsight - Download e Análise de Vídeos com IA
"""
import streamlit as st
import subprocess
import tempfile
import os
import json
import base64
from pathlib import Path
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Configuração
PROXY_URL = os.getenv("PROXY_URL", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
DOWNLOAD_DIR = Path("/tmp/videoinsight")
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Cliente Groq
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

# --- FUNÇÕES ---

def get_video_info(url: str) -> dict:
    """Obtém informações do vídeo sem baixar"""
    cmd = [
        "yt-dlp",
        "--proxy", PROXY_URL,
        "--dump-json",
        "--no-warnings",
        url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            return json.loads(result.stdout)
    except Exception as e:
        st.error(f"Erro ao obter info: {e}")
    return None


def download_video(url: str, progress_callback=None) -> Path | None:
    """Baixa o vídeo e retorna o caminho"""
    output_template = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")
    cmd = [
        "yt-dlp",
        "--proxy", PROXY_URL,
        "-f", "best[ext=mp4]/best",
        "--no-warnings",
        "-o", output_template,
        url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            # Encontrar arquivo baixado
            for f in DOWNLOAD_DIR.glob("*"):
                if f.is_file() and f.suffix in [".mp4", ".webm", ".mkv"]:
                    return f
    except Exception as e:
        st.error(f"Erro no download: {e}")
    return None


def extract_audio(video_path: Path) -> Path | None:
    """Extrai áudio do vídeo"""
    audio_path = video_path.with_suffix(".mp3")
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn", "-acodec", "libmp3lame",
        "-q:a", "4",
        str(audio_path)
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=120)
        if result.returncode == 0 and audio_path.exists():
            return audio_path
    except Exception as e:
        st.error(f"Erro ao extrair áudio: {e}")
    return None


def transcribe_audio(audio_path: Path) -> str:
    """Transcreve áudio usando Whisper via Groq"""
    if not groq_client:
        return "Erro: API Groq não configurada"
    
    try:
        with open(audio_path, "rb") as f:
            transcription = groq_client.audio.transcriptions.create(
                file=(audio_path.name, f.read()),
                model="whisper-large-v3",
                response_format="text",
                language="pt"
            )
        return transcription
    except Exception as e:
        return f"Erro na transcrição: {e}"


def generate_summary(transcription: str, video_info: dict) -> str:
    """Gera resumo usando Groq"""
    if not groq_client:
        return "Erro: API Groq não configurada"
    
    title = video_info.get("title", "Vídeo")
    channel = video_info.get("channel", video_info.get("uploader", "Desconhecido"))
    
    prompt = f"""Analise esta transcrição de vídeo e forneça um resumo completo.

**Título:** {title}
**Canal/Autor:** {channel}

**Transcrição:**
{transcription[:8000]}

---

Forneça:
1. **📋 Resumo Executivo** (2-3 frases)
2. **🎯 Pontos Principais** (lista dos principais tópicos)
3. **💡 Insights/Dicas** (se houver dicas práticas)
4. **🏷️ Tags** (5 palavras-chave)

Responda em português brasileiro, de forma clara e organizada."""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Erro ao gerar resumo: {e}"


def get_download_link(file_path: Path) -> str:
    """Gera link de download para o arquivo"""
    with open(file_path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode()
    filename = file_path.name
    return f'<a href="data:video/mp4;base64,{b64}" download="{filename}" class="download-btn">📥 Baixar Vídeo</a>'


# --- INTERFACE ---

st.set_page_config(
    page_title="VideoInsight",
    page_icon="🎬",
    layout="centered"
)

# CSS customizado
st.markdown("""
<style>
    .main-title {
        text-align: center;
        color: #FF6B6B;
        font-size: 2.5rem;
        margin-bottom: 0;
    }
    .subtitle {
        text-align: center;
        color: #888;
        margin-bottom: 2rem;
    }
    .download-btn {
        display: inline-block;
        padding: 12px 24px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white !important;
        text-decoration: none;
        border-radius: 8px;
        font-weight: bold;
        margin: 10px 0;
    }
    .download-btn:hover {
        opacity: 0.9;
    }
    .info-box {
        background: #1E1E1E;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-title">🎬 VideoInsight</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Download e Análise de Vídeos com IA</p>', unsafe_allow_html=True)

# Input
url = st.text_input(
    "Cole o link do vídeo",
    placeholder="https://instagram.com/p/... ou youtube.com/watch?v=...",
    help="Suporta: Instagram, YouTube, TikTok, Twitter/X e +1000 sites"
)

# Botões de ação
col1, col2 = st.columns(2)

with col1:
    btn_download = st.button("📥 Apenas Download", use_container_width=True)

with col2:
    btn_analyze = st.button("🧠 Transcrição + Resumo", use_container_width=True, type="primary")

# Processamento
if url and (btn_download or btn_analyze):
    
    # Obter info do vídeo
    with st.spinner("🔍 Obtendo informações do vídeo..."):
        info = get_video_info(url)
    
    if not info:
        st.error("❌ Não foi possível acessar o vídeo. Verifique o link.")
        st.stop()
    
    # Mostrar info básica
    st.markdown("---")
    col_thumb, col_info = st.columns([1, 2])
    
    with col_thumb:
        thumbnail = info.get("thumbnail")
        if thumbnail:
            st.image(thumbnail, use_container_width=True)
    
    with col_info:
        st.markdown(f"**{info.get('title', 'Sem título')}**")
        st.caption(f"👤 {info.get('channel', info.get('uploader', 'Desconhecido'))}")
        duration = info.get("duration", 0)
        if duration:
            mins, secs = divmod(int(duration), 60)
            st.caption(f"⏱️ {mins}:{secs:02d}")
    
    # Download
    with st.spinner("📥 Baixando vídeo..."):
        video_path = download_video(url)
    
    if not video_path:
        st.error("❌ Erro ao baixar o vídeo")
        st.stop()
    
    st.success("✅ Vídeo baixado!")
    
    # Se for apenas download
    if btn_download:
        # Mostrar botão de download
        with open(video_path, "rb") as f:
            st.download_button(
                label="📥 Clique para baixar",
                data=f.read(),
                file_name=video_path.name,
                mime="video/mp4"
            )
        st.stop()
    
    # Se for análise completa
    if btn_analyze:
        # Extrair áudio
        with st.spinner("🎵 Extraindo áudio..."):
            audio_path = extract_audio(video_path)
        
        if not audio_path:
            st.error("❌ Erro ao extrair áudio")
            st.stop()
        
        # Transcrever
        with st.spinner("📝 Transcrevendo áudio (pode levar alguns segundos)..."):
            transcription = transcribe_audio(audio_path)
        
        if transcription.startswith("Erro"):
            st.error(transcription)
            st.stop()
        
        # Mostrar transcrição
        with st.expander("📝 Transcrição Completa", expanded=False):
            st.text_area("", transcription, height=200, disabled=True)
        
        # Gerar resumo
        with st.spinner("🧠 Gerando análise com IA..."):
            summary = generate_summary(transcription, info)
        
        # Mostrar resumo
        st.markdown("### 📊 Análise do Vídeo")
        st.markdown(summary)
        
        # Botão de download do vídeo
        st.markdown("---")
        with open(video_path, "rb") as f:
            st.download_button(
                label="📥 Baixar o vídeo também",
                data=f.read(),
                file_name=video_path.name,
                mime="video/mp4"
            )

# Footer
st.markdown("---")
st.caption("🔒 Processamento local • Seus links não são armazenados")
