#!/usr/bin/env bash
set -eo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source /opt/ros/jazzy/setup.bash
if [[ ! -x "$repo_root/.venv-ros2/bin/python" ]]; then
    echo "Python dependencies are missing; run bash scripts/setup_ubuntu.sh first." >&2
    return 1
fi
venv_site_packages="$("$repo_root/.venv-ros2/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
export PYTHONPATH="$venv_site_packages${PYTHONPATH:+:$PYTHONPATH}"
if grep -qiE 'microsoft|wsl' /proc/sys/kernel/osrelease 2>/dev/null; then
    export ALSA_CONFIG_PATH="$repo_root/config/asound.conf"
fi
source "$repo_root/install/setup.bash"
