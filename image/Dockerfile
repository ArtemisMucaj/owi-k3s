# Open WebUI image for owi.
FROM ghcr.io/open-webui/open-webui:v0.13.5

RUN curl -fsSL https://claude.ai/install.sh | bash -s 2.1.332 \
 && install -m 0755 "$(readlink -f "$HOME/.local/bin/claude")" /usr/local/bin/claude \
 && rm -rf "$HOME/.local/bin/claude" "$HOME/.local/share/claude" "$HOME/.claude" "$HOME/.claude.json" \
 && claude --version

# The bundled Open WebUI function, at a commit of openwebui-claude-sdk (`owi build` passes the exact commit).
ARG PLUGIN_COMMIT
RUN test -n "${PLUGIN_COMMIT}" \
 && mkdir -p /opt/openwebui-claude-sdk \
 && curl -fsSL "https://codeload.github.com/ArtemisMucaj/openwebui-claude-sdk/tar.gz/${PLUGIN_COMMIT}" \
    | tar -xz --strip-components=1 -C /opt/openwebui-claude-sdk \
 && test -f /opt/openwebui-claude-sdk/pipe.py
COPY bootstrap.py /opt/bootstrap.py

LABEL org.opencontainers.image.revision="${PLUGIN_COMMIT}"
ENV DISABLE_AUTOUPDATER=1
