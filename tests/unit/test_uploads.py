"""
このテストが守るもの: アップロードされたファイルの扱い（model/uploads.py。streamlit 非依存）。
- DXF の判定は拡張子だけ（大文字小文字を問わない）
- 一覧の名前: 同じ名前のファイルは2つ目から (2)(3) を付けて区別する（file_id で引ける）
- 一覧の幅: 最長の名前に合わせ、240〜640px に収める
"""

from types import SimpleNamespace

import pytest

from model.uploads import display_names, is_dxf_name, selector_width


@pytest.mark.parametrize("name, expected", [
    ("EE1234-567-01A.dxf", True),
    ("A.DXF", True),
    ("a.Dxf", True),
    ("list.xlsx", False),
    ("dxf", False),
    ("a.dxf.bak", False),
])
def test_is_dxf_name(name, expected):
    assert is_dxf_name(name) is expected


def test_display_names_distinguishes_same_names_by_order():
    files = [SimpleNamespace(name="A.dxf", file_id="1"), SimpleNamespace(name="B.dxf", file_id="2"),
             SimpleNamespace(name="A.dxf", file_id="3"), SimpleNamespace(name="A.dxf", file_id="4")]
    assert display_names(files) == {"1": "A.dxf", "2": "B.dxf", "3": "A.dxf (2)", "4": "A.dxf (3)"}


def test_selector_width_follows_longest_name_within_bounds():
    assert selector_width(["A.dxf"]) == 240                       # 短い名前でも最小幅
    assert selector_width(["x" * 20 + ".dxf"]) == 14 * 24 + 60    # 名前の長さに合わせる
    assert selector_width(["x" * 200]) == 640                     # 長すぎる名前は最大幅
    assert selector_width([]) == 240
