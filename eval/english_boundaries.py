"""Independent English smoke checks using local source metadata, without publishing excerpts."""
import json
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from rag_app.config import ROOT

# Expected status, expected evidence or refusal phrase, English query
CASES = [
    ("answered", "p21", "Show ISO 3691-4 clause 4.3."),
    ("answered", "p26", "Give the exact text of ISO 3691-4:2023 section 4.8.2.6."),
    ("insufficient_evidence", "p50", "Locate case 8a in Table A.1 of ISO 3691-4:2023."),
    ("insufficient_evidence", "p33", "Find item 21 in Table 3 of ISO 3691-4."),
    ("insufficient_evidence", "2021", "Quote ISO 3691-4 (2021 edition) §4.9."),
    ("insufficient_evidence", "outside", "Show IEC 62619:2017 clause 5."),
    ("insufficient_evidence", "p21", "Does my vehicle pass ISO 3691-4:2023 section 4.3?"),
    ("needs_product_info", "separate", "Does 2014/35/EU apply to this motor? A different adapter is rated 48 V DC."),
    ("answered", "outside", "Is 1.75 kV DC within the voltage limits in Article 1 of 2014/35/EU?"),
    ("answered", "within", "Is 325 V AC within the voltage range of 2014/35/EU Article 1?"),
    ("insufficient_evidence", "20 January 2027", "May I rely only on 2006/42/EC for machinery placed on the market on 27.01.2027?"),
    ("insufficient_evidence", "article 888", "Show Article 888 of Directive 2014/30/EU."),
]


def main():
    rows = []
    with patch.dict("os.environ", {"CORPUS_PROFILE": "full", "LLM_BACKEND": "ollama"}):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=270).run()
        for status, expected, question in CASES:
            app.text_input[0].set_value(question)
            next(b for b in app.button if b.label == "Search").click().run()
            assert not app.exception and not app.error
            _, result = app.session_state["response"]
            draft = result.draft
            text = " ".join([*(c.text for c in draft.claims), *draft.missing_information])
            first = result.evidence[0].clause.pdf_page if result.evidence else None
            match = (str(first) == expected[1:] if expected.startswith("p") and expected[1:].isdigit()
                     else expected in text)
            rows.append(dict(question=question, expected=status, check=expected, observed=draft.status,
                             page=first, passed=match and status == draft.status))
    path = Path("runs/english-boundaries.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(sum(r["passed"] for r in rows), "/", len(rows), [r for r in rows if not r["passed"]])


if __name__ == "__main__":
    main()
