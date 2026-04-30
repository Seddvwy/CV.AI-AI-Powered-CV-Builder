"""
cv_engine.py — CV data model, LaTeX rendering, and PDF compilation
"""
import json
import os
import subprocess
import tempfile
import shutil
import re
from pathlib import Path
from datetime import datetime

LATEX_TEMPLATES_DIR = Path(__file__).parent / "latex_templates"
COMPILED_DIR = Path(__file__).parent / "compiled_pdfs"
COMPILED_DIR.mkdir(exist_ok=True)


# ── LaTeX escaping ───────────────────────────────────────────────────────────

LATEX_SPECIAL = {
    '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#',
    '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}',
    '^': r'\^{}', '\\': r'\textbackslash{}',
}

def escape_latex(text: str) -> str:
    if not text:
        return ""
    result = ""
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in LATEX_SPECIAL:
            result += LATEX_SPECIAL[ch]
        else:
            result += ch
        i += 1
    return result


def safe(text) -> str:
    """Escape and return string, or empty string if None."""
    return escape_latex(str(text)) if text else ""


def split_bullets(bullets: list, max_chars: int = 200) -> list:
    """Ensure bullets are properly split. If a bullet is very long,
    split it on '. ' into multiple items."""
    result = []
    for b in bullets:
        b = b.strip()
        if not b:
            continue
        if len(b) <= max_chars:
            result.append(b)
        else:
            # Split on sentence boundaries
            parts = [p.strip() for p in b.split('. ') if p.strip()]
            # Re-add period to all but potentially the last
            rejoined = []
            for i, part in enumerate(parts):
                if not part.endswith('.'):
                    part += '.'
                rejoined.append(part)
            result.extend(rejoined)
    return result if result else bullets


# ── CV Data Model ────────────────────────────────────────────────────────────

DEFAULT_CV = {
    "name": "",
    "email": "",
    "phone": "",
    "location": "",
    "linkedin": "",
    "github": "",
    "website": "",
    "summary": "",
    "experience": [],       # [{title, company, location, start, end, bullets:[]}]
    "projects": [],         # [{name, url, tech, bullets:[]}]
    "education": [],        # [{degree, school, location, start, end, gpa, notes}]
    "skills": {},           # {"category": ["skill1", "skill2"]}
    "certifications": [],   # [{name, issuer, date, url}]
    "updated_at": None,
}


def empty_cv() -> dict:
    cv = DEFAULT_CV.copy()
    cv["skills"] = {}
    cv["experience"] = []
    cv["projects"] = []
    cv["education"] = []
    cv["certifications"] = []
    return cv


# ── LaTeX Builder ────────────────────────────────────────────────────────────

def build_experience_item(exp: dict) -> str:
    title = safe(exp.get("title", ""))
    company = safe(exp.get("company", ""))
    location = safe(exp.get("location", ""))
    start = safe(exp.get("start", ""))
    end = safe(exp.get("end", "Present"))
    bullets = split_bullets(exp.get("bullets", []))

    date_range = f"{start} -- {end}" if start else end

    lines = [
        r"\textbf{" + title + r"} \hfill \textit{" + date_range + r"}\\",
        r"\textit{" + company + r"}" + (r" $\cdot$ " + location if location else "") + r"\\[-4pt]",
    ]
    if bullets:
        lines.append(r"\begin{itemize}[leftmargin=*,noitemsep,topsep=2pt]")
        for b in bullets:
            lines.append(r"  \item " + safe(b))
        lines.append(r"\end{itemize}")
    lines.append(r"\vspace{4pt}")
    return "\n".join(lines)


def build_project_item(proj: dict) -> str:
    name = safe(proj.get("name", ""))
    url = proj.get("url", "")
    tech = safe(proj.get("tech", ""))
    bullets = split_bullets(proj.get("bullets", []))

    name_part = (r"\href{" + url + r"}{\textbf{" + name + r"}}") if url else r"\textbf{" + name + r"}"
    tech_part = r" $|$ \textit{" + tech + r"}" if tech else ""

    lines = [name_part + tech_part + r"\\[-4pt]"]
    if bullets:
        lines.append(r"\begin{itemize}[leftmargin=*,noitemsep,topsep=2pt]")
        for b in bullets:
            lines.append(r"  \item " + safe(b))
        lines.append(r"\end{itemize}")
    lines.append(r"\vspace{4pt}")
    return "\n".join(lines)


