from pathlib import Path
import os
from threading import Lock
from time import monotonic

from flask import Flask, jsonify, render_template, request
from review import Busy, compare
from transfer import publish, summary

PATTERNS = Path(__file__).parent / "patterns"


def create_app(box, online=False):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=600000, MAX_FORM_PARTS=16)
    next_slot = 0
    lock = Lock()

    @app.after_request
    def policy(res):
        res.headers.update({
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            "X-Content-Type-Options": "nosniff", "Cache-Control":"no-store",
            "Referrer-Policy":"no-referrer"})
        return res

    @app.errorhandler(ValueError)
    def invalid(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(Busy)
    def in_use(exc):
        return jsonify(error=str(exc)), 409

    @app.errorhandler(413)
    def oversize(exc):
        return jsonify(error="Upload up to eight text files, each at most 64 KiB."), 413

    @app.get("/")
    def home():
        return render_template("desk.html")

    @app.get("/samples")
    def samples():
        return jsonify({f.name:f.read_text("utf-8") for f in sorted(PATTERNS.glob("*.txt"))})

    @app.get("/health")
    def health():
        return jsonify(platform="Azure" if online else "local",
                       revision=os.getenv("PURL_VERSION","dev"),
                       timer=os.getenv("PURL_CLOCK","preview"))

    @app.post("/check")
    def check():
        files = [(f.filename, f.read()) for f in request.files.getlist("pattern")]
        return jsonify(compare(files,request.form.getlist("reading"),box,
                               request.form.get("mode","concurrent")))

    @app.post("/rollup")
    def rollup():
        nonlocal next_slot
        if request.headers.get("X-Purl") != "transfer":
            raise ValueError("Use the transfer button on the library page.")
        with lock:
            if monotonic() < next_slot:
                return jsonify(error="Wait 30 seconds between transfers."), 429
            next_slot = monotonic() + 30
        return jsonify(publish(box,"manual"))

    @app.get("/library")
    def library():
        return render_template("library.html", report=summary(box), online=online)

    @app.get("/statistics")
    def statistics():
        return jsonify(summary(box))

    return app
