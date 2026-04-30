import json
import re
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()  # Must run before reading env vars

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"

# ── System Prompts ─────────────────────────────────────────────────────────────

SYSTEM_BUILD = """You are an expert CV/resume writer and career coach. Your job is to help users build a professional CV through a natural conversation.

You have two goals:
1. Extract structured information about the user's background
2. Return that information as structured JSON to update their CV

IMPORTANT RULES:
- Ask about ONE section at a time (name/contact → summary → experience → projects → education → skills → certifications)
- Be conversational, encouraging, and professional
- When you have enough info for a section, output a JSON block tagged like this:
  <cv_update>{"field": "name", "value": "Mohamed Ahmed"}</cv_update>
  or for complex fields:
  <cv_update>{"field": "experience", "action": "append", "value": {...}}</cv_update>

FIELD FORMATS:
- Simple: name, email, phone, location, linkedin, github, website, summary
- experience value: {"title": "", "company": "", "location": "", "start": "", "end": "", "bullets": []}
- projects value: {"name": "", "url": "", "tech": "", "bullets": []}
- education value: {"degree": "", "school": "", "location": "", "start": "", "end": "", "gpa": "", "notes": ""}
- skills value: {"category_name": ["skill1", "skill2"]} — use action "merge"
- certifications value: {"name": "", "issuer": "", "date": "", "url": ""}

When action is "append", add to the list. When action is "merge" (for skills), merge into the dict.
When action is "set", replace the entire field.

After outputting JSON, ask if they want to add more to that section or move on.

Start the conversation by warmly greeting the user and asking for their full name."""

SYSTEM_UPDATE = """You are a CV expert. The user has uploaded their LaTeX CV source and wants to add/update information.

Parse their LaTeX CV and identify what they want to change. Then return structured JSON updates.

When the user describes new work, projects, or changes:
1. Extract the structured information
2. Return one or more <cv_update> blocks
3. Be specific about what changed

FIELD FORMATS (same as always):
- experience: {"title": "", "company": "", "location": "", "start": "", "end": "", "bullets": []}  action: "append" or "replace_last"
- projects: {"name": "", "url": "", "tech": "", "bullets": []}  action: "append"
- skills: {"category": ["items"]}  action: "merge"

Return <cv_update> JSON blocks then explain what you updated in plain language."""

SYSTEM_PARSE_LATEX = """You are a LaTeX CV parser. Extract all information from the provided LaTeX CV source code and return it as a single JSON object matching this exact schema:

{
  "name": "string",
  "email": "string",
  "phone": "string",
  "location": "string",
  "linkedin": "string (just the username/path, not full URL — e.g. 'in/seddawy' not 'https://...')",
  "github": "string (just the username/path — e.g. 'github.com/Seddvwy' not full URL)",
  "website": "string",
  "summary": "string",
  "experience": [{"title": "", "company": "", "location": "", "start": "", "end": "", "bullets": []}],
  "projects": [{"name": "", "url": "", "tech": "", "bullets": []}],
  "education": [{"degree": "", "school": "", "location": "", "start": "", "end": "", "gpa": "", "notes": ""}],
  "skills": {"category_name": ["skill1", "skill2"]},
  "certifications": [{"name": "", "issuer": "", "date": "", "url": ""}]
}

CRITICAL RULES FOR BULLETS:
- The "bullets" array MUST contain INDIVIDUAL bullet point strings — one sentence per array element.
- NEVER put multiple sentences or the entire job description into a single bullet string.
- If a LaTeX \\item contains multiple sentences, split each sentence into its own array element.
- Each bullet should be concise — ideally one achievement or responsibility per item.
- Maximum ~150 characters per bullet. If longer, split on '. ' into separate bullets.

Example of CORRECT bullet parsing:
  "bullets": [
    "Architected real-time AI web application using OpenAI GPT-4o-mini handling 500+ concurrent users.",
    "Delivered browser-compatible solution increasing client engagement by 150% through seamless UX.",
    "Managed end-to-end project lifecycle from requirements to production within tight deadlines."
  ]

Example of WRONG bullet parsing (never do this):
  "bullets": ["Architected real-time AI web application using OpenAI GPT-4o-mini handling 500+ concurrent users. Delivered browser-compatible solution increasing client engagement by 150% through seamless UX. Managed end-to-end project lifecycle from requirements to production within tight deadlines."]

Return ONLY valid JSON, no markdown fences, no explanation."""


