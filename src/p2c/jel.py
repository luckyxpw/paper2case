"""Validate three-character JEL codes against the frozen official AEA registry."""

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def valid_jel_codes() -> frozenset[str]:
    path = Path(__file__).with_name("resources") / "jel_codes.json"
    return frozenset(json.loads(path.read_text(encoding="utf-8"))["codes"])


def validate_jel_pair(x: list[str], y: list[str]) -> None:
    for label, codes in (("x_jel", x), ("y_jel", y)):
        if not 1 <= len(codes) <= 3 or len(codes) != len(set(codes)):
            raise ValueError(f"{label} requires 1-3 distinct JEL codes")
        if any(code not in valid_jel_codes() for code in codes):
            raise ValueError(f"{label} contains a nonexistent three-character AEA JEL code")


def registry_from_aea_xml(raw: bytes, *, retrieved_on: str) -> dict:
    """Regenerate the frozen list from AEA's official XML without network I/O."""
    codes = sorted({
        node.text.strip() for node in ET.fromstring(raw).iter("code")
        if node.text and re.fullmatch(r"[A-Z][0-9]{2}", node.text.strip())
    })
    if not codes:
        raise ValueError("AEA XML contains no three-character JEL codes")
    return {
        "source": "https://www.aeaweb.org/econlit/classificationTree.xml",
        "source_page": "https://www.aeaweb.org/econlit/jelCodes.php?view=jel",
        "retrieved_on": retrieved_on,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "codes": codes,
    }
