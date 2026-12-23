# Hugging Face speech-to-speech, for owi: realtime calls, with the models served by llama and openai-endpoint.
FROM python:3.13-slim-trixie
RUN apt-get update -q && apt-get install -y -q --no-install-recommends ca-certificates git libportaudio2 \
 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv==0.14.0
ENV UV_SYSTEM_PYTHON=1 UV_NO_CACHE=1
RUN uv pip install torch==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
# Leave out CUDA and what only matters when it runs the speech models itself.
RUN printf '%s\n' faster-qwen3-tts nano-parakeet librosa torchaudio > /tmp/excludes.txt \
 && uv pip install --exclude-newer 2026-12-20 --excludes /tmp/excludes.txt speech-to-speech==1.1.0 requests \
 && rm /tmp/excludes.txt

# The small models that notice when you start and stop talking, so that nothing is downloaded at startup.
ENV TORCH_HOME=/opt/models/torch HF_HOME=/opt/models/huggingface NLTK_DATA=/opt/models/nltk
RUN git clone -q --depth 1 --branch v6.3 https://github.com/snakers4/silero-vad \
      "$TORCH_HOME/hub/snakers4_silero-vad_master" \
 && touch "$TORCH_HOME/hub/trusted_list" \
 && python -c "import nltk; [nltk.download(n, download_dir='$NLTK_DATA', raise_on_error=True) for n in ('punkt_tab', 'averaged_perceptron_tagger_eng')]" \
 && python -c "from speech_to_speech.VAD.smart_turn import SmartTurnAnalyzer; SmartTurnAnalyzer()"
ENV HF_HUB_OFFLINE=1

RUN useradd --uid 1000 --create-home speech
USER 1000
CMD ["speech-to-speech", "serve", "--host", "0.0.0.0"]
