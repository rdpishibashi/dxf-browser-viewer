"""
このテストが守るもの: model/viewer_service.py が、アップロードされた DXF を

- 差分DXF（モデル空間の図形がすべて現行の5レイヤー ADDED/DELETED/UNCHANGED/UNCHANGED_OFFSET_OLD/
  UNCHANGED_OFFSET_NEW のどれかにある）か、通常の DXF かに正しく振り分け、
- 差分DXFには左パネルにレイヤー一覧・表示プリセットを、通常の DXF には Search・操作・ズーム感度だけを持つ
  viewer の HTML を作る（どちらも Search つき）こと。

旧形式の差分DXF（OLD_DELETED・NEW_ADDED・OLD_ALL・NEW_ALL など）は、現行5レイヤーの名前に読み替えて
レイヤー一覧つきで出す（2026-12-03 ユーザー決定。2026-12-01 の「対応しない」を覆した）。合成 DXF だけで検証する。
"""
import re

import pytest

from conftest import DIFF_LAYERS, LEGACY_LAYERS, LEGACY_NO_OFFSET_LAYERS, PAPER_LAYOUT, make_dxf, make_empty_dxf, make_paper_layout_dxf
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
    (LEGACY_LAYERS, True),                                 # 旧形式（7レイヤー）は読み替えて差分DXFとして扱う
    (LEGACY_NO_OFFSET_LAYERS, True),                       # 旧形式・オフセット補正なし
    (["OLD_DELETED", "NEW_ADDED"], True),
    (["NEW_ADDED", "NEW_ALL"], True),                      # 旧形式の完全新規図面（*_vs_none.dxf）
    (LEGACY_LAYERS + ["0"], False),                        # 旧形式でも他のレイヤーが混ざれば通常の DXF
    (["ADDED", "OLD_ALL"], False),                         # 新旧の名前の混在は通常の DXF
    (["OLD_ALL", "NEW_ALL"], False),                       # 複製のレイヤーだけ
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


def _layer_rows(html: str) -> dict:
    """viewer の HTML のレイヤー一覧から {レイヤー名: (無効か, 件数)}。"""
    rows = re.findall(r'data-layer="([A-Z_]+)" (disabled|checked)>.*?<span class="cnt">(\d+)</span>', html)
    return {name: (state == "disabled", int(count)) for name, state, count in rows}


def test_legacy_seven_layer_dxf_has_layer_panel_presets_and_search_without_copies():
    page = build_viewer(make_dxf(LEGACY_LAYERS), 720)
    assert page.mode == MODE_DIFF and page.legacy_diff and not page.empty
    assert page.text_count == 5  # OLD_ALL・NEW_ALL の文字は複製なので数えない
    assert _layer_rows(page.html) == {name: (False, 2) for name in DIFF_LAYERS}  # 現行5レイヤー・各2図形（線と文字）
    assert "<button data-preset" in page.html and "<h4>Search</h4>" in page.html
    assert "OLD_ALL" not in page.html and "NEW_ALL" not in page.html


def test_legacy_without_offset_layers_disables_the_two_offset_rows():
    page = build_viewer(make_dxf(LEGACY_NO_OFFSET_LAYERS), 720)
    assert page.mode == MODE_DIFF and page.legacy_diff and page.text_count == 3
    rows = _layer_rows(page.html)
    assert rows["UNCHANGED_OFFSET_NEW"] == (True, 0) and rows["UNCHANGED_OFFSET_OLD"] == (True, 0)
    assert rows["ADDED"] == (False, 2) and rows["DELETED"] == (False, 2) and rows["UNCHANGED"] == (False, 2)


@pytest.mark.parametrize("layers", [DIFF_LAYERS, LEGACY_LAYERS])
def test_offset_layer_labels_have_no_coordinate_suffix(layers):
    """レイヤー一覧のオフセット2行は「（NEW）」「（OLD）」と表示する（共有の dxf_preview.py の「…座標」から差し替える）。"""
    html = build_viewer(make_dxf(layers), 720).html
    assert "オフセット一致（NEW）" in html and "オフセット一致（OLD）" in html
    assert "座標）" not in html


def test_current_diff_dxf_is_not_marked_legacy():
    assert build_viewer(make_dxf(DIFF_LAYERS), 720).legacy_diff is False


@pytest.mark.parametrize("layers", [LEGACY_LAYERS + ["0"], ["ADDED", "OLD_ALL"], ["OLD_ALL", "NEW_ALL"]])
def test_legacy_lookalikes_stay_plain_dxf(layers):
    page = build_viewer(make_dxf(layers), 720)
    assert page.mode == MODE_DRAWING and not page.legacy_diff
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
