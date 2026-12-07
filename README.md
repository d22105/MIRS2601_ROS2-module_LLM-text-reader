# MIRS2601 ROS 2 text reader

ROS 2で受け取ったLLMテキスト、またはUTF-8形式の`.txt`ファイルを、WEB版VOICEVOXのAPI（低速・APIキー不要）で音声合成して読み上げます。

## 機能

| コマンド | 説明 |
| --- | --- |
| `tts-node` | `std_msgs/msg/String`型の`llm_output`トピックを、VOICEVOXのずんだもん（ノーマル）で読み上げます。`{"content":"..."}`形式とプレーンテキストに対応します。 |
| `txt-reader` | 指定したテキストファイルをVOICEVOXで読み上げます。UTF-8 BOM付きファイルにも対応します。 |
| `llm-ws-client` | WebSocketからテキストを受信して`llm_output`へ配信します。切断時は再接続します。 |

漢字・ひらがな・カタカナを含むテキストを、[WEB版VOICEVOX API（低速）](https://voicevox.su-shiki.com/su-shikiapis/ttsquest/)に送信して音声合成します。合成は非同期で、完了を確認してからWAV音声を取得・再生します。APIの既定話者を使い、APIに接続できない場合や利用制限に達した場合はエラーを通知します。話者IDは`speaker_id`パラメーターで指定できます。

## 必要な環境

- Ubuntu 24.04、ROS 2 Jazzy（`/opt/ros/jazzy`にインストール済み）
- amd64またはarm64（Raspberry Piでは64-bit Ubuntu 24.04。32-bit OSおよびRaspberry Pi OSは対象外）
- Raspberry Piで読み上げる場合は、利用可能なALSA音声出力デバイス
- インターネット接続（テキストは外部サービスへ送信されます）

ROS 2 JazzyのUbuntu 24.04 arm64向けDebパッケージは公式に提供されています。Raspberry Piでは64-bit版Ubuntu 24.04を使ってください。ROS 2 Jazzyが未導入の場合は[ROS 2公式のUbuntuインストール手順](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)に従って先にインストールしてください。WindowsではWSL 2上のUbuntu 24.04でも実行できます。

Raspberry Pi実機での動作確認は未実施です。初回は`aplay -l`で音声デバイスが認識されていることを確認し、利用する出力デバイスに合わせてUbuntu/ALSAを設定してください。

## 環境構築

1. Ubuntu 24.04とROS 2 Jazzyを用意します。WSL 2を使う場合はWindowsのターミナルからUbuntuを起動します。

```powershell
wsl --list --quiet
wsl --distribution Ubuntu
```

2. Ubuntuのシェルで、このリポジトリのディレクトリへ移動します。WSL上でリポジトリがWindows側にある場合は`/mnt/c/...`形式、Linux上にある場合は`~/...`形式のパスを使います。

```bash
cd /path/to/MIRS2601_ROS2-module_LLM-text-reader
```

3. セットアップスクリプトを実行します。

```bash
bash scripts/setup_ubuntu.sh
```

このスクリプトはPython仮想環境などのシステム依存パッケージをAPTで導入し、WebSocket依存を`.venv-ros2`にインストールして、`colcon build --symlink-install`を実行します。WSL上ではWSLg用ALSA/PulseAudio依存も導入します。再実行時に古いシンボリックリンクと衝突しないよう、このパッケージの生成済み`build` / `install`出力はビルド前に作り直します。APTのインストール時はUbuntuユーザーのsudoパスワードを入力してください。

この手順は、ROS 2 JazzyをインストールしたUbuntu 24.04環境ごとに一度実行してください。ROS 2が未導入の場合は[公式手順](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)を先に実施します。

このAPIは非公式サービスで、利用制限やメンテナンスの影響を受けます。APIが`retryAfter`を返した場合は、表示された秒数以上待ってから再度実行してください。話者IDを指定しない場合はAPI側の既定話者が使われます。特定の話者を使う場合は、[API仕様](https://voicevox.su-shiki.com/su-shikiapis/ttsquest/)に従って話者IDを指定してください。

## 使用方法

セットアップ後、リポジトリ直下でROS 2環境を読み込みます。Ubuntuを起動するたび、新しいシェルごとに実行してください。

```bash
source scripts/ros_env.sh
```

このスクリプトがROS 2とPython依存関係を読み込みます。WSLではWSLgの音声設定を適用し、Raspberry Piなど通常のUbuntuではシステムのALSA設定を使います。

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

別のファイルを読む場合は`file_path`にパスを指定します。WSLからWindows上のファイルを指定するときは、`C:\...`ではなく`/mnt/c/...`形式を使ってください。Raspberry PiなどLinuxでは通常のLinuxパスを指定します。

話者IDを指定する例（省略時はAPI側の既定話者）:

```bash
ros2 run llm_text_reader txt-reader --ros-args \
  -p file_path:=/home/<ユーザー名>/Documents/sample.txt \
  -p speaker_id:=1
```

`<ユーザー名>`はLinuxのユーザー名に置き換えてください。低速APIでは速度・音量の指定はサポートされていません。接続先を変更する場合は`voicevox_url`にHTTPSのAPIエンドポイントを指定します。

### ROS 2トピックのLLMテキストを読み上げる

ターミナル1で読み上げノードを起動します。

```bash
source scripts/ros_env.sh
ros2 run llm_text_reader tts-node
```

LLMアプリケーションから`/llm_output`（型: `std_msgs/msg/String`）へテキストをpublishしてください。テキストはWEB版VOICEVOX APIへ送信されます。動作確認には、別ターミナルから次のコマンドを実行します。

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

購読先はLaunch引数`topic`、APIエンドポイントは`voicevox_url`、話者は`speaker_id`で指定できます。`speaker_id`の既定値`-1`はAPI側の既定話者を意味します。

## 権利・ライセンス

このリポジトリのROS 2パッケージは`package.xml`でApache-2.0と宣言されていますが、ライセンス本文や著作権者を記載した`LICENSE`ファイルはありません。配布前に権利者を確認し、ライセンス本文と著作権表示を追加してください。このパッケージは非公式のWEB版VOICEVOX APIを利用し、音声合成のために入力テキストを外部サービスへ送信します。機密情報を含むテキストは送信しないでください。API提供者はAPIキー不要の低速APIにリクエスト間隔制限を設けており、安定稼働が保証されるローカルEngineの代替ではありません。

VOICEVOXを利用して作成した音声には、[VOICEVOXソフトウェア利用規約](https://voicevox.hiroshiba.jp/term/)に従いVOICEVOXを利用したことがわかるクレジット表記が必要です。音声を公開・配布する場合は使用した話者の利用規約とクレジット表記を確認してください。API提供元はVOICEVOX公式とは別の非公式サービスです。

このプロジェクトが直接インストールするPython依存は[websockets](https://github.com/python-websockets/websockets/blob/main/LICENSE)（BSD-3-Clause）のみです。以前の[pyttsx3](https://github.com/nateshmbhat/pyttsx3/blob/master/LICENSE)（MPL-2.0）と[pykakasi](https://pypi.org/project/pykakasi/)（GPL-3.0-or-later、および同梱辞書データ）はVOICEVOX API方式では使用しないため依存から除外し、セットアップ時にプロジェクト仮想環境からも削除します。Python標準ライブラリ、ROS 2、Ubuntuのシステムパッケージは各配布元のライセンスに従います。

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
