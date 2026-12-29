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
#   sandbox capability validate ./deploy/sandbox/plugins --workload-user 1001:1001

ARG BASE_IMAGE=docker.io/library/debian:bookworm-slim
FROM ${BASE_IMAGE}

ENV DEBIAN_FRONTEND=noninteractive \
    HOME=/home/sandbox \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TMPDIR=/tmp \
    XDG_CONFIG_HOME=/home/sandbox/.config \
    XDG_CACHE_HOME=/home/sandbox/.cache \
    MPLCONFIGDIR=/home/sandbox/.cache/matplotlib \
    PIP_CACHE_DIR=/home/sandbox/.cache/pip \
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
    && mkdir -p /home/sandbox/.config /home/sandbox/.cache /mnt/user-data /tmp \
    && chmod 0755 /home/sandbox /home/sandbox/.config /home/sandbox/.cache /mnt/user-data \
    && chmod 1777 /tmp

# Read-only-rootfs and arbitrary non-root UID wrapper for LibreOffice:
# prepares isolated per-invocation ephemeral profile under /tmp, forwards signals
# cleanly to prevent orphaned soffice.bin processes, and avoids shared-cache DoS.
RUN printf '%s\n' \
      '#!/bin/bash' \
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
      '    if [ -n "$child" ]; then' \
      '      kill -TERM -- -"$child" 2>/dev/null || kill -TERM "$child" 2>/dev/null || true' \
      '      i=0' \
      '      while (kill -0 -- -"$child" 2>/dev/null || kill -0 "$child" 2>/dev/null) && [ "$i" -lt 25 ]; do' \
      '        sleep 0.2' \
      '        i=$((i + 1))' \
      '      done' \
      '      if kill -0 -- -"$child" 2>/dev/null || kill -0 "$child" 2>/dev/null; then' \
      '        kill -KILL -- -"$child" 2>/dev/null || kill -KILL "$child" 2>/dev/null || true' \
      '      fi' \
      '      wait "$child" 2>/dev/null || true' \
      '    fi' \
      '    rm -rf "$lo_prof"' \
      '  }' \
      '  trap cleanup INT TERM' \
      '  setsid /usr/bin/soffice "-env:UserInstallation=file://${lo_prof}" "$@" &' \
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
WORKDIR /mnt/user-data

CMD ["/bin/sh", "-c", "trap 'exit 0' TERM INT; while :; do sleep 3600 & wait $!; done"]
