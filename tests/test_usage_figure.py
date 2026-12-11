"""The usage diagram must also work in SVG readers without HTML support."""

from pathlib import Path
import xml.etree.ElementTree as ET

import pytest


ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


@pytest.mark.parametrize('relative', ['figures/usage_flow.svg', 'docs/figures/usage_flow.svg'])
def test_usage_svg_has_native_labels_and_all_stages(relative):
    content = (ROOT / relative).read_text(encoding='utf-8')
    for forbidden in ('foreignObject', 'switch', 'Text is not SVG'):
        assert forbidden not in content
    root = ET.fromstring(content)
    labels = root.findall(f'.//{SVG}text')
    text = '\n'.join(''.join(label.itertext()) for label in labels)
    for expected in ('描述研究想法', '设计审查', '按清单提供数据', '自动运行 Stata',
                     '⓪', '①', '②', '③', '④', '⑤', 'design_options.md', 'design_options.json',
                     'query_spec.json', 'retrieval.json',
                     'ledger.md', 'plan.json', 'data_request.md', 'report.md'):
        assert expected in text
    # Some standalone SVG readers fail to inherit alignment and font from <g>.
    assert all('text-anchor' in label.attrib and 'font-family' in label.attrib
               and 'font-size' in label.attrib for label in labels)
    assert 'Microsoft YaHei' in content and 'Noto Sans CJK SC' in content
    assert root.get('content')  # Keep the editable diagram embedded.


def test_usage_svg_copies_are_identical():
    assert (ROOT / 'figures/usage_flow.svg').read_bytes() == (
        ROOT / 'docs/figures/usage_flow.svg').read_bytes()


@pytest.mark.parametrize('relative', ['figures/usage_flow.svg', 'docs/figures/usage_flow.svg'])
def test_usage_svg_preserves_bold_titles_and_file_rows(relative):
    root = ET.parse(ROOT / relative).getroot()
    labels = root.findall(f'.//{SVG}text')
    bold = [''.join(label.itertext()) for label in labels
            if label.get('font-weight') in ('bold', '700')]
    for title in ('描述研究想法', '设计审查', '按清单提供数据', '自动运行 Stata'):
        assert any(title in text for text in bold)
    for output in ('query_spec.json', 'plan.json', 'report.md', '诊断通过 ≠ 识别成立'):
        assert any(output in text for text in bold)
