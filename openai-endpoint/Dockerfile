# OpenAI-compatible API over Mistral Vibe and Claude Code, for owi.
FROM rust:1-slim-trixie AS build
RUN apt-get update -q && apt-get install -y -q --no-install-recommends ca-certificates curl git
RUN curl -fsSL https://claude.ai/install.sh | bash -s 2.1.355 \
 && install -D -m 0755 "$(readlink -f "$HOME/.local/bin/claude")" /out/bin/claude
RUN mkdir /out/vibe \
 && curl -fsSL "https://github.com/mistralai/mistral-vibe/releases/download/v3.2.7/vibe-acp-linux-$(uname -m)-3.2.7.tar.gz" \
    | tar -xz --no-same-owner -C /out/vibe
# A commit of mistral-openai-rs (`owi build` passes the exact one).
ARG OPENAI_ENDPOINT_COMMIT
RUN test -n "${OPENAI_ENDPOINT_COMMIT}" \
 && cargo install --locked --root /out \
    --git https://github.com/ArtemisMucaj/mistral-openai-rs --rev "${OPENAI_ENDPOINT_COMMIT}"

FROM debian:trixie-slim
RUN apt-get update -q && apt-get install -y -q --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=build /out/vibe /opt/vibe
RUN ln -s /opt/vibe/vibe-acp /usr/local/bin/vibe-acp
COPY --from=build /out/bin/mistral-openai-rs /out/bin/claude /usr/local/bin/
# The Vibe sign-in is kept under this home, on a volume.
RUN useradd --uid 1000 --create-home vibe
USER 1000
CMD ["mistral-openai-rs", "--listen", "0.0.0.0"]
