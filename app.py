"""DXF Browser Viewer — DXF ファイルをブラウザで表示し、ラベルを検索する（起動とページ全体の流れ）。

- app.py: ページ設定・見出し・説明・アップロード・セクションの流れ（他のプロジェクトと同じく、ページの骨組みはここ）
- view/viewer_panel.py: 「図面の表示」（図面の選択と viewer）
- model/: 処理（streamlit 非依存）。viewer の描画・Search は model/dxf_preview.py（DXF-diff-manager と共有）
- config.py: 設定値・見出し・プログラム説明の文章
"""

import streamlit as st

import config
from model.uploads import is_dxf_name
from view.viewer_panel import render_viewer_panel

st.set_page_config(page_title="DXF Browser Viewer", page_icon="📐", layout="wide")

st.title(config.TITLE)
st.write(config.SUBTITLE)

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

with st.expander("ℹ️ プログラム説明", expanded=False):
    st.info("\n".join(config.USAGE_STEPS))

st.subheader("ファイルのアップロード")
uploaded = st.file_uploader("DXF ファイル（複数可・追加可）", accept_multiple_files=True, key="dxf_uploader")
# `type=` は付けない（フォルダの中身に別の拡張子が混ざると一部が読み込まれなくなる。streamlit スキル §3）
files = [f for f in (uploaded or []) if is_dxf_name(f.name)]
skipped = len(uploaded or []) - len(files)
if skipped:
    st.caption(f"DXF 以外の {skipped} 件は無視しました。")

st.divider()
st.subheader("図面の表示")
if not files:
    st.info("DXF ファイルをアップロードしてください。")
else:
    render_viewer_panel(files)
