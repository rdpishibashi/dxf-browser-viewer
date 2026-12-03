"""「図面の表示」の画面部品（View 層）: 表示する図面の選択と、viewer（描画・Search）の表示。

viewer の HTML は model/viewer_service.py が作る（描画・Search の本体は共有の model/dxf_preview.py）。
"""

import streamlit as st
import streamlit.components.v1 as components

import config
from model.uploads import display_names, selector_width
from model.viewer_service import MODE_DIFF, ViewerPage, build_viewer

SELECTED_KEY = "selected_file_id"


@st.cache_data(show_spinner=config.RENDER_SPINNER_TEXT, max_entries=config.RENDER_CACHE_ENTRIES)
def render_viewer(dxf_bytes: bytes) -> ViewerPage:
    """DXF のバイト列から viewer を作る（バイト列をキーにキャッシュ。同じ図面を選び直しても描き直さない）。"""
    return build_viewer(dxf_bytes, config.VIEWER_HEIGHT_PX)


def show_viewer(page: ViewerPage) -> None:
    if page.legacy_diff:
        mode = "差分DXF（旧形式のレイヤー名を読み替え・レイヤー一覧つき）"
    elif page.mode == MODE_DIFF:
        mode = "差分DXF（レイヤー一覧つき）"
    elif page.layout_name:
        mode = f"通常のDXF（元の色・レイアウト「{page.layout_name}」）"
    else:
        mode = "通常のDXF（元の色）"
    st.caption(f"表示モード: {mode} ／ 検索できる文字: {page.text_count:,} 件")
    if not page.has_cjk_font and not page.empty:
        st.caption("⚠️ 日本語フォントが見つからないため、日本語の文字は表示されません。")
    if len(page.html) > config.PREVIEW_WARN_BYTES:
        st.caption(f"⚠️ 図面が大きいため表示に時間がかかる場合があります（約 {len(page.html) / 1024 / 1024:.0f}MB）。")
    if hasattr(st, "iframe"):  # components.v1.html は廃止予定（st.iframe は新しい Streamlit のみ）
        st.iframe(page.html, height=config.VIEWER_HEIGHT_PX)
    else:
        components.html(page.html, height=config.VIEWER_HEIGHT_PX)


def render_viewer_panel(files: list) -> None:
    """アップロード済みの DXF（1件以上）から1つを選ばせ、viewer を表示する。

    選択は file_id で持つ（UploadedFile 自体は session_state に溜めない）。選んでいたファイルが外されたら先頭に戻す。
    """
    names = display_names(files)
    ids = [f.file_id for f in files]
    if st.session_state.get(SELECTED_KEY) not in ids:
        st.session_state.pop(SELECTED_KEY, None)
    selected_id = st.selectbox("表示する図面", ids, format_func=lambda i: names[i], key=SELECTED_KEY,
                               width=selector_width(list(names.values())))
    selected = next(f for f in files if f.file_id == selected_id)
    try:
        show_viewer(render_viewer(selected.getvalue()))
    except Exception as e:  # 読めない DXF（壊れている・DXF でない）でも、他のファイルは選べるままにする
        st.error(f"「{selected.name}」を DXF として読み込めませんでした: {e}")
