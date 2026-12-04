#!/usr/bin/env bash
set -eo pipefail

if [[ ! -f /opt/ros/jazzy/setup.bash ]]; then
    echo "ROS 2 Jazzy was not found at /opt/ros/jazzy." >&2
    exit 1
fi

source /opt/ros/jazzy/setup.bash
set -u

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

missing_system_packages=()
if ! dpkg-query -W -f='${db:Status-Status}' python3-venv 2>/dev/null | grep -qx installed; then
    missing_system_packages+=(python3-venv)
fi
if ! command -v espeak-ng >/dev/null 2>&1; then
    missing_system_packages+=(espeak-ng)
fi
if ! dpkg-query -W -f='${db:Status-Status}' espeak-ng-data 2>/dev/null | grep -qx installed; then
    missing_system_packages+=(espeak-ng-data)
fi
if ! command -v aplay >/dev/null 2>&1; then
    missing_system_packages+=(alsa-utils)
fi
if ! dpkg-query -W -f='${db:Status-Status}' libasound2-plugins 2>/dev/null | grep -qx installed; then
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

if ! espeak-ng --voices=ja | grep -q 'jpx/ja'; then
    echo "The eSpeak NG Japanese voice (jpx/ja) is unavailable. Install espeak-ng-data." >&2
    exit 1
fi

if [[ ! -x .venv-ros2/bin/python ]]; then
    python3 -m venv --system-site-packages .venv-ros2
fi
.venv-ros2/bin/python -m pip install -r requirements.txt
.venv-ros2/bin/python -c "import pyttsx3; import pykakasi; from websockets.sync.client import connect"

# ament_python's symlink_data fails when links from a previous build still exist.
rm -rf build/llm_text_reader install/llm_text_reader
colcon build --symlink-install

echo
echo "Build complete. In this terminal, run:"
echo "  source scripts/ros_env.sh"
echo "  ros2 run llm_text_reader txt-reader --ros-args -p file_path:=sample.txt"
