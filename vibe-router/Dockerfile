# OpenAI-compatible API over Mistral Vibe, for owi.
FROM rust:1-slim-trixie AS build
RUN apt-get update -q && apt-get install -y -q --no-install-recommends git
# A commit of mistral-openai-rs (`owi build` passes the exact one).
ARG ROUTER_COMMIT
RUN test -n "${ROUTER_COMMIT}" \
 && cargo install --locked --root /out \
    --git https://github.com/ArtemisMucaj/mistral-openai-rs --rev "${ROUTER_COMMIT}"

FROM python:3.14-slim-trixie
RUN pip install --no-cache-dir mistral-vibe==3.2.7
COPY --from=build /out/bin/mistral-openai-rs /usr/local/bin/
# The sign-in is kept under this home, on a volume.
RUN useradd --uid 1000 --create-home vibe
USER 1000
CMD ["mistral-openai-rs", "--listen", "0.0.0.0"]