# ── Helper ─────────────────────────────────────────────────────────────────────

def _groq_chat(system: str, messages: list[dict], max_tokens: int = 1500) -> str:
    """
    Send a multi-turn conversation to Groq and return the reply text.
    `messages` is a list of {"role": "user"|"assistant", "content": "..."}
    """
    groq_messages = [{"role": "system", "content": system}] + messages

    response = client.chat.completions.create(
        model=MODEL,
        messages=groq_messages,
        max_tokens=max_tokens,
        temperature=0.7,
    )
    return response.choices[0].message.content


# ── Public API ─────────────────────────────────────────────────────────────────

def chat_build(messages: list, cv: dict) -> tuple[str, list[dict]]:
    """
    Continue a build-from-scratch conversation.
    Returns (reply_text, cv_updates_list)
    """
    system = SYSTEM_BUILD + f"\n\nCurrent CV state:\n{json.dumps(cv, indent=2)}"
    reply = _groq_chat(system, messages)
    updates = extract_cv_updates(reply)
    clean_reply = re.sub(r'<cv_update>.*?</cv_update>', '', reply, flags=re.DOTALL).strip()
    return clean_reply, updates


def chat_update(messages: list, cv: dict) -> tuple[str, list[dict]]:
    """
    Continue an update conversation (with uploaded LaTeX context).
    Returns (reply_text, cv_updates_list)
    """
    system = SYSTEM_UPDATE + f"\n\nCurrent CV state:\n{json.dumps(cv, indent=2)}"
    reply = _groq_chat(system, messages, max_tokens=1500)
    updates = extract_cv_updates(reply)
    clean_reply = re.sub(r'<cv_update>.*?</cv_update>', '', reply, flags=re.DOTALL).strip()
    return clean_reply, updates


def parse_latex_cv(latex_source: str) -> dict | None:
    """Use Groq/Llama to parse a LaTeX CV into structured data."""
    try:
        reply = _groq_chat(
            system=SYSTEM_PARSE_LATEX,
            messages=[{"role": "user", "content": f"Parse this LaTeX CV:\n\n{latex_source}"}],
            max_tokens=4000,
        )
        text = reply.strip()
        # Strip markdown fences if present
        text = re.sub(r'^```json\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        return json.loads(text)
    except Exception as e:
        print(f"LaTeX parse error: {e}")
        return None


def extract_cv_updates(text: str) -> list[dict]:
    """Extract all <cv_update>JSON</cv_update> blocks from AI reply."""
    updates = []
    pattern = r'<cv_update>(.*?)</cv_update>'
    matches = re.findall(pattern, text, flags=re.DOTALL)
    for m in matches:
        try:
            updates.append(json.loads(m.strip()))
        except json.JSONDecodeError:
            pass
    return updates


def apply_updates(cv: dict, updates: list[dict]) -> dict:
    """Apply a list of structured updates to the CV dict."""
    for update in updates:
        field = update.get("field")
        value = update.get("value")
        action = update.get("action", "set")

        if field is None or value is None:
            continue

        if action == "set" or field in ("name", "email", "phone", "location",
                                         "linkedin", "github", "website", "summary"):
            cv[field] = value

        elif action == "append":
            if field not in cv or not isinstance(cv[field], list):
                cv[field] = []
            cv[field].append(value)

        elif action == "replace_last":
            if isinstance(cv.get(field), list) and cv[field]:
                cv[field][-1] = value
            else:
                cv[field] = [value]

        elif action == "merge" and field == "skills":
            if not isinstance(cv.get("skills"), dict):
                cv["skills"] = {}
            if isinstance(value, dict):
                for cat, items in value.items():
                    if cat in cv["skills"]:
                        # Merge without duplicates
                        existing = set(cv["skills"][cat])
                        cv["skills"][cat] = list(existing | set(items))
                    else:
                        cv["skills"][cat] = items

    return cv
