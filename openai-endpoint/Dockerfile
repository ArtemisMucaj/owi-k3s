# OpenAI-compatible API over Mistral Vibe and Claude Code, for owi.
FROM cgr.dev/chainguard/wolfi-base@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc AS download
RUN apk add --no-cache bash curl
RUN curl -fsSL https://claude.ai/install.sh | bash -s 2.1.355 \
 && install -D -m 0755 "$(readlink -f "$HOME/.local/bin/claude")" /out/bin/claude
RUN mkdir /out/vibe \
 && curl -fsSL "https://github.com/mistralai/mistral-vibe/releases/download/v3.2.7/vibe-acp-linux-$(uname -m)-3.2.7.tar.gz" \
    | tar -xz --no-same-owner -C /out/vibe
# A release of mistral-openai-rs.
ARG OPENAI_ENDPOINT_VERSION=0.1.0
RUN cd /tmp && file="mistral-openai-rs-$(uname -m)-unknown-linux-musl.tar.gz" \
 && url="https://github.com/ArtemisMucaj/mistral-openai-rs/releases/download/v${OPENAI_ENDPOINT_VERSION}" \
 && curl -fsSL -O "$url/$file" -O "$url/$file.sha256" && sha256sum -c "$file.sha256" \
 && tar -xzf "$file" && install -m 0755 "$(find . -type f -name mistral-openai-rs)" /out/bin/

FROM cgr.dev/chainguard/wolfi-base@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc
RUN apk add --no-cache libgcc libstdc++
COPY --from=download /out/vibe /opt/vibe
RUN mkdir -p /usr/local/bin && ln -s /opt/vibe/vibe-acp /usr/local/bin/vibe-acp
COPY --from=download /out/bin/mistral-openai-rs /out/bin/claude /usr/local/bin/
# The Vibe sign-in is kept under this home, on a volume.
RUN adduser -D -u 1000 vibe
USER 1000
CMD ["mistral-openai-rs", "--listen", "0.0.0.0"]
