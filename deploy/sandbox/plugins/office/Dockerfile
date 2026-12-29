# On-Demand Sandbox Capability Plugin: Office & Document Rendering (`office`)
#
# Provides headless LibreOffice (`soffice`), Poppler (`pdftoppm`, `pdfinfo`,
# `pdftotext`), CJK + Latin fonts, and pre-installed Python Office/charting
# libraries (`python-pptx`, `python-docx`, `openpyxl`, `Pillow`, `pypdf`,
# `matplotlib`, `pandas`, `numpy`) in a non-root, read-only-rootfs-compatible
# container that shares `/mnt/user-data` with lightweight `coding` slots.
#
# Build:
#   docker build -t sandbox/office:local deploy/sandbox/plugins/office
#
# Validate manifest:
#   sandbox capability validate deploy/sandbox/plugins/office

ARG BASE_IMAGE=docker.io/library/debian:bookworm-slim
FROM ${BASE_IMAGE}

ENV DEBIAN_FRONTEND=noninteractive \
    HOME=/tmp/sandbox-home \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TMPDIR=/tmp \
    XDG_CONFIG_HOME=/tmp/sandbox-home/.config \
    XDG_CACHE_HOME=/tmp/sandbox-home/.cache \
    MPLCONFIGDIR=/tmp/sandbox-home/.cache/matplotlib \
    SAL_USE_VCLPLUGIN=svp \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
      bash \
      ca-certificates \
      fontconfig \
      fonts-dejavu-core \
      fonts-liberation2 \
      fonts-wqy-microhei \
      fonts-wqy-zenhei \
      libreoffice-calc-nogui \
      libreoffice-impress-nogui \
      libreoffice-writer-nogui \
      poppler-utils \
      python3 \
      python3-lxml \
      python3-matplotlib \
      python3-numpy \
      python3-openpyxl \
      python3-pandas \
      python3-pil \
      python3-pip \
      python3-pypdf \
    && pip3 install --no-cache-dir --break-system-packages \
      python-pptx==1.0.2 \
      python-docx==1.1.2 \
    && fc-cache -f \
    && rm -rf /var/lib/apt/lists/* /root/.cache \
    && groupadd --gid 1000 sandbox \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash sandbox \
    && mkdir -p /mnt/user-data/workspace /mnt/user-data/uploads /mnt/user-data/outputs /tmp \
    && chown -R 1000:1000 /mnt/user-data /home/sandbox \
    && chmod 0770 /mnt/user-data /mnt/user-data/workspace /mnt/user-data/uploads /mnt/user-data/outputs \
    && chmod 1777 /tmp

# Read-only-rootfs and arbitrary non-root UID wrapper for LibreOffice:
# prepares isolated per-invocation ephemeral profile under /tmp, forwards signals
# cleanly to prevent orphaned soffice.bin processes, and avoids shared-cache DoS.
RUN printf '%s\n' \
      '#!/bin/sh' \
      'set -eu' \
      'has_profile=0' \
      'for arg in "$@"; do' \
      '  case "$arg" in' \
      '    --) break ;;' \
      '    -env:UserInstallation=*) has_profile=1 ;;' \
      '  esac' \
      'done' \
      'if [ "$has_profile" -eq 0 ]; then' \
      '  lo_prof="$(mktemp -d /tmp/lo-profile.XXXXXX)"' \
      '  mkdir -p "${lo_prof}/config" "${lo_prof}/cache"' \
      '  export XDG_CONFIG_HOME="${lo_prof}/config"' \
      '  export XDG_CACHE_HOME="${lo_prof}/cache"' \
      '  child=""' \
      '  cleanup() {' \
      '    if [ -n "$child" ]; then kill -TERM "$child" 2>/dev/null || true; wait "$child" 2>/dev/null || true; fi' \
      '    rm -rf "$lo_prof"' \
      '  }' \
      '  trap cleanup INT TERM' \
      '  /usr/bin/soffice "-env:UserInstallation=file://${lo_prof}" "$@" &' \
      '  child=$!' \
      '  rc=0' \
      '  wait "$child" || rc=$?' \
      '  child=""' \
      '  rm -rf "$lo_prof"' \
      '  exit "$rc"' \
      'fi' \
      'exec /usr/bin/soffice "$@"' \
      > /usr/local/bin/soffice \
    && chmod 0755 /usr/local/bin/soffice \
    && ln -sf /usr/local/bin/soffice /usr/local/bin/libreoffice

USER 1000:1000
WORKDIR /mnt/user-data/workspace

CMD ["/bin/sh", "-c", "trap 'exit 0' TERM INT; while :; do sleep 3600 & wait $!; done"]
