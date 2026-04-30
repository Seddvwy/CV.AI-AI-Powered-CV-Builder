# CV.AI — AI-Powered CV Builder

A full-stack Flask application for building and maintaining professional LaTeX CVs through conversation, with direct PDF compilation. No Overleaf needed.

## Features

- **Build from scratch** — Conversational AI walks you through every CV section
- **Update existing CV** — Upload your `.tex` file, describe changes, AI updates it
- **Live preview** — Rendered HTML view, LaTeX source view, and JSON data view
- **PDF compilation** — Direct `pdflatex` compilation, download instantly
- **Persistent storage** — Sessions saved as JSON, reload anytime
- **Quick edit panel** — Edit contact/summary directly without chat

## Project Structure

```
cv_builder/
├── app.py              # Flask routes and API
├── cv_engine.py        # Data model, LaTeX renderer, PDF compiler, storage
├── ai_engine.py        # Claude API integration for chat and parsing
├── seed_test.py        # Test script (runs your CV through the system)
│
├── latex_templates/
│   └── modern.tex      # LaTeX CV template
│
├── templates/
│   ├── base.html       # Nav and shared layout
│   ├── index.html      # Landing/session picker
│   ├── builder.html    # Main 3-panel builder UI
│   └── cv_render.html  # HTML CV preview partial
│
├── static/
│   ├── css/style.css   # Dark editorial design system
│   └── js/builder.js   # Chat, upload, compilation, live preview
│
├── data/               # Persistent CV sessions (JSON)
├── compiled_pdfs/      # Generated PDFs
└── uploads/            # Temporary LaTeX upload storage
```

## Setup

```bash
# Install dependencies
pip install flask anthropic

# Ensure pdflatex is installed
sudo apt install texlive-latex-recommended texlive-fonts-recommended  # Ubuntu/Debian
brew install --cask basictex  # macOS

# Set your Anthropic API key
export ANTHROPIC_API_KEY=sk-ant-...

# Run
cd cv_builder
python app.py
```

Then open http://localhost:5000

## Usage

### Build from scratch
1. Click "Build from scratch" on the landing page
2. Chat with the AI — it asks for each section in order
3. Watch the live preview update in real time
4. Click "Compile & Download PDF" when ready

### Update existing CV
1. Click "Update existing CV"  
2. Drag and drop your `.tex` file into the upload zone
3. AI parses it and populates all fields
4. Describe what changed: "I started a new role as Senior ML Engineer at Acme Corp..."
5. AI extracts the structured update and applies it
6. Compile new PDF

### Reload a previous session
Sessions are saved automatically. The landing page lists all saved sessions — click to reload.

## Architecture Notes

- **cv_engine.py** is completely independent of Flask — pure data transformation
- All AI calls use Claude Sonnet via the Anthropic SDK
- LaTeX escaping handles special chars (&, %, $, etc.) safely
- PDF compilation runs in a temp directory; only the final PDF is kept
- Session IDs are 8-char UUID prefixes stored in Flask's server-side session
