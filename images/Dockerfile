# Pictures for owi, on the GPU: stable-diffusion.cpp, and the proxy that runs it only while it draws.
# master-cuda of release master-1288-addada6. That tag moves, the digest doesn't.
FROM ghcr.io/leejet/stable-diffusion.cpp@sha256:88e5a8077523e223757fb6be6b156a69a2a273628b9a3fa59db579efe9737c2e
RUN apt-get update -q && apt-get install -y -q --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*

COPY image_proxy.py /app/
USER 1000
# The arguments go to the image server.
ENTRYPOINT ["python3", "-u", "/app/image_proxy.py"]
