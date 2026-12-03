"""`dagag web serve`: waitress med 2 trådar (CONTRACT.md 18). Värd och port kommer från miljön
(DAGAG_BIND_HOST, DAGAG_BIND_PORT), inte från flaggor.

Flask och waitress importeras här högst upp så att `dagag web serve` kan ge ett tydligt fel om de saknas."""

from __future__ import annotations

import waitress

from dagag.web.app import create_app

THREADS = 2


def serve(host: str, port: int, threads: int = THREADS) -> None:
    app = create_app(port=port)
    waitress.serve(app, host=host, port=port, threads=threads, ident="dagag")
