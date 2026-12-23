"""The published numbers are the measured ones."""

import json
from pathlib import Path

from wys.report import markdown

DOCS = Path(__file__).resolve().parents[2] / "docs"
RESULT = json.loads((DOCS / "evaluation.json").read_text("utf-8"))


def test_the_report_says_what_was_measured():
    assert (DOCS / "EVALUATION.md").read_text("utf-8") == markdown(RESULT)


def test_the_readme_quotes_the_measured_result():
    main = RESULT["newest"]["scores"]["Extra trees"]
    rule = RESULT["newest"]["scores"]["Fixed rule"]
    readme = (DOCS.parent / "README.md").read_text("utf-8")
    for number in (main["roc_auc"], *main["roc_auc_95"], rule["roc_auc"]):
        assert f"{number:.3f}" in readme
