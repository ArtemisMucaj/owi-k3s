# Speech for owi, on the CPU. It listens with Parakeet Ultra (Moondream's version of NVIDIA's Parakeet v3, CC BY 4.0)
# and speaks with NeuTTS Mini 1 (NeuTTS Open License 1.1) or Pocket TTS (CC BY 4.0). `owi build` downloads them, and
# k8s/hermes/parakeet.yaml mounts them: they are not in the image.
FROM cgr.dev/chainguard/wolfi-base@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc
RUN apk add --no-cache python-3.13 uv libgomp libstdc++ \
      py3.13-av py3.13-huggingface-hub py3.13-pydantic py3.13-pyyaml py3.13-requests py3.13-safetensors \
      py3.13-sentencepiece py3.13-starlette py3.13-tokenizers py3.13-uvicorn
# Compiled once here: the pod cannot write, so it would compile PyTorch again each time a voice loads.
ENV UV_SYSTEM_PYTHON=1 UV_NO_CACHE=1 UV_COMPILE_BYTECODE=1
# What Wolfi does not have, or not in the right version. PyTorch apart, for the version without CUDA.
RUN uv pip install torch==2.11.0+cpu --index-url https://download.pytorch.org/whl/cpu
RUN uv pip install transcribe-cpp==0.6.0 neutts==2.0.0 pocket-tts==4.0.1 "tokenizers<1" num2words==0.5.14 \
      numpy fastapi python-multipart

ENV TRANSCRIBE_MODEL_PATH=/opt/models/parakeet-ultra/parakeet-ultra-Q8_0.gguf
ENV SPEAK_MODEL_PATH=/opt/models/neutts-mini-1
ENV POCKET_MODEL_PATH=/opt/models/pocket-tts/languages
# voices.yaml, which k8s/hermes/parakeet.yaml mounts too.
ENV VOICES_PATH=/config/voices.yaml

COPY *.py /app/
WORKDIR /app
RUN adduser -D -u 1000 parakeet
USER 1000
CMD ["python", "-m", "uvicorn", "index:app", "--host", "0.0.0.0", "--port", "8080"]
