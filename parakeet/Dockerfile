# Speech for owi. It listens with Parakeet Ultra (Moondream's version of NVIDIA's Parakeet v3, CC BY 4.0) on the CPU.
FROM python:3.13-slim-trixie
RUN apt-get update -q && apt-get install -y -q --no-install-recommends curl libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir transcribe-cpp==0.6.0 av==19.1.0 numpy fastapi httpx uvicorn python-multipart

ENV MODEL_PATH=/opt/models/parakeet-ultra-Q8_0.gguf
RUN mkdir -p /opt/models \
 && curl -fsSL -o "$MODEL_PATH" https://huggingface.co/handy-computer/parakeet-ultra-gguf/resolve/a1539be1b849ea7463b88343e5277b373d0c4ea9/parakeet-ultra-Q8_0.gguf \
 && echo "007a59761e9258779f189df396b50d12b83bb5b79e66df4b955c230d2f2a0a59  $MODEL_PATH" | sha256sum -c

COPY server.py language.py /app/
WORKDIR /app
RUN useradd --uid 1000 --create-home parakeet
USER 1000
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8080"]
