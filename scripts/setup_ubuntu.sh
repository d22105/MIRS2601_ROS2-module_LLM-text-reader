#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then
    exec bash "$0" "$@"
fi

set -euo pipefail

if [[ ! -r /etc/os-release ]]; then
    echo "Unable to identify the operating system; Ubuntu 24.04 is required." >&2
    exit 1
fi

. /etc/os-release
if [[ "${ID:-}" != ubuntu || "${VERSION_ID:-}" != "24.04" ]]; then
    echo "Ubuntu 24.04 is required (Raspberry Pi OS and 32-bit systems are not supported)." >&2
    exit 1
fi

architecture="$(dpkg --print-architecture)"
if [[ "$architecture" != amd64 && "$architecture" != arm64 ]]; then
    echo "Unsupported architecture: $architecture (amd64 or arm64 is required)." >&2
    exit 1
fi

if [[ ! -f /opt/ros/jazzy/setup.bash ]]; then
    echo "ROS 2 Jazzy was not found at /opt/ros/jazzy." >&2
    exit 1
fi

source /opt/ros/jazzy/setup.bash
set -u

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

is_wsl=false
if grep -qiE 'microsoft|wsl' /proc/sys/kernel/osrelease 2>/dev/null; then
    is_wsl=true
fi

missing_system_packages=()
if ! dpkg-query -W -f='${db:Status-Status}' python3-venv 2>/dev/null | grep -qx installed; then
    missing_system_packages+=(python3-venv)
fi
if ! command -v aplay >/dev/null 2>&1; then
    missing_system_packages+=(alsa-utils)
fi
if [[ "$is_wsl" == true ]] && ! dpkg-query -W -f='${db:Status-Status}' libasound2-plugins 2>/dev/null | grep -qx installed; then
    missing_system_packages+=(libasound2-plugins)
fi
if ((${#missing_system_packages[@]})); then
    sudo apt update
    sudo apt install -y "${missing_system_packages[@]}"
fi

if ! command -v colcon >/dev/null 2>&1; then
    sudo apt update
    sudo apt install -y python3-colcon-common-extensions
fi

if [[ ! -x .venv-ros2/bin/python ]]; then
    python3 -m venv --system-site-packages .venv-ros2
fi
.venv-ros2/bin/python -m pip uninstall -y pyttsx3 pykakasi jaconv
.venv-ros2/bin/python -m pip install -r requirements.txt
.venv-ros2/bin/python -c "from websockets.sync.client import connect"

# ament_python's symlink_data fails when links from a previous build still exist.
rm -rf build/llm_text_reader install/llm_text_reader
colcon build --symlink-install

echo
echo "Build complete. In this terminal, run:"
echo "  source scripts/ros_env.sh"
echo "  ros2 run llm_text_reader txt-reader --ros-args -p file_path:=sample.txt"
