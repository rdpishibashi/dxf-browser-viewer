"""アップロードされたファイルの扱い（モデル層。streamlit 非依存）。

`UploadedFile` は `name`・`file_id` を持つ任意のオブジェクトとして扱う（テストでは代わりのオブジェクトを渡せる）。
"""

from typing import Dict, Iterable, List

# 「表示する図面」の一覧の幅（px）: 最長のファイル名に合わせ、この範囲に収める
SELECTOR_MIN_WIDTH_PX = 240
SELECTOR_MAX_WIDTH_PX = 640


def is_dxf_name(name: str) -> bool:
    """拡張子が .dxf（大文字小文字を問わない）か。"""
    return name.lower().endswith(".dxf")


def display_names(files: Iterable) -> Dict[str, str]:
    """file_id → 一覧に出す名前。同じ名前のファイルが複数あるときは2つ目から (2)(3) を付けて区別する。"""
    seen: Dict[str, int] = {}
    names: Dict[str, str] = {}
    for f in files:
        seen[f.name] = seen.get(f.name, 0) + 1
        names[f.file_id] = f.name if seen[f.name] == 1 else f"{f.name} ({seen[f.name]})"
    return names


def selector_width(names: List[str]) -> int:
    """一覧（selectbox）の幅。全幅だとメニューと認識されにくいので、最長の名前に合わせて狭める。"""
    longest = max((len(n) for n in names), default=0)
    return max(SELECTOR_MIN_WIDTH_PX, min(SELECTOR_MAX_WIDTH_PX, 14 * longest + 60))
