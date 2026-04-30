"""
app.py — Flask CV Builder application
"""
import os
import uuid
import json
from pathlib import Path
from flask import (Flask, render_template, request, jsonify,
                   send_file, session, redirect, url_for)
from werkzeug.utils import secure_filename

from cv_engine import (empty_cv, save_cv, load_cv, list_sessions,
                        compile_pdf, render_latex)
from ai_engine import (chat_build, chat_update, parse_latex_cv, apply_updates)

# ── App setup ─────────────────────────────────────────────────────────────────
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cv-builder-secret-2024")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


def get_session_id() -> str:
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())[:8]
    return session["session_id"]


def get_cv() -> dict:
    sid = get_session_id()
    cv = load_cv(sid)
    if cv is None:
        cv = empty_cv()
        save_cv(sid, cv)
    return cv


def get_history() -> list:
    if "history" not in session:
        session["history"] = []
    return session["history"]


def set_history(history: list):
    session["history"] = history
    session.modified = True


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    sessions = list_sessions()
    return render_template("index.html", sessions=sessions)


@app.route("/builder")
def builder():
    """Main CV builder page."""
    cv = get_cv()
    sid = get_session_id()
    mode = request.args.get("mode", "build")
    if "history" not in session:
        session["history"] = []
        session["mode"] = mode
    return render_template("builder.html", cv=cv, session_id=sid, mode=session.get("mode", "build"))


@app.route("/new", methods=["POST"])
def new_session():
    """Start a new CV session."""
    session.clear()
    sid = get_session_id()
    cv = empty_cv()
    save_cv(sid, cv)
    mode = request.form.get("mode", "build")
    session["mode"] = mode
    session["history"] = []
    return redirect(url_for("builder", mode=mode))


@app.route("/load/<session_id>")
def load_session(session_id):
    """Load an existing session."""
    cv = load_cv(session_id)
    if cv is None:
        return redirect(url_for("index"))
    session["session_id"] = session_id
    session["history"] = []
    session["mode"] = "build"
    return redirect(url_for("builder"))


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Handle chat messages."""
    data = request.json
    user_message = data.get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    cv = get_cv()
    history = get_history()
    mode = session.get("mode", "build")

    history.append({"role": "user", "content": user_message})

    try:
        if mode == "update":
            reply, updates = chat_update(history, cv)
        else:
            reply, updates = chat_build(history, cv)

        history.append({"role": "assistant", "content": reply})
        set_history(history)

        if updates:
            cv = apply_updates(cv, updates)
            save_cv(get_session_id(), cv)

        return jsonify({
            "reply": reply,
            "cv": cv,
            "updates_applied": len(updates),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cv", methods=["GET"])
def api_get_cv():
    return jsonify(get_cv())


@app.route("/api/cv", methods=["PUT"])
def api_update_cv():
    """Direct CV update (from the live editor)."""
    data = request.json
    cv = get_cv()
    
    # Update allowed top-level fields
    for field in ["name", "email", "phone", "location", "linkedin",
                  "github", "website", "summary", "experience",
                  "projects", "education", "skills", "certifications"]:
        if field in data:
            cv[field] = data[field]
    
    save_cv(get_session_id(), cv)
    return jsonify({"ok": True, "cv": cv})


@app.route("/api/upload-latex", methods=["POST"])
def api_upload_latex():
    """Upload a LaTeX CV file and parse it."""
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    f = request.files["file"]
    if not f.filename.endswith(".tex"):
        return jsonify({"error": "Please upload a .tex file"}), 400

    latex_source = f.read().decode("utf-8", errors="ignore")
    
    parsed = parse_latex_cv(latex_source)
    if parsed is None:
        return jsonify({"error": "Could not parse LaTeX file"}), 500

    # Merge parsed data into current CV
    cv = get_cv()
    for key, val in parsed.items():
        if val:  # Only overwrite non-empty values
            cv[key] = val

    save_cv(get_session_id(), cv)
    session["mode"] = "update"
    session["history"] = []
    session.modified = True

    return jsonify({"ok": True, "cv": cv, "message": "CV parsed successfully! Now describe what you'd like to update."})


@app.route("/api/compile", methods=["POST"])
def api_compile():
    """Compile CV to PDF."""
    cv = get_cv()
    if not cv.get("name"):
        return jsonify({"error": "CV has no name — add some content first"}), 400

    template = request.json.get("template", "modern") if request.json else "modern"
    success, pdf_path, error = compile_pdf(cv, template)

    if success:
        filename = Path(pdf_path).name
        return jsonify({"ok": True, "filename": filename, "download_url": f"/download/{filename}"})
    else:
        return jsonify({"error": f"Compilation failed: {error[:500]}"}), 500


@app.route("/api/latex-preview", methods=["GET"])
def api_latex_preview():
    """Return raw LaTeX source for preview."""
    cv = get_cv()
    template = request.args.get("template", "modern")
    latex = render_latex(cv, template)
    return jsonify({"latex": latex})


@app.route("/download/<filename>")
def download(filename):
    """Download a compiled PDF."""
    pdf_dir = Path(__file__).parent / "compiled_pdfs"
    safe_name = secure_filename(filename)
    path = pdf_dir / safe_name
    if not path.exists():
        return "File not found", 404
    return send_file(path, as_attachment=True, download_name=safe_name)


@app.route("/api/reset-chat", methods=["POST"])
def reset_chat():
    session["history"] = []
    session.modified = True
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
