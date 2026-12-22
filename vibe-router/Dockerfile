# OpenAI-compatible API over Mistral Vibe and Claude Code, for owi.
FROM rust:1-slim-trixie AS build
RUN apt-get update -q && apt-get install -y -q --no-install-recommends ca-certificates curl git
# The same version as in image/Dockerfile.
RUN curl -fsSL https://claude.ai/install.sh | bash -s 2.1.355 \
 && install -D -m 0755 "$(readlink -f "$HOME/.local/bin/claude")" /out/bin/claude
# A commit of mistral-openai-rs (`owi build` passes the exact one).
ARG ROUTER_COMMIT
RUN test -n "${ROUTER_COMMIT}" \
 && cargo install --locked --root /out \
    --git https://github.com/ArtemisMucaj/mistral-openai-rs --rev "${ROUTER_COMMIT}"

FROM python:3.14-slim-trixie
RUN pip install --no-cache-dir mistral-vibe==3.2.7
COPY --from=build /out/bin/mistral-openai-rs /out/bin/claude /usr/local/bin/
# The Vibe sign-in is kept under this home, on a volume.
RUN useradd --uid 1000 --create-home vibe
USER 1000
CMD ["mistral-openai-rs", "--listen", "0.0.0.0"]
