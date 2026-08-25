"""Read-only F1 environment probe.

The probe does not inspect environment-variable values, access the network, bind a
port, start a service, or create a persistent file.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Optional


SAFE_PATH = "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
TOOLS = (
    "docker",
    "podman",
    "colima",
    "container",
    "psql",
    "postgres",
    "temporal",
    "otelcol",
    "otelcol-contrib",
)


def _command_version(executable: str) -> Optional[str]:
    try:
        completed = subprocess.run(
            [executable, "--version"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=3,
            env={"PATH": SAFE_PATH, "LANG": "C", "LC_ALL": "C"},
        )
    except (OSError, subprocess.SubprocessError):
        return None
    first_line = completed.stdout.splitlines()[0].strip() if completed.stdout else ""
    return first_line[:300] or None


def _sysctl_integer(name: str) -> Optional[int]:
    if platform.system() != "Darwin":
        return None
    try:
        completed = subprocess.run(
            ["/usr/sbin/sysctl", "-n", name],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
            env={"PATH": SAFE_PATH, "LANG": "C", "LC_ALL": "C"},
        )
        return int(completed.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def collect_environment(root: Optional[Path] = None) -> Dict[str, Any]:
    observed_root = (root or Path.cwd()).resolve()
    disk = shutil.disk_usage(str(observed_root))
    tools = {}
    for name in TOOLS:
        executable = shutil.which(name, path=SAFE_PATH)
        tools[name] = {
            "present": executable is not None,
            "version": _command_version(executable) if executable else None,
        }
    return {
        "probe_version": "tf00-f1-environment-v1",
        "credential_values_read": False,
        "network_accessed": False,
        "service_started": False,
        "listener_bound": False,
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "mac_version": platform.mac_ver()[0] or None,
            "python": platform.python_version(),
        },
        "resources": {
            "logical_cpu": os.cpu_count(),
            "physical_memory_bytes": _sysctl_integer("hw.memsize"),
            "disk_total_bytes": disk.total,
            "disk_free_bytes": disk.free,
        },
        "tools": tools,
    }


def main() -> int:
    json.dump(collect_environment(), sys.stdout, ensure_ascii=True, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
