"""
このテストが守るもの: ICADSX で作られた図面（図面枠・図面情報をペーパースペース「ICADSX Layout」に持つもの）が、
DXF-browser-viewer で図面枠・図面情報つきで表示されること（モデル空間だけを描いて図面枠が出ない状態に戻さない）。

不具合（2026-12-02）:
    EE7301-470-25A.dxf で、図面枠や図面情報が表示されなかった（DXF-viewer では表示される）。原因は、viewer が
    モデル空間だけを描いていたこと。この種の図面は、図面枠・図面情報・寸法込みの完成図を「ICADSX Layout」
    （ペーパースペース）に VIEWPORT 越しに持つ。DXF-viewer と同じく、このレイアウトがあればそれを描く。
    実測（EE5322-455-01B）: ペーパースペースの文字 432 件、モデル空間の文字 331 件。

実データは sample-dxf（Tools 直下の共有データ置き場）から、ファイル名で再帰探索して引く。
見つからなければ skip せず fail する（データの欠落を黙って緑にしない）。
合成 DXF での振り分けの検証は tests/unit/test_viewer_service.py。
"""
import os

from model.dxf_preview import PAPER_LAYOUT_NAME, render_drawing_svg
from model.viewer_service import build_viewer

SAMPLE_NAME = "EE5322-455-01B.dxf"  # curated の problems/。カタログ上「図面枠が Paper Space にのみ存在」
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SAMPLE_DIR = os.path.normpath(os.path.join(_PROJECT_ROOT, "..", "sample-dxf"))  # Tools/sample-dxf（隣のプロジェクトと共有）


def _find_sample(name):
    for dirpath, dirnames, filenames in os.walk(SAMPLE_DIR):
        dirnames.sort()
        if name in filenames:
            return os.path.join(dirpath, name)
    raise AssertionError(f"{name} が {SAMPLE_DIR} 以下に見つからない（skip せず fail する）")


def test_real_icadsx_drawing_shows_paper_layout_with_more_texts_than_model_space():
    data = open(_find_sample(SAMPLE_NAME), "rb").read()
    page = build_viewer(data, 720)
    model_only = render_drawing_svg(data, collect_texts=True)
    assert page.layout_name == PAPER_LAYOUT_NAME and not page.empty
    assert page.text_count > len(model_only.texts)  # 図面枠・図面情報の文字が増えている
