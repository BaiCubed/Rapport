import pytest

from rapport.cli import main
from rapport.reproduce.results import RESULTS


def test_demo(capsys):
    assert main(["demo", "--fast"]) == 0
    text = capsys.readouterr().out
    assert "\033" not in text  # no colour codes outside a terminal
    assert text.count("kept as a rule") == 2 and text.count("you confirmed this before") == 2
    assert "5 requests, 2 questions" in text


def test_reproduce(capsys):
    assert main(["reproduce", "--list"]) == 0
    listed = capsys.readouterr().out
    assert all(name in listed for name in RESULTS)
    assert main(["reproduce", "budget", "units"]) == 0
    text = capsys.readouterr().out
    assert "Rapport by ask budget" in text and "0.476" in text
    assert main(["reproduce", "budget", "units", "--markdown"]) == 0
    page = capsys.readouterr().out
    assert page.startswith("# Results") and page.count("\n## ") == 2 and page.count("\n### ") == 2


@pytest.mark.parametrize("arguments", [
    ["reproduce", "nothing"], ["run", "nobody", "--personalalign", "x", "--out", "y"],
    ["run", "p-true", "--personalalign", "x", "--out", "y"],
    ["run", "self-ask", "--personalalign", "x", "--out", "y"], ["report", "/no/such/folder"],
    ["fit", "--personalalign", "x", "--fingertip", "y", "--out", "z.json"],
])  # fmt: skip
def test_mistakes_are_explained(arguments, capsys):
    assert main(arguments) == 2
    assert capsys.readouterr().err.startswith("rapport: ")
