"""The published numbers are the measured ones."""

import json
from pathlib import Path

from wys.prose import markdown

DOCS = Path(__file__).resolve().parents[2] / "docs"
RESULT = json.loads((DOCS / "evaluation.json").read_text("utf-8"))


def test_the_report_says_what_was_measured():
    assert (DOCS / "EVALUATION.md").read_text("utf-8") == markdown(RESULT)


def test_the_readme_quotes_what_was_measured():
    readme = (DOCS.parent / "README.md").read_text("utf-8")
    newest, second = RESULT["newest"], RESULT["second"]
    alone, published = (
        second["rivals"]["alone"]["careful"],
        second["rivals"]["published"]["in_use"]["careful"],
    )
    everyone = {
        "Model": (newest["in_use"]["careful"], second["intervals"]["careful"]),
        "One signal": (alone, alone["interval"]),
        "Published signals": (published, published["interval"]),
        "Fixed rule": (second["rivals"]["rule"], second["rivals"]["rule"]["interval"]),
    }
    for name, (use, interval) in everyone.items():
        row = next(
            x for x in readme.splitlines() if x.startswith("|") and x.strip("| *").startswith(name)
        )
        low, high = interval["caught_of_moved"]
        assert f"{use['caught_of_moved']:.0%} ({low:.0%} to {high:.0%})" in row
        low, high = interval["false_per_100_days"]
        assert f"{use['false_per_100_days']:.1f} ({low:.1f} to {high:.1f})" in row
        assert row.endswith(f"| {use['caught_in_5s']:.0%} | {use['median_seconds']:.0f} s |")
    for who, sentence in (("model", "{} of its {} alarms"), ("alone", "{} of {}")):
        months = [m["detectors"][who]["careful"] for m in second["months"].values()]
        assert (
            sentence.format(sum(m["listed"] for m in months), sum(m["alarms"] for m in months))
            in readme
        )
    late = {row["delay"]: f"{row['losing']:.0%}" for row in second["seconds"]["rows"]}
    assert f"in {late[5]} of" in readme and f"it is {late[0]}" in readme
