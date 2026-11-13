import pyttsx3
import os

def read_text_file(file_path):

    if not os.path.isfile(file_path):
        print(f"エラー: ファイル '{file_path}' が見つかりません。")
        return

    try:
        # UTF-8
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read().strip()

        if not text:
            print("エラー: ファイルが不正です。")
            return

        # pyttsx3エンジン初期化
        engine = pyttsx3.init()

        # 音声プロパティ
        engine.setProperty('rate', 180)   # 読み上げ速度
        engine.setProperty('volume', 1.0) # 音量 (0.0 ~ 1.0)

        # 利用可能な音声一覧を取得
        voices = engine.getProperty('voices')
        # 日本語対応音声があれば選択
        for v in voices:
            if "japanese" in v.name.lower() or "ja" in v.id.lower():
                engine.setProperty('voice', v.id)
                break

            # 読み上げ実行
            engine.say(text)
            engine.runAndWait()
    
    except Exception as e:
        print(f"読み上げ中にエラーが発生しました: {e}")

    if __name__ == "__main__":
        # 読み上げたいテキストファイルのパス
        file_path = "sample.txt"  # 事前に作成したテキストファイル
        read_text_file(file_path)