# MIRS2601 ROS 2 text reader

ROS 2で受け取ったLLMテキスト、またはUTF-8形式の`.txt`ファイルを、オフライン音声合成で読み上げます。

## 機能

| コマンド | 説明 |
| --- | --- |
| `tts-node` | `std_msgs/msg/String`型の`llm_output`トピックを読み上げます。`{"content":"..."}`形式とプレーンテキストに対応します。 |
| `txt-reader` | 指定したテキストファイルを読み上げます。UTF-8 BOM付きファイルにも対応します。 |
| `llm-ws-client` | WebSocketからテキストを受信して`llm_output`へ配信します。切断時は再接続します。 |

漢字・ひらがな・カタカナを含む日本語テキストを読み上げます。漢字やカタカナは読み上げ前にひらがなへ変換し、濁点・半濁点を正規化します。eSpeak NGの日本語音声（`jpx/ja`）を優先し、利用できない場合は日本語に設定されたシステム音声を使います。日本語音声が見つからない場合は、英語音声で誤読せず、セットアップが必要なことをエラーで通知します。`txt-reader`では読み上げ速度と音量をROSパラメーターで指定できます。

## 必要な環境

- Windows 10/11、WSL 2、Ubuntu 24.04
- ROS 2 Jazzy（`/opt/ros/jazzy`にインストール済みであること）
- WSLgの音声出力（音声読み上げを利用する場合）

Windows Terminal、PowerShell、コマンドプロンプトなどからWSLのUbuntuを起動し、その中のシェルでコマンドを実行します。ROS 2 JazzyはUbuntu 24.04のWSLディストリビューション内にインストールしてください。ROS 2 Jazzyが未導入の場合は[ROS 2公式のUbuntuインストール手順](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)に従って先にインストールしてください。

## 環境構築

1. Windowsのターミナルから利用可能なWSLディストリビューションを確認して、Ubuntuを起動します。ディストリビューション名が`Ubuntu`と異なる場合は、一覧に表示された名前を使います。

```powershell
wsl --list --quiet
wsl --distribution Ubuntu
```

2. 起動したUbuntuのシェルで、このリポジトリのディレクトリへ移動します。リポジトリをWindows側に置いている場合は`/mnt/c/...`形式、WSLのLinuxファイルシステムに置いている場合は`~/...`形式のパスを使います。

```bash
cd /path/to/MIRS2601_ROS2-module_LLM-text-reader
```

3. セットアップスクリプトを実行します。

```bash
bash scripts/setup_wsl.sh
```

このスクリプトは不足しているシステム依存パッケージ（eSpeak NG日本語音声データ、ALSA/PulseAudio、Python仮想環境など）をAPTで導入し、`pyttsx3`、日本語のかな変換、WebSocket依存を`.venv-ros2`にインストールして、`colcon build --symlink-install`を実行します。再実行時に古いシンボリックリンクと衝突しないよう、このパッケージの生成済み`build` / `install`出力はビルド前に作り直します。APTのインストール時はUbuntuユーザーのsudoパスワードを入力してください。Python依存関係はROS 2のシステムPythonを変更しないよう、仮想環境にインストールします。

このセットアップは、ROS 2 JazzyをインストールしたUbuntu 24.04のWSLディストリビューションごとに一度実行してください。別のWSLディストリビューションにはROS 2、依存パッケージ、ビルド結果は引き継がれません。各ディストリビューション内で別々の作業コピーを使うことを推奨します。

日本語音声が見つからないというエラーが出る場合は、Ubuntuで`espeak-ng --voices=ja`を実行し、`Japanese`（`jpx/ja`）が表示されることを確認してください。表示されない場合は`sudo apt install espeak-ng espeak-ng-data`を実行してから、セットアップスクリプトを再実行します。

## 使用方法

セットアップ後、リポジトリ直下でROS 2環境を読み込みます。Ubuntuを起動するたび、新しいシェルごとに実行してください。

```bash
source scripts/ros_env.sh
```

このスクリプトがROS 2、Python依存関係、およびWSLgの音声出力設定を読み込みます。次の例はすべて、同じWSL Ubuntuディストリビューション内のシェルで実行してください。

### `.txt`ファイルを読み上げる

```bash
source scripts/ros_env.sh
ros2 run llm_text_reader txt-reader --ros-args -p file_path:=sample.txt
```

日本語の漢字・ひらがなを含むUTF-8テキストもそのまま読み上げられます。 

例:

```bash
printf '漢字とひらがなの読み上げテストです。今日は良い天気ですね。\n' > japanese.txt
ros2 run llm_text_reader txt-reader --ros-args -p file_path:=japanese.txt
```

別のファイルを読む場合は`file_path`にパスを指定します。WSLからWindows上のファイルを指定するときは、`C:\...`ではなく`/mnt/c/...`形式を使ってください。

速度と音量の指定例:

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

## WSLからの実行確認

この手順はUbuntu 24.04.4 LTSのWSL 2上で、Windowsターミナルから起動したシェルで確認しています。

Windows側からUbuntu内のパッケージ一覧を確認する例:

```powershell
wsl --distribution Ubuntu --exec bash -lc "cd /path/to/MIRS2601_ROS2-module_LLM-text-reader && source scripts/ros_env.sh && ros2 pkg executables llm_text_reader"
```

`txt-reader`の起動例:

```bash
source scripts/ros_env.sh
ros2 run llm_text_reader txt-reader --ros-args -p file_path:=sample.txt
```
