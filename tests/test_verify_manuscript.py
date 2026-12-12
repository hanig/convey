"""Tests of the narrow delivered-source, text comparison, and inventory checks."""

from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/convey-manuscript/scripts/verify_manuscript.py"
EXAMPLES = ROOT / "examples/manuscript"
TSV = ROOT / "examples/figure/figure1.tsv"


@pytest.fixture(scope="module")
def verifier():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(SCRIPT.parent))
        yield import_module("verify_manuscript")


def cli(*args):
    return subprocess.run([sys.executable, "-I", "-S", str(SCRIPT), *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True, check=False)


def source(tmp_path, text, filename="manuscript.md"):
    path = tmp_path / filename
    path.write_text(text, encoding="utf-8")
    return path


def test_comment_locations_include_multiline_and_unclosed(verifier):
    text = "# Results\n\nText <!-- first\nsecond `line` --> end. <!-- next -->\n\n<!-- unclosed\n"
    hits = verifier.check_hygiene(text, file="paper.md")
    assert [(hit.file, hit.line, hit.rule, hit.snippet) for hit in hits] == [
        ("paper.md", 3, "html_comment", "Text <!-- first"),
        ("paper.md", 4, "html_comment", "second `line` --> end. <!-- next -->"),
        ("paper.md", 6, "html_comment", "<!-- unclosed"),
    ]


def test_code_exempts_comments_but_not_prose_after_it(verifier):
    text = (
        "````md\n<!-- fenced\n```\n<!-- still fenced -->\n`````\n"
        "~~~text\n<!-- tilde fence -->\n~~~\n"
        "`<!-- inline -->` and ``hello ` <!-- nested ticks -->``. <!-- outside -->\n"
        "`Continued inline\n<!-- literal -->`\n"
        "> `Quoted inline\n> <!-- literal -->`\n"
        "> ```\n> <!-- quoted fence -->\n> ```\n"
        "Unmatched ` <!-- outside, not an inline span -->\n"
        "\n`standalone inline`\n"
    )
    assert [hit.line for hit in verifier.check_hygiene(text)] == [9, 17]


def test_escaped_comment_openers_are_literal_but_double_escape_is_not(verifier):
    text = r"\<!-- literal -->" + "\n" + r"\\<!-- delivered -->" + "\n" + r"\\\<!-- literal again -->"
    hits = verifier.check_hygiene(text)
    assert [(hit.line, hit.rule) for hit in hits] == [(2, "html_comment")]
    assert verifier.visible_tokens(r"\<!-- literal -->") == ["<!--", "literal", "-->"]


def test_indented_blocks_exempt_comments_and_paths_until_dedent(verifier):
    text = ("    <!-- indented at start -->\n\n"
            "\t/home/test-user/example\n \t<!-- also in code -->\n"
            "<!-- source comment after dedent -->\n\n"
            "    <!-- another code block -->\n")
    assert [(hit.line, hit.rule) for hit in verifier.check_hygiene(text)] == [(5, "html_comment")]
    assert verifier.visible_tokens("    <!-- literal -->\n") == ["<!--", "literal", "-->"]


@pytest.mark.parametrize("block", [
    "# Results", "  ### Results", "---", "***", "___", "Results\n=======", "Results\n-------",
    "~~~\ncode\n~~~", "```\ncode\n```",
])
def test_indented_code_can_start_immediately_after_nonparagraph_block(verifier, block):
    assert not verifier.check_hygiene(f"{block}\n    <!-- example -->\n")


@pytest.mark.parametrize("text", [
    "# Results\n\n>     <!-- literal example -->\n",
    "> # Quoted heading\n>     <!-- literal example -->\n",
    "> A quoted paragraph.\n>\n>     <!-- literal example -->\n",
    "A paragraph directly before a nested quote.\n> >     <!-- literal example -->\n",
    "> \t<!-- literal example -->\n",
])
def test_blockquote_indented_code_is_exempt(verifier, text):
    assert not verifier.check_hygiene(text)


def test_quote_separator_and_list_indentation_do_not_count_as_code(verifier):
    text = (">    <!-- only three spaces after the separator -->\n\n"
            "> A quoted paragraph\n>     <!-- cannot interrupt prose -->\n\n"
            "> - A quoted list item\n>\n>     <!-- still list prose -->\n\n"
            ">     <!-- real code, starts a new quote -->\n"
            "<!-- no longer in that quote -->\n")
    assert [hit.line for hit in verifier.check_hygiene(text)] == [1, 4, 8, 11]


def test_indentation_does_not_exempt_paragraph_or_list_continuation(verifier):
    text = ("A paragraph\n    <!-- cannot interrupt prose -->\n\n"
            "1. A list item\nwith a lazy continuation\n\n    <!-- belongs to the list prose -->\n\n"
            "       <!-- four extra spaces is genuine code inside the list -->\n\n"
            "<!-- outside the list -->\n\n"
            "A new top-level paragraph\n\n    <!-- separate code block after dedent -->\n")
    assert [hit.line for hit in verifier.check_hygiene(text)] == [2, 7, 11]


def test_literal_setext_marker_does_not_close_a_nonexistent_paragraph(verifier):
    text = "=======\n    <!-- belongs to paragraph -->\n"
    assert [(hit.line, hit.rule) for hit in verifier.check_hygiene(text)] == [(2, "html_comment")]


def test_indented_code_after_standalone_multiline_comment(verifier):
    text = "<!-- whole\nblock -->\n    <!-- literal code example -->\n"
    assert [(hit.line, hit.rule) for hit in verifier.check_hygiene(text)] == [(1, "html_comment")]


def test_comment_can_contain_fence_like_source(verifier):
    text = "<!-- notes:\n```md\n-->\n<!-- second -->\n"
    assert [hit.line for hit in verifier.check_hygiene(text)] == [1, 4]


def test_quoted_unclosed_fence_does_not_hide_unquoted_prose(verifier):
    text = "> ```\n> <!-- code -->\n\n<!-- visible in delivered source -->\n"
    assert [hit.line for hit in verifier.check_hygiene(text)] == [4]


def test_list_code_does_not_hide_prose_after_its_block(verifier):
    text = ("- ```\n  <!-- part of list fence -->\n\n<!-- after list -->\n\n"
            "- `unmatched\n- <!-- different list item -->\n- `text\n")
    assert [hit.line for hit in verifier.check_hygiene(text)] == [4, 7]


def test_local_paths(verifier):
    text = (
        "Input at /Users/test-user/research/data.csv.\n"
        "([file](file:///home/test.user/draft.tex))\n"
        "`/home/test-user/inline`\n~~~\n/Users/test-user/fenced\n~~~\n"
        "Public URL: https://example.org/home/member/docs/.\n"
        "Public path: /web/home/member/docs/.\n"
    )
    assert [(hit.line, hit.rule) for hit in verifier.check_hygiene(text)] == [(1, "local_path"), (2, "local_path")]


def test_quoted_or_escaped_home_path_usernames_can_have_spaces(verifier):
    text = ('Data: "/Users/Mary Jane Watson/private/data.csv"\n'
            "Data: '/home/Élodie van de Meer/private/data.csv'\n"
            r"Escaped: /Users/Jane\ Doe/private/data.csv" "\n"
            r"Escaped: /Users/Mary\ Jane\ Watson/private/data.csv" "\n"
            'A file URI: "file:///Users/Jane Doe/private/data.csv"\n')
    assert [(hit.line, hit.rule) for hit in verifier.check_hygiene(text)] == [
        (line, "local_path") for line in range(1, 6)
    ]


def test_unquoted_home_path_does_not_match_across_english_prose(verifier):
    text = ("The endpoint /Users/Jane is documented in the API and n/a otherwise.\n"
            "The /Users/Jane and/or /Users/John API endpoints are documented.\n"
            'URL: "https://example.org/home/Jane Doe/public/data.csv"\n')
    assert not verifier.check_hygiene(text)


@pytest.mark.parametrize("name", ["José", "Jose\u0301", "山田"])
def test_unicode_usernames_in_local_paths(verifier, name):
    text = (f"Input at /Users/{name}/private/data.csv.\n"
            f"`/home/{name}/example` and https://example.org/home/{name}/public/\n")
    assert [(hit.line, hit.rule) for hit in verifier.check_hygiene(text)] == [(1, "local_path")]


@pytest.mark.parametrize("heading", ["Results", "Methods", "Discussion"])
@pytest.mark.parametrize("phrase", [
    "In this revised version", "in this revision", "As requested by the reviewer",
    "As suggested by the reviewer", "Per the reviewer's request", "Per the reviewer’s request",
    "As requested by **the reviewer**", "As requested by\nthe reviewer",
])
def test_revision_narration_in_manuscript_body(verifier, heading, phrase):
    hits = verifier.check_hygiene(f"## {heading}\n\n{phrase}, we added this control.")
    assert [(hit.line, hit.rule) for hit in hits] == [(3, "revision_narration")]


@pytest.mark.parametrize("heading", [
    "Rebuttal", "Response to Reviewers", "Point-by-point response", "Reviewer 2: Scope", "Change log", "Changelog",
    "Reply to Reviewers", "Replies to Reviewer", "Author Response", "Authors’ Response", "Response Letter",
])
def test_response_section_scope_and_mode_overrides(verifier, heading):
    text = (f"# Paper\n## {heading}\n### Reviewer reply\nAs requested by the reviewer, reply.\n"
            "### Details\nIn this revision, reply again.\n## Discussion\nIn this revised version, results.\n")
    assert [hit.line for hit in verifier.check_hygiene(text)] == [8]
    assert [hit.line for hit in verifier.check_hygiene(text, mode="manuscript")] == [4, 6, 8]
    assert not verifier.check_hygiene(text, mode="rebuttal")


def test_setext_response_and_reviewer_quote_scope(verifier):
    text = (
        "Response to reviewers\n---------------------\nAs requested by the reviewer, reply.\n\n"
        "Results\n-------\n> **Reviewer 1:** In this revision, please show values.\n"
        "> As requested by the reviewer, quoted continuation.\n"
        "In this revised version, lazy blockquote continuation.\n\n"
        "> As suggested by the reviewer, this is an ordinary blockquote.\n"
        "`In this revision` is code.\nIn this `diff` revision is not the phrase.\n"
        "As requested by the reviewer, this is manuscript prose.\n"
    )
    assert [hit.line for hit in verifier.check_hygiene(text)] == [11, 14]


def test_latex_sections_and_verbatim(tmp_path):
    path = source(tmp_path, r"""\section*{Results}
In this revision, details here.
\verb|<!-- literal --> /home/test-user/| is not prose.
\begin{verbatim}
<!-- also literal --> /Users/test-user/file
\end{verbatim}
\section{Response to reviewers}
As suggested by the reviewer, explicit response.
\subsection{Reviewer 1}
In this revised version, explicit response.
\section{Discussion}
<!-- delivered comment -->
""", "paper.tex")
    result = cli(path, "--json")
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert [(hit["line"], hit["rule"]) for hit in report["findings"]] == [
        (2, "revision_narration"), (12, "html_comment"),
    ]


def test_cli_hygiene_and_advisory_only(tmp_path):
    path = source(tmp_path, "# Rebuttal\nAs requested by the reviewer.\n<!-- triage -->\n")
    result = cli("--mode", "rebuttal", path)
    assert result.returncode == 1
    assert f"{path}:3: html_comment: <!-- triage -->" in result.stdout
    result = cli(path, "--advisory-only", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout)["findings"] == [
        {"line": 3, "rule": "html_comment", "snippet": "<!-- triage -->", "file": str(path)},
    ]


def test_cosmetic_normalizes_markup_and_wrapping(tmp_path):
    before = source(tmp_path,
                    "# Results\n\n> The **treated** group showed [a gain](https://example.org/a) of `2.4%`.\n"
                    "\n- Keep α &amp; β.\n\n| Metric | Value |\n|---|---|\n| Rate | 7 |\n"
                    "\n```python\nprint('*literal*')\n```\n", "before.md")
    after = source(tmp_path,
                   "Results\n=======\n\nThe _treated_ group showed\na gain of 2.4%.\n\n* Keep α & β.\n"
                   "\nMetric|Value\n:---:|:---\nRate|7\n\n~~~~\nprint('*literal*')\n~~~~\n", "after.md")
    result = cli("--before", before, "--after", after, "--cosmetic")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "visible text unchanged" in result.stdout


@pytest.mark.parametrize(("original", "edited"), [
    ("increase", "decrease"), ("12%", "13%"), ("−0.42", "0.42"),
    ("punctuation.", "punctuation?"), ("sample_1", "sample_2"), ("2.", "3."),
])
def test_cosmetic_mutations_are_hard_failures(tmp_path, original, edited):
    before = source(tmp_path, f"{original} item.\n", "before.md")
    after = source(tmp_path, f"{edited} item.\n", "after.md")
    result = cli("--json", "--before", before, "--after", after, "--cosmetic", "--advisory-only")
    assert result.returncode == 1
    diff = json.loads(result.stdout)["cosmetic"]["diff"]
    assert any(line.startswith("@@ ") for line in diff)
    assert "-" + original.rstrip(".") in diff or "-" + original in diff
    assert "+" + edited.rstrip(".") in diff or "+" + edited in diff


def test_cosmetic_retains_literal_punctuation_and_code(verifier):
    assert verifier.visible_tokens("\\*hello\\* and `**code**`, with plain pipes | and _A_B.") == [
        "*hello*", "and", "**code**,", "with", "plain", "pipes", "|", "and", "_A_B.",
    ]
    assert verifier.visible_tokens("\n=\n\n-\n") == ["=", "-"]


def test_content_comparison_preserves_raw_unicode_minus_and_inventories(tmp_path):
    before = source(tmp_path, r"""# Results {#section-old}
Rates: −0.42 and -0.5; .75 and 2e−3; 1.1E+4, 30% and 25\%.
\cite[see][p. 8]{old-key,keep-key}, \citep{parent}, \citet{author}.
See [@pandoc-1; -@pandoc-2], [1], [1, 2], and [1-3].
\label{eq:old} \ref{fig:old} \eqref{eq:old} [section](#section-old).
(https://example.com/path_old?a=10).
""", "before.md")
    after = source(tmp_path, r"""# Results {#section-new}
Rates: −0.43 and -0.5; .75 and 2e−3; 1.1E+4, 35% and 25\%.
\cite{new-key,keep-key}, \citep{parent}, \citet{author}.
See [@pandoc-1; -@pandoc-3], [1], [1, 2], and [2-3].
\label{eq:new} \ref{fig:new} \eqref{eq:new} [section](#section-new).
(https://example.com/path_new?a=10).
""", "after.md")
    result = cli("--before", before, "--after", after, "--json")
    assert result.returncode == 0
    report = json.loads(result.stdout)["inventory"]
    assert "Advisory inventory aid" in report["advisory"]
    assert "does not prove semantic or group-assignment preservation" in report["advisory"]
    assert report["changes"] == {
        "numbers": {"removed": {"−0.42": 1, "30%": 1}, "added": {"−0.43": 1, "35%": 1}},
        "citations": {"removed": {"old-key": 1, "pandoc-2": 1, "[1-3]": 1},
                      "added": {"new-key": 1, "pandoc-3": 1, "[2-3]": 1}},
        "labels_refs": {"removed": {"{#section-old}": 1, "(#section-old)": 1, "\\label{eq:old}": 1,
                                     "\\ref{fig:old}": 1, "\\eqref{eq:old}": 1},
                        "added": {"{#section-new}": 1, "(#section-new)": 1, "\\label{eq:new}": 1,
                                  "\\ref{fig:new}": 1, "\\eqref{eq:new}": 1}},
        "urls": {"removed": {"https://example.com/path_old?a=10": 1},
                 "added": {"https://example.com/path_new?a=10": 1}},
    }


def test_inventory_counts_repeated_signed_values_and_citation_forms(verifier):
    counts = verifier.inventory(r"−0.42, -0.42, `−0.42`; +.42, -2E+4, 2e−3, 4.7%, 4.7 \% "
                                r"\citep{alpha,beta}, \citet{alpha}; [1], [1, 2], [1-3]")
    assert counts["numbers"] == {"−0.42": 2, "-0.42": 1, "+.42": 1, "-2E+4": 1, "2e−3": 1,
                                 "4.7%": 1, r"4.7 \%": 1}
    assert counts["citations"] == {"alpha": 2, "beta": 1, "[1]": 1, "[1,2]": 1, "[1-3]": 1}


def test_reassigned_values_explicitly_not_certified(tmp_path):
    before = source(tmp_path, "Fast: 3.7%, Slow: 2.5%.", "before.md")
    after = source(tmp_path, "Fast: 2.5%, Slow: 3.7%.", "after.md")
    result = cli("--before", before, "--after", after)
    assert result.returncode == 0
    assert 'numbers: {"added": {}, "removed": {}}' in result.stdout
    assert "an unchanged numeric multiset does not prove semantic or group-assignment preservation" in result.stdout


def test_comparison_hygiene_checks_after_only(tmp_path):
    before = source(tmp_path, "<!-- removed note -->\n\nResults", "before.md")
    after = source(tmp_path, "Results", "after.md")
    assert cli("--before", before, "--after", after, "--cosmetic").returncode == 0
    assert cli("--before", after, "--after", before, "--cosmetic").returncode == 1


def test_tsv_crosscheck_is_advisory_and_matches_only_panel_and_numeric_membership(tmp_path):
    path = source(tmp_path, "Fig. 1a, Figure 1B, panel C, and Fig. 1(c) report 3.2% and 3.7 %. "
                            "Panel Z reports 888.8%. A citation [999] is not a value.")
    result = cli(path, "--tsv", TSV, "--json")
    assert result.returncode == 0
    check, = json.loads(result.stdout)["tsv"]
    assert check["tsv_panels"] == ["A", "B", "C"]
    assert "3.2" in check["tsv_values"]
    assert check["numbers_present"] == ["3.2%", "3.7 %"]
    assert check["numbers_not_found"] == ["888.8%"]
    assert check["panel_callouts_present"] == ["Fig. 1(c)", "Fig. 1a", "Figure 1B", "panel C"]
    assert check["panel_callouts_not_found"] == ["Panel Z"]
    assert "not a check of panel-to-value assignment" in check["advisory"]


@pytest.mark.parametrize("args", [(), ("--before", "original.md"), ("--cosmetic", "paper.md"),
                                  ("not-there.md",), ("--mode", "unknown", "paper.md")])
def test_cli_usage_or_io_errors_exit_two_and_json(tmp_path, args):
    result = cli("--json", *args)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "error"
    assert not result.stderr


def test_malformed_tsv_or_invalid_utf8_is_io_error(tmp_path):
    paper = source(tmp_path, "Results.")
    tsv = source(tmp_path, "panel\tvalue\nA\t10\n", "figure.tsv")
    assert cli(paper, "--tsv", tsv).returncode == 2
    paper.write_bytes(b"\xff")
    assert cli(paper).returncode == 2


def test_all_public_examples_report_no_findings():
    files = sorted(EXAMPLES.glob("*.md"))
    assert files
    result = cli(*files, "--json")
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert report["files"] == [str(path) for path in files]
    assert report["findings"] == []