def build_education_item(edu: dict) -> str:
    degree = safe(edu.get("degree", ""))
    school = safe(edu.get("school", ""))
    location = safe(edu.get("location", ""))
    start = safe(edu.get("start", ""))
    end = safe(edu.get("end", ""))
    gpa = safe(edu.get("gpa", ""))
    notes = safe(edu.get("notes", ""))

    date_range = f"{start} -- {end}" if start else end

    lines = [
        r"\textbf{" + degree + r"} \hfill \textit{" + date_range + r"}\\",
        r"\textit{" + school + r"}" + (r" $\cdot$ " + location if location else ""),
    ]
    extras = []
    if gpa:
        extras.append(f"GPA: {gpa}")
    if notes:
        extras.append(notes)
    if extras:
        lines.append(r"\\ \textcolor{subtle}{" + safe("; ".join(extras)) + r"}")
    lines.append(r"\vspace{4pt}")
    return "\n".join(lines)


def build_skills_content(skills: dict) -> str:
    if not skills:
        return ""
    lines = []
    for category, items in skills.items():
        if items:
            items_str = ", ".join(safe(i) for i in items)
            lines.append(r"\textbf{" + safe(category) + r":} " + items_str + r"\\")
    return "\n".join(lines)


def build_cert_item(cert: dict) -> str:
    name = safe(cert.get("name", ""))
    issuer = safe(cert.get("issuer", ""))
    date = safe(cert.get("date", ""))
    url = cert.get("url", "")

    name_part = (r"\href{" + url + r"}{\textbf{" + name + r"}}") if url else r"\textbf{" + name + r"}"
    right = " -- ".join(filter(None, [issuer, date]))

    return name_part + (r" \hfill \textit{" + safe(right) + r"}" if right else "") + r"\\"


# ── Seddawy Template Builders ────────────────────────────────────────────────
# These mirror the layout of the user's original main.tex (paracol-based)

def build_experience_item_seddawy(exp: dict) -> str:
    title = safe(exp.get("title", ""))
    company = safe(exp.get("company", ""))
    location = safe(exp.get("location", ""))
    start = safe(exp.get("start", ""))
    end = safe(exp.get("end", "Present"))
    url = exp.get("url", "")
    bullets = split_bullets(exp.get("bullets", []))

    date_range = f"{start} -- {end}" if start else end
    loc_part = f", {location}" if location else ""

    # Title line with optional link
    if url:
        title_line = r"\href{" + url + r"}{\textbf{" + title + r"}, " + company + loc_part + r"}"
    else:
        title_line = r"\textbf{" + title + r"}, " + company + loc_part

    lines = [
        r"\begin{twocolentry}{",
        f"    {date_range}",
        r"}",
        f"  {title_line}" + r"\end{twocolentry}",
    ]
    if bullets:
        lines.append(r"")
        lines.append(r"    \vspace{0.10 cm}")
        lines.append(r"    \begin{onecolentry}")
        lines.append(r"        \begin{highlights}")
        for b in bullets:
            lines.append(r"            \item " + safe(b))
        lines.append(r"        \end{highlights}")
        lines.append(r"    \end{onecolentry}")
    lines.append(r"")
    lines.append(r"    \vspace{0.2 cm}")
    return "\n".join(lines)


def build_project_item_seddawy(proj: dict) -> str:
    name = safe(proj.get("name", ""))
    url = proj.get("url", "")
    tech = safe(proj.get("tech", ""))
    bullets = split_bullets(proj.get("bullets", []))

    name_part = (r"\href{" + url + r"}{\textbf{" + name + r"}}") if url else r"\textbf{" + name + r"}"
    tech_part = r" $|$ \textit{" + tech + r"}" if tech else ""

    lines = [
        r"        \begin{onecolentry}",
        f"           {name_part}{tech_part}" + r"\end{onecolentry}",
    ]
    if bullets:
        lines.append(r"")
        lines.append(r"        \vspace{0.10 cm}")
        lines.append(r"        \begin{onecolentry}")
        lines.append(r"            \begin{highlights}")
        for b in bullets:
            lines.append(r"                \item " + safe(b))
        lines.append(r"            \end{highlights}")
        lines.append(r"        \end{onecolentry}")
    lines.append(r"")
    lines.append(r"\vspace{0.2 cm}")
    return "\n".join(lines)


