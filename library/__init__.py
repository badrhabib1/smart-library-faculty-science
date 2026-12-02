"""Application factory: builds and configures the Flask app."""
import logging
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from config import Config

from . import db, i18n
from .routes import admin, api, auth, main
from .security import RateLimiter, init_csrf, init_security_headers
from .services.embeddings import get_embedder


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    app.extensions["limiter"] = RateLimiter()

    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.ensure_schema()       # adds any new tables; never touches existing data

    i18n.init_app(app)
    init_csrf(app)
    init_security_headers(app)

    app.register_blueprint(main.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(api.bp)
    _register_error_handlers(app)
    return app


def start_embedding_preload(app):
    """Load the multilingual model in the background so the first search is fast."""
    if app.config["EMBEDDING_PRELOAD"] and app.config["EMBEDDING_BACKEND"] != "hash":
        get_embedder(app.config).start_background_load()


def _register_error_handlers(app):
    def respond(status, title_key, desc_key, api_key):
        if request.path.startswith("/api/"):
            return jsonify({"error": {"message": i18n.translate(api_key)}}), status
        return render_template("error.html", title_key=title_key, desc_key=desc_key, status=status), status

    @app.errorhandler(400)
    def bad_request(e):
        csrf = getattr(e, "description", "") == "csrf"
        return respond(400, "err_400_t", "err_400_d", "err_csrf" if csrf else "err_generic")

    @app.errorhandler(404)
    def not_found(e):
        return respond(404, "err_404_t", "err_404_d", "err_404_d")

    @app.errorhandler(405)
    def not_allowed(e):
        return respond(405, "err_400_t", "err_400_d", "err_generic")

    @app.errorhandler(413)
    def too_large(e):
        if request.path.startswith("/api/"):
            mb = app.config["MAX_UPLOAD_MB"]
            return jsonify({"error": {"message": i18n.translate("pdf_err_size", mb=mb)}}), 413
        return respond(413, "err_413_t", "err_413_d", "err_413_d")

    @app.errorhandler(500)
    def server_error(e):
        return respond(500, "err_500_t", "err_500_d", "err_500_d")
