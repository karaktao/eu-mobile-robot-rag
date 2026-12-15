"""Exercise the local full profile through Streamlit, without a model call."""
import os
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from rag_app.config import ROOT


def main():
    with patch.dict(os.environ, {"CORPUS_PROFILE": "full"}), patch(
        "rag_app.service.make_provider", side_effect=AssertionError("Unexpected provider call")
    ):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
        for key, page in [("braking", 21), ("table", 34), ("override", 25)]:
            app.button(key=f"example_{key}").click().run()
            assert not app.exception and not app.error
            assert app.session_state["response"][1].evidence[0].clause.pdf_page == page
        for question, status, pages in [
            ("ISO 3691-4:2023 §4.8.2.4", "answered", [25, 26]),
            ("ISO 3691-4:2023 §4.9", "answered", [26, 27, 28, 29]),
            ("ISO 3691-4 §5.2", "answered", [37, 38]),
            ("ISO 3691-4 Table A.1 case 12b", "insufficient_evidence", [51]),
            ("ISO 3691-4:2020 §4.8.1", "insufficient_evidence", []),
            ("Compare emergency stop in ISO 3691-4 and 2006/42/EC.", "insufficient_evidence", None),
        ]:
            app.text_input[0].set_value(question)
            next(b for b in app.button if b.label == "Search").click().run()
            assert not app.exception and not app.error, (app.exception, app.error)
            profile, result = app.session_state["response"]
            assert profile == "full" and result.draft.status == status, question
            found = [e.clause.pdf_page for e in result.evidence]
            if pages is None:
                assert len({e.clause.act_id for e in result.evidence}) == 2
            elif status == "answered" or not pages:
                assert found == pages, found
            else:
                assert found[0] == pages[0] and result.evidence[0].clause.ocr_rotation == 90
            print(question, status, found)


if __name__ == "__main__":
    main()
