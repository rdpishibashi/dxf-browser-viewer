"""DXF-browser-viewer の設定。

`model/dxf_preview.py`（DXF-diff-manager と共有）が `config.diff_config` から差分DXFのレイヤー色を読む。
この `config.py` は共有しない（プロジェクトごとに別。色の値は DXF-diff-manager と同じにしておく）。
"""


class DiffConfig:
    # 差分DXFのレイヤー色（AutoCAD カラーインデックス）
    DEFAULT_DELETED_COLOR = 6               # DELETED（マゼンタ）
    DEFAULT_ADDED_COLOR = 4                 # ADDED（シアン）
    DEFAULT_UNCHANGED_COLOR = 7             # UNCHANGED（白/黒）
    DEFAULT_UNCHANGED_OFFSET_OLD_COLOR = 8  # UNCHANGED_OFFSET_OLD（濃灰）
    DEFAULT_UNCHANGED_OFFSET_NEW_COLOR = 9  # UNCHANGED_OFFSET_NEW（明灰）


diff_config = DiffConfig()

# viewer の高さ（px）。DXF-diff-manager の回路差分プレビューと同じ
VIEWER_HEIGHT_PX = 720
# 埋め込む HTML がこれを超えたら「表示に時間がかかる」と注意する
PREVIEW_WARN_BYTES = 8 * 1024 * 1024
# 大きな図面（36MB で約8秒）の描画中、Streamlit 標準の「画面が薄くなる」だけでは処理中と分からない
RENDER_SPINNER_TEXT = "図面を描画しています…（大きな図面は数十秒かかることがあります）"
# 描画結果のキャッシュ件数（切り替えて見ている図面だけを残す）
RENDER_CACHE_ENTRIES = 10

# 画面の見出し（他のプロジェクトと同じく「英語名 - 日本語の説明」）と、プログラム説明
TITLE = "DXF Browser Viewer"
SUBTITLE = "DXFファイルをブラウザで表示し、ラベル（文字）を検索します。アップロードは何度でも追加できます。"
USAGE_STEPS = [
    "**使用手順：**",
    "1. DXFファイルをアップロードします（複数可。あとから追加もできます）。",
    "2. 「表示する図面」の一覧から、見たい図面を選びます。",
    "",
    "**図面の操作：** ホイール・ピンチで拡大縮小、ドラッグで移動、ダブルクリックで全体表示。"
    "左パネルの「ズーム感度」で拡大縮小の速さを調整できます。全画面・別ウィンドウでも表示できます。"
    "ICADSX で作られた図面（レイアウト「ICADSX Layout」を持つもの）は、図面枠・図面情報を含むそのレイアウトを表示します。",
    "",
    "**Search：** ラベルを入力して「検索」（Enter でも可）。検索した文字を赤く表示し、それ以外は薄くします"
    "（「クリア」で元に戻ります）。全角・半角、書式コードの違いは区別しません。"
    "大文字小文字は既定では区別しません（オプション選択で区別・完全一致にできます）。"
    "文字が線（図形）で描かれている図面の文字は、検索できません。",
    "",
    "**差分DXF：** DXF-diff-manager・DXF-visual-diff が出力した差分DXF（5レイヤー構成）を開くと、"
    "レイヤー一覧と表示プリセットも使えます。"
    "旧形式の差分DXF（`OLD_ALL`・`NEW_ALL` などを持つもの）は、現行のレイヤー名に読み替えて同じように使えます。",
]
