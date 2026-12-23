"""The published numbers are the measured ones."""

import json
from pathlib import Path

from wys.report import markdown

DOCS = Path(__file__).resolve().parents[2] / "docs"
RESULT = json.loads((DOCS / "evaluation.json").read_text("utf-8"))


def test_the_report_says_what_was_measured():
    assert (DOCS / "EVALUATION.md").read_text("utf-8") == markdown(RESULT)


def test_the_readme_quotes_what_was_measured():
    readme = (DOCS.parent / "README.md").read_text("utf-8")
    newest, second = RESULT["newest"], RESULT["second"]
    intervals = second["intervals"]
    everyone = {
        "Model": (
            newest["scores"]["Extra trees"],
            newest["in_use"]["careful"],
            intervals["careful"],
        ),
        "One number": (
            second["one_number"],
            second["one_number"]["in_use"]["careful"],
            second["one_number"]["in_use"]["careful"]["interval"],
        ),
        "Fixed rule": (newest["scores"]["Fixed rule"], newest["in_use"]["rule"], intervals["rule"]),
    }
    for name, (score, use, interval) in everyone.items():
        row = next(x for x in readme.splitlines() if x.strip("| *").startswith(name))
        low, high = interval["caught_of_moved"]
        assert f"{use['caught_of_moved']:.0%} ({low:.0%} to {high:.0%})" in row
        low, high = interval["false_per_100_days"]
        assert f"{use['false_per_100_days']:.1f} ({low:.1f} to {high:.1f})" in row
        low, high = score["roc_auc_95"]
        assert f"{score['roc_auc']:.3f} ({low:.3f} to {high:.3f})" in row
        assert f"{score['pr_auc']:.3f}" in row
    month = second["market"]["in_use"]["careful"]
    assert f"{month['listed']} of its {month['alarms']} alarms" in readme
