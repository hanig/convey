"""Static, route-aware checks for delivered SVG (python -m eval.graders.svg_grader)."""

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if __package__:
    from . import INTEGRITY, check, has_failures, result
else:  # Also support python eval/graders/svg_grader.py ...
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from graders import INTEGRITY, check, has_failures, result

_NAMESPACE = "{http://www.w3.org/2000/svg}"
_NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
_VIEW_BOX = re.compile(r"\s*" + r"(?:\s*,\s*|\s+)".join([_NUMBER] * 4) + r"\s*")
_CLASS = re.compile(r"\.[-_a-zA-Z][\w-]*[^{}]*\{")
_DASH = re.compile(r"(?<![\w-])stroke-dasharray\s*:", re.I)


def grade_svg(path, *, route="browser"):
    if route not in {"browser", "mupdf"}:
        raise ValueError(f"Unknown SVG route: {route}")
    report = result()
    integrity = report[INTEGRITY]
    try:
        root = ET.parse(Path(path)).getroot()
        if root.tag not in {"svg", _NAMESPACE + "svg"}:
            raise ValueError("Expected an SVG document root")
    except (OSError, ET.ParseError, ValueError) as exc:
        integrity["svg_markup"] = check("fail", str(exc))
        return report
    integrity["svg_markup"] = check("pass", "Parsed SVG XML")
    text_count = image_count = 0
    groups = []
    features = {"marker": 0, "class_based_style": 0, "stroke-dasharray": 0}
    for node in root.iter():
        tag = node.tag.removeprefix(_NAMESPACE)
        style = node.get("style", "")
        if tag == "style":
            style += "".join(node.itertext())
            features["class_based_style"] += bool(_CLASS.search(re.sub(r"/\*.*?\*/", "", style, flags=re.S)))
        if tag == "marker":
            features["marker"] += 1
        features["stroke-dasharray"] += "stroke-dasharray" in node.attrib or bool(_DASH.search(style))
        if tag == "text" and "".join(node.itertext()).strip():
            text_count += 1
        if tag == "image" or "data:image/" in style.lower() or any("data:image/" in value.lower() for value in node.attrib.values()):
            image_count += 1
        if tag == "g" and node.get("id"):
            groups.append(node.get("id"))
    view_box = root.get("viewBox", "")
    numbers = [float(value) for value in re.findall(_NUMBER, view_box)] if _VIEW_BOX.fullmatch(view_box) else []
    valid = len(numbers) == 4 and all(map(math.isfinite, numbers)) and min(numbers[2:]) > 0
    integrity["view_box"] = check("pass" if valid else "fail", view_box or "Missing viewBox")
    integrity["live_text"] = check("pass" if text_count else "fail", {"count": text_count})
    integrity["embedded_raster"] = check("fail" if image_count else "pass", {"count": image_count})
    integrity["route_compatibility"] = check("fail" if route == "mupdf" and any(features.values()) else "pass", {
        feature: {"count": count, "detail": ("absent" if not count else "allowed (browser route)"
                                             if route == "browser" else "flagged (mupdf route)")}
        for feature, count in features.items()
    })
    integrity["render"] = check("unverified", f"Static XML checks do not exercise the {route} renderer.")
    report.update(route=route, named_groups=groups)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--route", choices=("browser", "mupdf"), default="browser")
    args = parser.parse_args(argv)
    report = grade_svg(args.path, route=args.route)
    print(json.dumps(report, indent=2))
    return int(has_failures(report))


if __name__ == "__main__":
    raise SystemExit(main())
