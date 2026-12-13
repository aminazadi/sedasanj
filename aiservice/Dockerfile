# syntax=docker/dockerfile:1.7
FROM python:3.11-slim-bookworm AS python-builder

ARG PIP_INDEX_URL=https://package-mirror.liara.ir/repository/pypi/simple/
ARG PIP_EXTRA_INDEX_URL=
ARG PIP_DEFAULT_TIMEOUT=600
ARG PIP_FALLBACK_INDEX_URLS="https://mirrors.aliyun.com/pypi/simple/ https://mirrors.tuna.tsinghua.edu.cn/pypi/web/simple/"
# The CPU-only torch build is published only by PyTorch's index and its mirrors; no general PyPI
# mirror carries it. Mirrors are tried in order because a Chinese mirror reaching an Iranian
# network is slower and drops long transfers more often.
ARG TORCH_INDEX_URLS="https://mirror.sjtu.edu.cn/pytorch-wheels/cpu/ https://download.pytorch.org/whl/cpu"
ARG TARGETARCH
ARG APT_DEBIAN_MIRRORS=
ARG APT_DEBIAN_SECURITY_MIRRORS=
ENV PIP_INDEX_URL=${PIP_INDEX_URL} \
    PIP_EXTRA_INDEX_URL=${PIP_EXTRA_INDEX_URL} \
    PIP_DEFAULT_TIMEOUT=${PIP_DEFAULT_TIMEOUT} \
    PIP_FALLBACK_INDEX_URLS=${PIP_FALLBACK_INDEX_URLS} \
    PIP_RETRIES=15 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CMAKE_BUILD_PARALLEL_LEVEL=4

COPY docker/apt-debian-mirrors.sh /usr/local/bin/apt-debian-mirrors
RUN /usr/local/bin/apt-debian-mirrors build-essential cmake ninja-build
WORKDIR /build
COPY requirements-runtime.txt requirements-build.txt ./
COPY docker/pip-install-with-fallback.sh /usr/local/bin/pip-install-with-fallback
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv /opt/venv \
    && if [ "${TARGETARCH}" = "arm64" ]; then \
         export CMAKE_ARGS="-DGGML_NATIVE=OFF"; \
       fi \
    && mkdir -p /tmp/torch-wheel \
    && torch_downloaded=0 \
    && for index in ${TORCH_INDEX_URLS}; do \
         if /opt/venv/bin/python -m pip download --no-deps --only-binary=:all: \
              --retries 15 --timeout "${PIP_DEFAULT_TIMEOUT}" --dest /tmp/torch-wheel \
              --index-url "${index}" "torch==2.7.1+cpu"; then \
           torch_downloaded=1; \
           break; \
         fi; \
         echo "PyTorch index failed: ${index}" >&2; \
         rm -rf /tmp/torch-wheel && mkdir -p /tmp/torch-wheel; \
       done \
    && if [ "${torch_downloaded}" -ne 1 ]; then \
         echo "SS-DEP-0001: PyTorch wheel download failed on all configured indexes. Check connectivity and set TORCH_INDEX_URLS in .env to reachable CPU-wheel mirrors, then rebuild." >&2; \
         exit 1; \
       fi \
    && /opt/venv/bin/python -m pip install \
       --retries 15 --timeout "${PIP_DEFAULT_TIMEOUT}" /tmp/torch-wheel/torch-*.whl \
    && rm -rf /tmp/torch-wheel \
    && sh /usr/local/bin/pip-install-with-fallback /opt/venv/bin/python \
       --retries 15 --timeout "${PIP_DEFAULT_TIMEOUT}" \
       -r requirements-runtime.txt -r requirements-build.txt

# tinyasr engine for the Shenava tinyasr models. The crate exports a staticlib, so its crate type
# is patched to also produce a shared object. The commit matches engine/UPSTREAM_COMMIT.txt in
# Reza2kn/Shenava-Rizeh-v1.5.
FROM rust:1-slim-bookworm AS tinyasr
ARG APT_DEBIAN_MIRRORS=
ARG APT_DEBIAN_SECURITY_MIRRORS=
ARG TINYASR_COMMIT=bcf0eb100590d737f07952736d9391fa18d88c49
COPY docker/apt-debian-mirrors.sh /usr/local/bin/apt-debian-mirrors
RUN /usr/local/bin/apt-debian-mirrors git ca-certificates \
 && git clone https://github.com/dkaraush/tinyasr /src \
 && cd /src && git checkout "$TINYASR_COMMIT" \
 && sed -i 's/crate-type = \["rlib", "staticlib"\]/crate-type = ["rlib", "staticlib", "cdylib"]/' Cargo.toml \
 && cargo build --release --features c-api

FROM rust:1.97.1-slim-bookworm@sha256:2775a09d208ff0d7c1f50490c45b62db929e87ba1dcbc3f2132ac71a704bcdd3 AS tinyasr-en-fa
ARG APT_DEBIAN_MIRRORS=
ARG APT_DEBIAN_SECURITY_MIRRORS=
COPY docker/apt-debian-mirrors.sh /usr/local/bin/apt-debian-mirrors
RUN /usr/local/bin/apt-debian-mirrors git ca-certificates \
 && git init /src \
 && cd /src \
 && git fetch --depth=1 https://github.com/dkaraush/tinyasr 5144cc9dc6251fc6f451d59f3431e1664ab07fc3 \
 && git checkout --detach FETCH_HEAD \
 && test "$(git rev-parse HEAD)" = 5144cc9dc6251fc6f451d59f3431e1664ab07fc3 \
 && sed -i 's/^crate-type = .*/crate-type = ["cdylib"]/' Cargo.toml \
 && cargo build --release --locked --features c-api

FROM python:3.11-slim-bookworm AS runtime
ARG APT_DEBIAN_MIRRORS=
ARG APT_DEBIAN_SECURITY_MIRRORS=
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH \
    ASR_DATA_DIR=/data \
    ASR_MODELS_DIR=/data/models \
    ASR_FORWARDED_ALLOW_IPS=127.0.0.1,172.29.0.0/16

COPY docker/apt-debian-mirrors.sh /usr/local/bin/apt-debian-mirrors
RUN /usr/local/bin/apt-debian-mirrors ffmpeg curl libgomp1
COPY --from=python-builder /opt/venv /opt/venv
COPY --from=tinyasr /src/target/release/libtinyasr.so /usr/local/lib/libtinyasr.so
WORKDIR /app
COPY app.py ./
COPY asr_service ./asr_service
RUN useradd --create-home --uid 10001 asr \
    && mkdir -p /data/models \
    && chown -R asr:asr /app /data
USER asr
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/live || exit 1
CMD ["sh","-c","exec uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips \"$ASR_FORWARDED_ALLOW_IPS\""]

FROM runtime AS runtime-tinyasr
COPY --from=tinyasr-en-fa /src/target/release/libtinyasr.so /usr/local/lib/libtinyasr-en-fa.so
ENV ASR_REQUIRE_TINYASR_EN_FA=1

FROM runtime AS default-runtime
