# Hugging Face speech-to-speech, for owi: realtime calls, with the models served by llama and openai-endpoint.
FROM cgr.dev/chainguard/wolfi-base@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc
RUN apk add --no-cache python-3.13 uv git libgomp libportaudio2 libstdc++ \
      py3.13-cffi py3.13-huggingface-hub py3.13-nltk py3.13-pydantic py3.13-pyyaml py3.13-regex py3.13-requests \
      py3.13-safetensors py3.13-starlette py3.13-tokenizers py3.13-uvicorn py3.13-websockets
ENV UV_SYSTEM_PYTHON=1 UV_NO_CACHE=1
# What Wolfi does not have, or not in the right version.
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

RUN adduser -D -u 1000 speech
USER 1000
CMD ["speech-to-speech", "serve", "--host", "0.0.0.0"]
