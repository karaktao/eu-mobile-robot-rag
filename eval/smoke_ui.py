"""Check the real local UI path with Python networking limited to loopback."""
import ipaddress
import socket
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from rag_app.config import ROOT

HOSTS = {"localhost", "127.0.0.1", "::1"}


def main():
    resolve = socket.getaddrinfo
    connect = socket.socket.connect

    def resolve_local(host, *args, **kwargs):
        if host is not None and host not in HOSTS:
            raise AssertionError(f"Unexpected DNS or network access: {host}")
        return resolve(host, *args, **kwargs)

    def connect_local(sock, target):
        if not ipaddress.ip_address(target[0]).is_loopback:
            raise AssertionError(f"Unexpected outbound connection: {target}")
        return connect(sock, target)

    with (
        patch.dict("os.environ", {"LLM_BACKEND": "ollama", "LLM_MODEL": "qwen3:4b", "CORPUS_PROFILE": "extended"}),
        patch.object(socket, "getaddrinfo", resolve_local),
        patch.object(socket.socket, "connect", connect_local),
    ):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=240).run()
        app.text_input[0].set_value(
            "Under Directive 2006/42/EC Annex I General Principles, how does the risk assessment address intended use and foreseeable misuse?"
        )
        next(item for item in app.button if item.label == "Search").click().run()
        assert not app.exception and not app.error, (app.exception, app.error)
        assert app.subheader[0].value == "Search results"
        _, response = app.session_state["response"]
        assert any("reasonably foreseeable misuse" in claim.text for claim in response.draft.claims)
        citation = next(item for item in app.button if item.key and item.key.startswith("cite_"))
        citation.click().run()
        assert not app.exception
        assert app.session_state["source_choice"] in response.draft.claims[0].evidence_ids

        app.text_input[0].set_value("What does Regulation (EU) 2023/1230 say?")
        next(item for item in app.button if item.label == "Search").click().run()
        assert not app.exception and not app.error, (app.exception, app.error)
        assert app.subheader[0].value == "Insufficient evidence in the selected corpus"
        assert "2023/1230" in app.info[0].value
        assert not any(item.key and item.key.startswith("cite_") for item in app.button)
    print("Local UI answers, source excerpt, and missing-legislation state passed with loopback-only networking.")


if __name__ == "__main__":
    main()
