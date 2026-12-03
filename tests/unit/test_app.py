"""
このテストが守るもの: app.py の画面の流れ（Streamlit の AppTest）。

- 繰り返しのアップロード: 複数のファイルを入れて一覧から選べる。あとからファイルを足しても、外しても動く
  （戻り値を溜めず、毎回 file_uploader の現在の値から作る。外したファイルを選んでいたら先頭に戻る）
- 差分DXFには「差分DXF」（旧形式は「旧形式」つき）、それ以外には「通常のDXF」のモードで viewer を出す（どちらも Search つき）
- DXF 以外の拡張子は無視（`type=` を付けない代わりにサーバー側で絞る）。同名のファイルは (2) で区別
- 読めない DXF は st.error で知らせ、他のファイルは選べるまま

合成 DXF だけで検証する。viewer 内の JS（検索・枠の描画）は AppTest では動かないので、実ブラウザで確認する。
"""
import os

import pytest
from streamlit.testing.v1 import AppTest

from conftest import DIFF_LAYERS, LEGACY_LAYERS, PAPER_LAYOUT, make_dxf, make_paper_layout_dxf

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "app.py")
MIME = "application/octet-stream"


def _file(name, data):
    return (name, data, MIME)


PLAIN = _file("plain.dxf", make_dxf(None, labels={"0": "HELLO"}))
DIFF = _file("diff.dxf", make_dxf(DIFF_LAYERS))


def _app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    return at


def _upload(at, files):
    at.file_uploader(key="dxf_uploader").set_value(files).run()
    assert not at.exception


def _infos(at):
    """プログラム説明（開閉枠の中の st.info）を除いた st.info。"""
    return [i.value for i in at.info if not i.value.startswith("**使用手順")]


def _captions(at):
    return [c.value for c in at.caption]


def _viewer_html(at):
    frames = at.get("iframe")
    assert len(frames) == 1
    return frames[0].proto.srcdoc


def test_page_layout_follows_other_projects():
    """見出しの形は他のプロジェクトと同じ（streamlit スキル §11）: `st.title`＋説明文（文言は config.py。
    ユーザーが調整するのでテストでは固定しない）、「ℹ️ プログラム説明」の開閉枠、
    セクション名だけの `st.subheader`（単一の用途なので Step 番号は付けない）。"""
    import config

    at = _app()
    assert [t.value for t in at.title] == [config.TITLE]
    assert config.SUBTITLE in [m.value for m in at.markdown]
    assert [e.label for e in at.expander] == ["ℹ️ プログラム説明"]
    assert [h.value for h in at.subheader] == ["ファイルのアップロード", "図面の表示"]
    assert any("検索した文字を赤く" in i.value for i in at.info)  # 説明は st.info（他と同じ）


def test_no_files_shows_prompt_and_no_selector():
    at = _app()
    assert _infos(at) == ["DXF ファイルをアップロードしてください。"]
    assert len(at.selectbox) == 0 and len(at.get("iframe")) == 0


def test_two_files_can_be_chosen_and_modes_follow_the_file():
    at = _app()
    _upload(at, [PLAIN, DIFF])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf", "diff.dxf"]
    # 先頭の通常の DXF: Search・操作・ズーム感度だけ
    assert any("通常のDXF" in c and "1 件" in c for c in _captions(at))
    assert "<h4>Search</h4>" in _viewer_html(at) and '<input type="checkbox" data-layer' not in _viewer_html(at)
    # 差分DXFへ切り替える: レイヤー一覧も出る
    at.selectbox(key="selected_file_id").select("diff.dxf").run()
    assert any("差分DXF" in c and "5 件" in c for c in _captions(at))
    assert "<h4>Search</h4>" in _viewer_html(at) and '<input type="checkbox" data-layer="ADDED"' in _viewer_html(at)


