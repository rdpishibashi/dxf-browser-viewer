"""
このテストが守るもの: model/viewer_service.py が、アップロードされた DXF を

- 差分DXF（モデル空間の図形がすべて現行の5レイヤー ADDED/DELETED/UNCHANGED/UNCHANGED_OFFSET_OLD/
  UNCHANGED_OFFSET_NEW のどれかにある）か、通常の DXF かに正しく振り分け、
- 差分DXFには左パネルにレイヤー一覧・表示プリセットを、通常の DXF には Search・操作・ズーム感度だけを持つ
  viewer の HTML を作る（どちらも Search つき）こと。

旧7レイヤー（OLD_DELETED・OLD_ALL など）の差分DXFには対応せず、通常の DXF として扱う
（2026-12-01 ユーザー決定: 複雑化するので対応しない）。合成 DXF だけで検証する。
"""
import re

import pytest

from conftest import DIFF_LAYERS, LEGACY_LAYERS, PAPER_LAYOUT, make_dxf, make_empty_dxf, make_paper_layout_dxf
from model.viewer_service import DIFF_LAYER_NAMES, MODE_DIFF, MODE_DRAWING, build_viewer, is_diff_dxf


def test_diff_layer_names_are_the_five_current_layers():
    assert DIFF_LAYER_NAMES == set(DIFF_LAYERS)


@pytest.mark.parametrize("layers, expected", [
    (DIFF_LAYERS, True),                                   # 5レイヤーすべて
    (["ADDED"], True),                                     # 一部だけ（完全新規図面 *_vs_none.dxf は ADDED のみ）
    (["ADDED", "UNCHANGED"], True),
    (DIFF_LAYERS + ["0"], False),                          # レイヤー 0 の図形が混ざる＝通常の DXF
    (["ADDED", "WIRE"], False),                            # 他のレイヤーが混ざる
    (None, False),                                         # 全部レイヤー 0
    (LEGACY_LAYERS, False),                                # 旧7レイヤーは対象にしない
    (["OLD_DELETED", "NEW_ADDED"], False),
])
def test_is_diff_dxf(layers, expected):
    assert is_diff_dxf(make_dxf(layers)) is expected


def test_empty_dxf_is_not_diff():
    assert is_diff_dxf(make_empty_dxf()) is False


def test_diff_dxf_viewer_has_layer_panel_presets_and_search():
    page = build_viewer(make_dxf(DIFF_LAYERS, off=["UNCHANGED_OFFSET_OLD"]), 720)
    assert page.mode == MODE_DIFF and not page.empty
    assert page.text_count == 5  # DXF 上で OFF のレイヤーの文字も、プレビューでは描かれるので検索できる
    assert len(re.findall(r'<input type="checkbox" data-layer="[A-Z_]+"', page.html)) == 5
    assert "<button data-preset" in page.html and "<h4>Search</h4>" in page.html
    assert page.html.index("<h4>Search</h4>") < page.html.index("<h4>表示プリセット</h4>")


def test_plain_dxf_viewer_has_only_search_operations_and_zoom_sensitivity():
    page = build_viewer(make_dxf(None, labels={"0": "HELLO"}), 720)
    assert page.mode == MODE_DRAWING and not page.empty and page.text_count == 1
    assert '<input type="checkbox" data-layer' not in page.html  # レイヤー一覧は出さない
    assert "<button data-preset" not in page.html and "<h4>表示プリセット</h4>" not in page.html
    for marker in ("<h4>Search</h4>", 'id="fit"', 'id="fs"', 'id="pop"', "ズーム感度", "data-zoom-sens"):
        assert marker in page.html, marker


def test_legacy_seven_layer_dxf_is_shown_as_plain_dxf():
    page = build_viewer(make_dxf(LEGACY_LAYERS), 720)
    assert page.mode == MODE_DRAWING
    assert '<input type="checkbox" data-layer' not in page.html


def test_empty_dxf_gives_empty_page_message():
    page = build_viewer(make_empty_dxf(), 720)
    assert page.empty and page.text_count == 0
    assert "描画対象のエンティティがありません" in page.html


def test_height_is_applied_and_html_is_self_contained():
    page = build_viewer(make_dxf(DIFF_LAYERS), 555)
    assert "height:555px" in page.html
    assert "<script src" not in page.html and "<link " not in page.html and "http://" not in page.html.replace(
        "http://www.w3.org/2000/svg", "")


def test_unreadable_bytes_raise():
    with pytest.raises(Exception):
        build_viewer(b"this is not a dxf file", 720)


# ICADSX の図面: 図面枠・図面情報はペーパースペース「ICADSX Layout」にある（DXF-viewer と同じ規則で、名前があればそれを描く）

def test_dxf_with_icadsx_layout_shows_the_paper_layout_with_search_index():
    page = build_viewer(make_paper_layout_dxf(), 720)
    assert page.mode == MODE_DRAWING and not page.empty
    assert page.layout_name == PAPER_LAYOUT
    assert page.text_count == 2  # FRAME-TEXT（ペーパースペース）と MODEL-TEXT（ビューポート越しのモデル空間）


def test_dxf_without_icadsx_layout_shows_model_space():
    page = build_viewer(make_dxf(None, labels={"0": "HELLO"}), 720)
    assert page.layout_name is None and page.text_count == 1


def test_empty_icadsx_layout_falls_back_to_model_space():
    """ペーパースペース「ICADSX Layout」に何も描かれなければ、モデル空間で描き直す（図面が真っ白にならない）。"""
    page = build_viewer(make_paper_layout_dxf(paper_content=False), 720)
    assert page.layout_name is None and not page.empty
    assert page.text_count == 1  # MODEL-TEXT


def test_diff_dxf_ignores_paper_layout():
    """差分DXFの描画・判定はモデル空間だけ（レイヤー一覧つきのまま。layout_name は付かない）。"""
    page = build_viewer(make_dxf(DIFF_LAYERS), 720)
    assert page.mode == MODE_DIFF and page.layout_name is None