def build_education_item_seddawy(edu: dict) -> str:
    degree = safe(edu.get("degree", ""))
    school = safe(edu.get("school", ""))
    location = safe(edu.get("location", ""))
    start = safe(edu.get("start", ""))
    end = safe(edu.get("end", ""))
    gpa = safe(edu.get("gpa", ""))
    notes = safe(edu.get("notes", ""))
    url = edu.get("url", "")

    date_range = f"{start} -- {end}" if start else end
    loc_part = f" $\\cdot$ {location}" if location else ""

    if url:
        degree_str = r"\href{" + url + r"}{\textbf{" + school + r", " + degree + r"}}" + loc_part
    else:
        degree_str = r"\textbf{" + school + r", " + degree + r"}" + loc_part

    lines = [
        r"\begin{twocolentry}{",
        f"    {date_range}",
        r"}",
        f"   {degree_str}" + r"\end{twocolentry}",
        r"",
    ]
    if gpa or notes:
        extras = []
        if gpa:
            extras.append(f"GPA: {gpa}")
        if notes:
            extras.append(notes)
        lines.append(r"    \vspace{0.10 cm}")
        lines.append(r"    \begin{onecolentry}")
        lines.append(r"        \begin{highlights}")
        for e in extras:
            lines.append(r"            \item " + safe(e))
        lines.append(r"        \end{highlights}")
        lines.append(r"    \end{onecolentry}")
        lines.append(r"")
    return "\n".join(lines)


def build_skills_content_seddawy(skills: dict) -> str:
    if not skills:
        return ""
    lines = []
    for category, items in skills.items():
        if items:
            items_str = ", ".join(safe(i) for i in items)
            lines.append(r"            \item \textbf{" + safe(category) + r":} " + items_str)
    if not lines:
        return ""
    return (
        r"        \begin{onecolentry}" + "\n" +
        "\n".join(lines) + "\n" +
        r"        \end{onecolentry}"
    )


def build_cert_item_seddawy(cert: dict) -> str:
    name = safe(cert.get("name", ""))
    issuer = safe(cert.get("issuer", ""))
    date = safe(cert.get("date", ""))
    url = cert.get("url", "")

    name_part = (r"\href{" + url + r"}{\textbf{" + name + r"}}") if url else r"\textbf{" + name + r"}"
    right_parts = [p for p in [issuer, date] if p]
    right = " -- ".join(right_parts)
    right_str = r" \hfill \textit{" + safe(right) + r"}" if right else ""

    return (
        r"        \begin{onecolentry}" + "\n" +
        f"            {name_part}{right_str}" + r"\\" + "\n" +
        r"        \end{onecolentry}"
    )


