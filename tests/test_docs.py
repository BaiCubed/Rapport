"""What the README and the docs say is what the records say. After new records, these tests name every line to change."""

import ast
import re
from pathlib import Path

import numpy as np
import pytest

from rapport.bench.run import METHODS
from rapport.features import FEATURES
from rapport.reproduce import results
from rapport.reproduce.records import folder, runs

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


def table(name):
    return results.RESULTS[name]().rows


def span(values, digits=0):
    return f"{min(values):.{digits}f} to {max(values):.{digits}f}"


def test_numbers_of_the_readme():
    full, short, helped = (table("cold-start")[i::3] for i in range(3))
    first_app = lambda rows: span([row[4] for row in rows])  # noqa: E731
    kept = next(row[2] for row in table("evolution") if row[0] == "All, pooled")
    ours = table("rapport-vs-self-ask")[-1][1]
    files = (np.load(path) for path in folder().glob("*/*.npz"))
    records = sum(len(file["policy"]) for file in files if "policy" in file)
    for text in (
        f"for {first_app(short)}% of the requests. With the full history it is {first_app(full)}%",
        f"about {span([row[3] for row in helped])}% of the requests and gets {first_app(helped)}% right",
        f"{kept.value:+.2f} points of success for new users (95% interval {kept.low:.2f} to {kept.high:.2f}), "
        f"with a gain for {kept.better} of 82 people",
        f"Rapport is {ours.value:.2f} points ahead of self-ask (95% interval {ours.low:.2f} to {ours.high:.2f})",
        f"All {len(results.RESULTS)} tables",
        f"{len(METHODS)} methods",
        f"outcomes of {records:,} recorded runs",
        f"over {sum(map(len, FEATURES.values()))} signals",
    ):
        assert text in README
    assert f"The outcomes of {records:,} runs" in (ROOT / "docs/data.md").read_text(encoding="utf-8")


def test_other_words_of_the_readme():
    """Claims without a number."""
    pooled = {row[0]: row[2] for row in table("evolution") if row[0].endswith(", pooled")}
    assert all(gain.significant and gain.value > 0 for gain in pooled.values())  # every trigger gains from kept answers
    near = {row[0]: row[1:] for row in table("main") + table("backbones") if row[0] in ("P(True)", "KnowNo")}
    assert not any(cell.significant for row in near.values() for cell in row if isinstance(cell, results.Gain))  # it matches them


def test_budgets_in_the_docs():
    r, text = runs("qwen3-vl-4b"), (ROOT / "docs/your-agent.md").read_text(encoding="utf-8")
    for budget in (20, 40):
        names = [f"{method}@{budget}" for method in ("rapport", "cold3/rapport", "cold3/rapport.cold-budget")]
        assert "| ".join([f"| {budget}% ", *(f"{r[name].ask_rate:.0f}% " for name in names)]) + "|" in text


def test_the_ranker_in_the_docs():
    text = (ROOT / "docs/your-agent.md").read_text(encoding="utf-8")
    accuracy = {row[:2]: row[3] for row in table("ranker-data")}
    lost = [accuracy[b, "100%"] - accuracy[b, "10%"] for b, _ in accuracy]
    assert f"loses {span([x for x in lost if x], 1)} points of first-app accuracy" in text
    assert f"AUROC of {span([row[-1] for row in table('ranker-transfer')], 2)}" in text


def test_registered_numbers_in_the_docs():
    text = (ROOT / "docs/preregistration.md").read_text(encoding="utf-8")
    for name in ("H1", "H2"):
        gains = results.primary()[name].values()
        assert f"| {' | '.join(f'{g.value:+.2f}' for g in gains)} |" in text
        assert f"| p | {' | '.join('<0.001' if g.p_holm < 0.001 else f'{g.p_holm:.3f}' for g in gains)} |" in text
    rows = {row[0]: row[4] for row in table("second-dataset-registered")}
    for name in ("Keeping the answers, all triggers", "Rapport over self-ask, full history"):
        assert re.search(rf"{re.escape(f'{rows[name].value:+.2f}')}[^\n]*? {re.escape(rows[name].interval)}", text)


def test_the_results_page():
    page = (ROOT / "docs/results.md").read_text(encoding="utf-8")
    assert page == results.page(list(results.RESULTS)) + "\n", "run: rapport reproduce --markdown > docs/results.md"


def test_descriptions_of_the_pictures():
    found = re.findall(r'<img src="assets/([\w-]+)-light\.svg"[^>]*? alt="([^"]+)"', README)
    assert len(found) == README.count("<picture>") == 7
    for name, alt in found:
        for kind in ("light", "dark", *(["narrow"] if name != "hero" else [])):
            assert f"assets/{name}-{kind}.svg" in README
            assert f"<title>{alt}</title>" in (ROOT / f"assets/{name}-{kind}.svg").read_text(encoding="utf-8")


def anchor(heading):
    """The link target that GitHub makes from a heading."""
    plain = re.sub(r"[*`]|\]\([^)]*\)|\[", "", heading.strip().lower())
    return re.sub(r"[^\w\- ]", "", plain).replace(" ", "-")


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_links(page):
    text = page.read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src|srcset)="([^"]+)"', text)
    assert links
    for link in links:
        if re.match(r"https://|\.\./\.\./actions/", link):
            continue
        target, _, place = link.partition("#")
        file = (page.parent / target).resolve() if target else page
        assert file.exists(), link
        if place:
            headings = re.findall(r"^#+ (.+)$", file.read_text(encoding="utf-8"), re.M)
            assert place in map(anchor, headings), link


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_code_blocks_are_python(page):
    for block in re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S):
        ast.parse(block)
