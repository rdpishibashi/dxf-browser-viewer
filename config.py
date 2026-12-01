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
