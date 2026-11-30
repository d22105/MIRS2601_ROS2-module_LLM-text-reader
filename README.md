# MIRS2601 ROS 2 text reader

ROS 2で受け取ったLLMテキスト、またはUTF-8形式の`.txt`ファイルを、オフライン音声合成で読み上げます。

## 機能

| コマンド | 説明 |
| --- | --- |
| `tts-node` | `std_msgs/msg/String`型の`llm_output`トピックを読み上げます。`{"content":"..."}`形式とプレーンテキストに対応します。 |
| `txt-reader` | 指定したテキストファイルを読み上げます。UTF-8 BOM付きファイルにも対応します。 |
| `llm-ws-client` | WebSocketからテキストを受信して`llm_output`へ配信します。切断時は再接続します。 |

日本語音声が利用できる場合は優先して選択します。`txt-reader`では読み上げ速度と音量をROSパラメーターで指定できます。

## 必要な環境

- Windows 10/11、WSL 2、Ubuntu 24.04
- ROS 2 Jazzy（`/opt/ros/jazzy`にインストール済みであること）
- VS CodeとWSL拡張機能

Windows側のPython仮想環境ではなく、**Ubuntuに接続したVS CodeのWSLターミナル**で実行してください。ROS 2 Jazzyが未導入の場合は[ROS 2公式のUbuntuインストール手順](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)に従って先にインストールしてください。

## 環境構築

1. VS CodeでWSLのUbuntu 24.04に接続し、このリポジトリを開きます。
2. VS Codeのターミナルを開き、カレントディレクトリがリポジトリ直下であることを確認します。
3. セットアップスクリプトを実行します。

```bash
bash scripts/setup_wsl.sh
```

このスクリプトは不足しているシステム依存パッケージ（eSpeak NG、ALSA/PulseAudio、Python仮想環境など）をAPTで導入し、`pyttsx3`とWebSocket依存を`.venv-ros2`にインストールして、`colcon build --symlink-install`を実行します。APTのインストール時はUbuntuユーザーのsudoパスワードを入力してください。`pyttsx3`はROS 2のシステムPythonを変更しないよう、仮想環境にインストールします。

セットアップ後、ROS 2環境を読み込みます。

```bash
source scripts/ros_env.sh
```

新しいターミナルを開くたびに、リポジトリ直下でこのコマンドを実行してください。ROS 2、仮想環境のPython依存関係、およびWSLgの音声出力設定が読み込まれます。

## 使用方法

### `.txt`ファイルを読み上げる

```bash
source scripts/ros_env.sh
ros2 run llm_text_reader txt-reader --ros-args -p file_path:=sample.txt
```

別のファイルを読む場合は`file_path`にパスを指定します。WSLからWindows上のファイルを指定するときは、`C:\...`ではなく`/mnt/c/...`形式を使ってください。速度と音量の指定例:

```bash
ros2 run llm_text_reader txt-reader --ros-args \
  -p file_path:=/mnt/c/Users/<ユーザー名>/Documents/sample.txt \
  -p rate:=180 -p volume:=1.0
```

`<ユーザー名>`はWindowsのユーザー名に置き換えてください。

### ROS 2トピックのLLMテキストを読み上げる

ターミナル1で読み上げノードを起動します。

```bash
source scripts/ros_env.sh
ros2 run llm_text_reader tts-node
```

LLMアプリケーションから`/llm_output`（型: `std_msgs/msg/String`）へテキストをpublishしてください。動作確認には、別ターミナルから次のコマンドを実行します。

```bash
source scripts/ros_env.sh
ros2 topic pub --once /llm_output std_msgs/msg/String \
  "{data: '{\"content\":\"こんにちは\"}'}"
```

プレーンテキストも受け付けます。購読先は`topic`パラメーターで変更できます。

### WebSocket経由でLLMテキストを受け取る

LLMサーバーが`ws://localhost:8000/llm`で接続を受け付けていることを確認し、別々のターミナルで次を起動します。

```bash
# ターミナル1: ROSトピックを読み上げる
source scripts/ros_env.sh
ros2 run llm_text_reader tts-node
```

```bash
# ターミナル2: WebSocketから受信してROSトピックへpublishする
source scripts/ros_env.sh
ros2 run llm_text_reader llm-ws-client
```

接続先を変更する場合は、クライアントの起動時にURIパラメーターを指定します。

```bash
source scripts/ros_env.sh
ros2 run llm_text_reader llm-ws-client --ros-args -p uri:=ws://localhost:8000/llm
```

### Launchファイルで起動する

```bash
source scripts/ros_env.sh
ros2 launch llm_text_reader tts.launch.py
```

購読先はLaunch引数`topic`で指定できます（例: `topic:=llm_output`）。