def render_latex(cv: dict, template: str = "modern") -> str:
    template_path = LATEX_TEMPLATES_DIR / f"{template}.tex"
    with open(template_path) as f:
        tpl = f.read()

    # ── Simple optional blocks (show/hide based on value presence) ───────────
    # Must run BEFORE replace() so we know whether each field has a value
    def simple_block(key, has_value):
        """Strip {{#KEY}}...{{/KEY}} markers but keep content if has_value,
        or remove the entire block if empty."""
        nonlocal tpl
        pattern = r'\{\{#' + key + r'\}\}(.*?)\{\{/' + key + r'\}\}'
        if has_value:
            tpl = re.sub(pattern, r'\1', tpl, flags=re.DOTALL)
        else:
            tpl = re.sub(pattern, '', tpl, flags=re.DOTALL)

    phone_val    = cv.get("phone", "")
    linkedin_val = cv.get("linkedin", "")
    github_val   = cv.get("github", "")
    website_val  = cv.get("website", "")
    location_val = cv.get("location", "")

    simple_block("PHONE",    bool(phone_val))
    simple_block("LINKEDIN", bool(linkedin_val))
    simple_block("GITHUB",   bool(github_val))
    simple_block("WEBSITE",  bool(website_val))
    simple_block("LOCATION", bool(location_val))

    # ── Simple value substitution ─────────────────────────────────────────────
    def replace(key, value):
        nonlocal tpl
        tpl = tpl.replace("{{" + key + "}}", value)

    replace("NAME",     safe(cv.get("name", "Your Name")))
    replace("EMAIL",    safe(cv.get("email", "")))
    replace("PHONE",    safe(phone_val))
    replace("LOCATION", safe(location_val))
    replace("LINKEDIN", linkedin_val)
    replace("GITHUB",   github_val)
    replace("WEBSITE",  website_val)

    # ── Section optional blocks: {{#KEY}}...content_key...{{/KEY}} ───────────
    def optional_block(key, content_key, content_value):
        nonlocal tpl
        pattern = r'\{\{#' + key + r'\}\}(.*?)\{\{/' + key + r'\}\}'
        if content_value.strip():
            inner = re.sub(pattern, r'\1', tpl, flags=re.DOTALL)
            inner = inner.replace("{{" + content_key + "}}", content_value)
            tpl = inner
        else:
            tpl = re.sub(pattern, '', tpl, flags=re.DOTALL)

    # Choose builder set based on template
    if template == "seddawy":
        exp_builder = build_experience_item_seddawy
        proj_builder = build_project_item_seddawy
        edu_builder = build_education_item_seddawy
        skills_builder = build_skills_content_seddawy
        cert_builder = build_cert_item_seddawy
    else:
        exp_builder = build_experience_item
        proj_builder = build_project_item
        edu_builder = build_education_item
        skills_builder = build_skills_content
        cert_builder = build_cert_item

    optional_block("SUMMARY", "SUMMARY", safe(cv.get("summary", "")))

    exp_items = "\n\n".join(exp_builder(e) for e in cv.get("experience", []))
    optional_block("EXPERIENCE", "EXPERIENCE_ITEMS", exp_items)

    proj_items = "\n\n".join(proj_builder(p) for p in cv.get("projects", []))
    optional_block("PROJECTS", "PROJECT_ITEMS", proj_items)

    edu_items = "\n\n".join(edu_builder(e) for e in cv.get("education", []))
    optional_block("EDUCATION", "EDUCATION_ITEMS", edu_items)

    skills_content = skills_builder(cv.get("skills", {}))
    optional_block("SKILLS", "SKILLS_CONTENT", skills_content)

    cert_items = "\n".join(cert_builder(c) for c in cv.get("certifications", []))
    optional_block("CERTIFICATIONS", "CERT_ITEMS", cert_items)

    # Clean up any remaining template markers
    tpl = re.sub(r'\{\{[^}]+\}\}', '', tpl)

    return tpl


# ── PDF Compilation ──────────────────────────────────────────────────────────

def compile_pdf(cv: dict, template: str = "modern") -> tuple[bool, str, str]:
    """
    Returns (success, pdf_path_or_empty, error_message)
    """
    latex_source = render_latex(cv, template)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tex_file = os.path.join(tmpdir, "cv.tex")
        with open(tex_file, "w") as f:
            f.write(latex_source)

        try:
            result = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-output-directory", tmpdir, tex_file],
                capture_output=True, text=True, timeout=30
            )
            # Run twice for cross-references
            subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-output-directory", tmpdir, tex_file],
                capture_output=True, text=True, timeout=30
            )

            pdf_tmp = os.path.join(tmpdir, "cv.pdf")
            if os.path.exists(pdf_tmp):
                name_slug = re.sub(r'[^a-zA-Z0-9]', '_', cv.get("name", "cv"))
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                out_name = f"{name_slug}_{ts}.pdf"
                out_path = str(COMPILED_DIR / out_name)
                shutil.copy(pdf_tmp, out_path)
                return True, out_path, ""
            else:
                return False, "", result.stdout[-2000:] + result.stderr[-1000:]
        except subprocess.TimeoutExpired:
            return False, "", "LaTeX compilation timed out."
        except Exception as e:
            return False, "", str(e)


# ── Storage ──────────────────────────────────────────────────────────────────

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)


def save_cv(session_id: str, cv: dict):
    cv["updated_at"] = datetime.now().isoformat()
    path = DATA_DIR / f"{session_id}.json"
    with open(path, "w") as f:
        json.dump(cv, f, indent=2)


def load_cv(session_id: str) -> dict | None:
    path = DATA_DIR / f"{session_id}.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


def list_sessions() -> list[dict]:
    sessions = []
    for p in DATA_DIR.glob("*.json"):
        try:
            with open(p) as f:
                cv = json.load(f)
            sessions.append({
                "id": p.stem,
                "name": cv.get("name", "Unnamed"),
                "updated_at": cv.get("updated_at", ""),
            })
        except Exception:
            pass
    return sorted(sessions, key=lambda x: x["updated_at"], reverse=True)
