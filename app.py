"""Start the website:  python app.py   then open http://127.0.0.1:5000"""
import os

from library import create_app, start_embedding_preload

app = create_app()

if __name__ == "__main__":
    # Debug mode is OFF by default (it exposes an interactive debugger). Enable only for development:
    #   set FLASK_DEBUG=1
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    # With the debug reloader the app starts twice; preload the AI model only in the real process.
    if not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_embedding_preload(app)
    app.run(host="127.0.0.1", port=5000, debug=debug)
