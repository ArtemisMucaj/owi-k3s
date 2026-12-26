# Speech for owi, on the CPU. It listens with Parakeet Ultra (Moondream's version of NVIDIA's Parakeet v3, CC BY 4.0)
# and speaks with NeuTTS Mini 1 (NeuTTS Open License 1.1) or Pocket TTS (CC BY 4.0). `owi build` downloads them into
# models/ first.
FROM python:3.13-slim-trixie
RUN apt-get update -q && apt-get install -y -q --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir transcribe-cpp==0.6.0 av==19.1.0 neutts==2.0.0 numpy fastapi uvicorn python-multipart
# Apart, for the version of PyTorch without CUDA.
RUN pip install --no-cache-dir torch==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir pocket-tts==4.0.1 "tokenizers<1" num2words==0.5.14 pyyaml

COPY models /opt/models
ENV TRANSCRIBE_MODEL_PATH=/opt/models/parakeet-ultra/parakeet-ultra-Q8_0.gguf
ENV SPEAK_MODEL_PATH=/opt/models/neutts-mini-1
ENV POCKET_MODEL_PATH=/opt/models/pocket-tts/languages
# k8s/voices.yaml
ENV VOICES_PATH=/config/voices.yaml

COPY *.py /app/
WORKDIR /app
RUN useradd --uid 1000 --create-home parakeet
USER 1000
CMD ["uvicorn", "index:app", "--host", "0.0.0.0", "--port", "8080"]
