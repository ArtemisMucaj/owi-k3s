# Pictures for owi, on the GPU: stable-diffusion.cpp, and the proxy that runs it only while it draws.
# master-cuda of release master-1288-addada6. That tag moves, the digest doesn't.
FROM ghcr.io/leejet/stable-diffusion.cpp@sha256:88e5a8077523e223757fb6be6b156a69a2a273628b9a3fa59db579efe9737c2e AS server
# Only the parts of CUDA that it uses, under the names it looks for.
RUN mkdir /cuda && cd /usr/local/cuda/targets/x86_64-linux/lib \
 && cp -L libcudart.so.12 libcublas.so.12 libcublasLt.so.12 "$(ldconfig -p | awk '/libnccl.so.2/{print $NF; exit}')" /cuda/

FROM cgr.dev/chainguard/wolfi-base@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc
RUN apk add --no-cache python-3.13 libgomp libstdc++
COPY --from=server /cuda /opt/cuda
COPY --from=server /sd.cpp/bin /sd.cpp/bin
COPY --from=server /sd-server /
ENV LD_LIBRARY_PATH=/opt/cuda
# If a library is missing, it draws on the CPU, very slowly, without a word. Only the driver's may be: it comes at runtime.
RUN apk add --no-cache posix-libc-utils && ldd /sd.cpp/bin/libggml-cuda.so > /tmp/libraries \
 && if grep "not found" /tmp/libraries | grep -v libcuda.so.1; then exit 1; fi \
 && apk del posix-libc-utils && rm /tmp/libraries

COPY image_proxy.py /app/
USER 1000
# The arguments go to the image server.
ENTRYPOINT ["python3", "-u", "/app/image_proxy.py"]
