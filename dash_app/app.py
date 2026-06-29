"""European Inflation Explorer — Dash front-end.

Same ``inflation`` core and same shared ``charts`` as the Streamlit app; only
the presentation layer differs. Run with:

    python dash_app/app.py

then open http://127.0.0.1:8050
"""

from __future__ import annotations

import _bootstrap  # noqa: F401  (project root on sys.path)
import dash_bootstrap_components as dbc
from dash import Dash

import callbacks  # noqa: F401  (registers @callback handlers)
from inflation import service as svc
from layout import serve_layout

svc.ensure_storage()

app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    title="European Inflation Explorer",
    suppress_callback_exceptions=True,
)
server = app.server  # for gunicorn / WSGI deployment

app.layout = serve_layout


if __name__ == "__main__":
    # threaded=True keeps the dev server responsive while a longer callback
    # (e.g. SARIMA order search) runs, so the browser's other requests don't
    # fail with "the server did not respond".
    #
    # use_reloader=False is essential here: callbacks write downloaded CSVs into
    # the project's data/ folder, and Werkzeug's auto-reloader (enabled by
    # debug=True) watches that tree. Without this flag, every download restarts
    # the server mid-request and drops all in-flight/queued callbacks, producing
    # bursts of "Callback failed: the server did not respond".
    app.run(debug=True, port=8050, threaded=True, use_reloader=False)