def test_legacy_diff_dxf_is_shown_with_layer_panel_and_legacy_caption():
    at = _app()
    _upload(at, [_file("legacy.dxf", make_dxf(LEGACY_LAYERS))])
    assert any("差分DXF" in c and "旧形式" in c and "5 件" in c for c in _captions(at))
    assert '<input type="checkbox" data-layer="ADDED"' in _viewer_html(at)


def test_files_can_be_added_later():
    """あとからファイルを足すと、一覧に増える（file_uploader は現在の全ファイルを返す）。

    足したあとも選んでいた図面のままか、は AppTest では確かめられない（AppTest はアップロードのたびに
    file_id を作り直す。実際の Streamlit では、アップロード済みのファイルの file_id は変わらない）。実ブラウザで確認する。"""
    at = _app()
    _upload(at, [PLAIN])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf"]
    _upload(at, [PLAIN, DIFF])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf", "diff.dxf"]
    _upload(at, [PLAIN, DIFF, _file("third.dxf", make_dxf(None, labels={"0": "THIRD"}))])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf", "diff.dxf", "third.dxf"]


def test_removing_the_selected_file_returns_to_the_first():
    """選んでいたファイルを外すと、残りの先頭に戻る（外したファイルの表示が残らない）。"""
    at = _app()
    _upload(at, [PLAIN, DIFF])
    at.selectbox(key="selected_file_id").select("diff.dxf").run()
    _upload(at, [PLAIN])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf"]
    assert any("通常のDXF" in c for c in _captions(at))
    assert not any("差分DXF" in c for c in _captions(at))


def test_removing_all_files_returns_to_prompt():
    at = _app()
    _upload(at, [PLAIN])
    _upload(at, [])
    assert _infos(at) == ["DXF ファイルをアップロードしてください。"]
    assert len(at.get("iframe")) == 0


def test_non_dxf_files_are_ignored_and_counted():
    at = _app()
    _upload(at, [PLAIN, _file("memo.txt", b"x"), _file("UPPER.DXF", make_dxf(None, labels={"0": "UP"}))])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf", "UPPER.DXF"]  # 拡張子は大文字小文字を問わない
    assert any("DXF 以外の 1 件は無視しました" in c for c in _captions(at))


def test_same_name_files_are_told_apart():
    at = _app()
    _upload(at, [PLAIN, _file("plain.dxf", make_dxf(None, labels={"0": "OTHER"}))])
    assert at.selectbox(key="selected_file_id").options == ["plain.dxf", "plain.dxf (2)"]


def test_unreadable_dxf_shows_error_and_other_files_still_work():
    at = _app()
    _upload(at, [PLAIN, _file("broken.dxf", b"not a dxf at all")])
    at.selectbox(key="selected_file_id").select("broken.dxf").run()
    assert not at.exception
    assert len(at.error) == 1 and "broken.dxf" in at.error[0].value
    assert len(at.get("iframe")) == 0
    at.selectbox(key="selected_file_id").select("plain.dxf").run()
    assert len(at.error) == 0 and len(at.get("iframe")) == 1


def test_uploaded_files_are_not_kept_in_session_state():
    """UploadedFile を session_state に溜めない（外したファイルが残らないようにする）。キーは選択中の file_id だけ。"""
    at = _app()
    _upload(at, [PLAIN, DIFF])
    kept = {k for k in at.session_state.keys() if k != "dxf_uploader"}
    assert kept <= {"selected_file_id"}


def test_icadsx_layout_name_is_shown_in_caption():
    """ペーパースペース「ICADSX Layout」を描いた図面では、表示中のレイアウト名を caption に出す。"""
    at = _app()
    _upload(at, [_file("icadsx.dxf", make_paper_layout_dxf())])
    assert any("通常のDXF" in c and PAPER_LAYOUT in c and "2 件" in c for c in _captions(at))
    _upload(at, [PLAIN])
    assert not any(PAPER_LAYOUT in c for c in _captions(at))
