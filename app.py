"""DXF Browser Viewer — DXF ファイルをブラウザで表示し、ラベルを検索する（View 層）。

処理は model/ に置く。viewer の描画・Search は model/dxf_preview.py（DXF-diff-manager と共有）、
差分DXFかどうかの判定と HTML の組み立ては model/viewer_service.py。
"""

import streamlit as st
import streamlit.components.v1 as components

import config
from model.viewer_service import MODE_DIFF, ViewerPage, build_viewer

st.set_page_config(page_title="DXF Browser Viewer", page_icon="📐", layout="wide")


@st.cache_data(show_spinner=config.RENDER_SPINNER_TEXT, max_entries=config.RENDER_CACHE_ENTRIES)
def render_viewer(dxf_bytes: bytes) -> ViewerPage:
    """DXF のバイト列から viewer を作る（バイト列をキーにキャッシュ。同じ図面を選び直しても描き直さない）。"""
    return build_viewer(dxf_bytes, config.VIEWER_HEIGHT_PX)


def is_dxf_name(name: str) -> bool:
    return name.lower().endswith(".dxf")


def display_names(files) -> dict:
    """file_id → 一覧に出す名前。同じ名前のファイルが複数あるときは (2)(3) を付けて区別する。"""
    seen = {}
    names = {}
    for f in files:
        seen[f.name] = seen.get(f.name, 0) + 1
        names[f.file_id] = f.name if seen[f.name] == 1 else f"{f.name} ({seen[f.name]})"
    return names


def show_viewer(page: ViewerPage) -> None:
    mode = "差分DXF（レイヤー一覧つき）" if page.mode == MODE_DIFF else "通常のDXF（元の色）"
    st.caption(f"表示モード: {mode} ／ 検索できる文字: {page.text_count:,} 件")
    if not page.has_cjk_font and not page.empty:
        st.caption("⚠️ 日本語フォントが見つからないため、日本語の文字は表示されません。")
    if len(page.html) > config.PREVIEW_WARN_BYTES:
        st.caption(f"⚠️ 図面が大きいため表示に時間がかかる場合があります（約 {len(page.html) / 1024 / 1024:.0f}MB）。")
    if hasattr(st, "iframe"):  # components.v1.html は廃止予定（st.iframe は新しい Streamlit のみ）
        st.iframe(page.html, height=config.VIEWER_HEIGHT_PX)
    else:
        components.html(page.html, height=config.VIEWER_HEIGHT_PX)


# 日本語の文字だけを英数字より小さく（94%）表示する（streamlit スキル §11。DXF-diff-manager と同じ）
st.markdown("""
    <style>
    @font-face {
        font-family: "AppMixedFont";
        src: local("Hiragino Kaku Gothic ProN"), local("Yu Gothic UI"),
             local("Yu Gothic"), local("Meiryo");
        unicode-range: U+3000-303F, U+3040-30FF, U+FF00-FFEF, U+4E00-9FFF, U+3400-4DBF;
        size-adjust: 94%;
    }
    @font-face {
        font-family: "AppMixedFont";
        src: local("Source Sans Pro"), local("Helvetica Neue"), local("Arial");
    }
    .stApp, .stApp p, .stApp li, .stApp label, .stApp td, .stApp th,
    .stApp h1, .stApp h2, .stApp h3, .stApp input, .stApp button {
        font-family: "AppMixedFont", sans-serif !important;
    }
    </style>
""", unsafe_allow_html=True)

st.title("DXF Browser Viewer")
st.write("DXF ファイルをブラウザで表示し、ラベル（文字）を検索します。")

with st.expander("使い方", expanded=False):
    st.markdown(
        "- DXF ファイルをアップロードします（複数可。あとから追加もできます）。一覧から表示する図面を選びます。\n"
        "- 図面の操作: ホイール・ピンチで拡大縮小、ドラッグで移動、ダブルクリックで全体表示。"
        "左パネルの「ズーム感度」で拡大縮小の速さを調整できます。\n"
        "- Search: ラベルを入力して「検索」（Enter でも可）。一致した文字をすべて黄色の枠で囲みます。"
        "「クリア」で枠を消します。全角・半角、書式コードの違いは区別しません。"
        "大文字小文字は既定では区別しません（チェックで区別・完全一致にできます）。\n"
        "- DXF-diff-manager・DXF-visual-diff が出力した差分DXFを開くと、レイヤー一覧と表示プリセットも使えます。"
    )

uploaded = st.file_uploader("DXF ファイル（複数可・追加可）", accept_multiple_files=True, key="dxf_uploader")
# `type=` は付けない（フォルダの中身に別の拡張子が混ざると一部が読み込まれなくなる。streamlit スキル §3）
files = [f for f in (uploaded or []) if is_dxf_name(f.name)]
skipped = len(uploaded or []) - len(files)
if skipped:
    st.caption(f"DXF 以外の {skipped} 件は無視しました。")

if not files:
    st.info("DXF ファイルをアップロードしてください。")
else:
    names = display_names(files)
    ids = [f.file_id for f in files]
    # 選んでいたファイルが外されたら、先頭に戻す
    if st.session_state.get("selected_file_id") not in ids:
        st.session_state.pop("selected_file_id", None)
    selected_id = st.selectbox("表示する図面", ids, format_func=lambda i: names[i], key="selected_file_id",
                               width=max(240, min(640, 14 * max(len(n) for n in names.values()) + 60)))
    selected = next(f for f in files if f.file_id == selected_id)
    try:
        show_viewer(render_viewer(selected.getvalue()))
    except Exception as e:  # 読めない DXF（壊れている・DXF でない）でも、他のファイルは選べるままにする
        st.error(f"「{selected.name}」を DXF として読み込めませんでした: {e}")
