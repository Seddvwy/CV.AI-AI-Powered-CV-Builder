"""
seed_test.py — Test the CV builder with Mohamed's portfolio data
Run with: python seed_test.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from cv_engine import save_cv, compile_pdf, render_latex
from ai_engine import apply_updates

# ── Mohamed's CV data from his Upwork portfolio ──────────────────────────────

cv = {
    "name": "Mohamed Ahmed",
    "email": "mohamed@example.com",
    "phone": "+20 1XX XXX XXXX",
    "location": "Cairo, Egypt",
    "linkedin": "linkedin.com/in/mohamed-ahmed-ai",
    "github": "github.com/mohamedr",
    "website": "",
    "summary": (
        "AI Engineer and Data Scientist with 2–4 years of experience building production ML systems "
        "across the full lifecycle — from data ingestion and model training to deployment and monitoring. "
        "Specialising in LLM applications, RAG pipelines, and NLP. "
        "Proficient in Python, PyTorch, LangChain, and the OpenAI API ecosystem. "
        "Freelance AI consultant on Upwork delivering end-to-end solutions for enterprise clients."
    ),
    "experience": [
        {
            "title": "AI Engineer & Data Scientist",
            "company": "Freelance (Upwork)",
            "location": "Remote",
            "start": "2022",
            "end": "Present",
            "bullets": [
                "Delivered end-to-end ML projects including churn prediction, NLP sentiment dashboards, and sales forecasting for enterprise clients across fintech, retail, and SaaS.",
                "Built and deployed RAG-based Q&A systems using LangChain, OpenAI, and Pinecone, reducing manual document search time by 70%.",
                "Developed a multi-tenant Inventory module for a Modular Monolith Spring Boot 3 application with RBAC, tenant isolation, Flyway migrations, and full test coverage.",
                "Maintained 4.9★ client rating across 10+ completed projects on Upwork.",
            ],
        },
    ],
    "projects": [
        {
            "name": "LexSearch — Legal RAG Chatbot",
            "url": "",
            "tech": "Python, LangChain, OpenAI ada-002, Pinecone, GPT-4, Flask",
            "bullets": [
                "Built a retrieval-augmented generation chatbot for legal document Q&A with PDF ingestion, chunk-level citation tracking, and a Pinecone vector store.",
                "Achieved sub-2s query latency at 95th percentile with 200+ concurrent users in load testing.",
                "Exported as a self-contained portfolio demo with interactive HTML artifact for client showcase.",
            ],
        },
        {
            "name": "Customer Churn Prediction Pipeline",
            "url": "",
            "tech": "Python, XGBoost, LightGBM, Airflow, Streamlit",
            "bullets": [
                "Engineered 60+ features from raw transactional data; trained ensemble model achieving 0.91 AUC-ROC.",
                "Built Airflow DAG for weekly retraining and Streamlit dashboard for business team monitoring.",
            ],
        },
        {
            "name": "NLP Sentiment Intelligence Dashboard",
            "url": "",
            "tech": "Python, DistilBERT, HuggingFace, Streamlit",
            "bullets": [
                "Fine-tuned DistilBERT on domain-specific review data, achieving 89% accuracy on 5-class sentiment.",
                "Delivered real-time dashboard with entity extraction and trend visualisation for e-commerce client.",
            ],
        },
        {
            "name": "Sales Forecasting System",
            "url": "",
            "tech": "Python, Prophet, LightGBM, FastAPI",
            "bullets": [
                "Built hybrid forecasting system combining Prophet for seasonality and LightGBM for residual correction, reducing MAPE by 23% vs baseline.",
                "Deployed as FastAPI microservice with automated retraining triggers.",
            ],
        },
    ],
    "education": [
        {
            "degree": "B.Sc. Computer Science / Engineering",
            "school": "Cairo University",
            "location": "Cairo, Egypt",
            "start": "2018",
            "end": "2022",
            "gpa": "",
            "notes": "Focus: Machine Learning, Data Structures, Software Engineering",
        }
    ],
    "skills": {
        "Languages": ["Python", "SQL", "Java", "Bash"],
        "ML / DL": ["PyTorch", "scikit-learn", "XGBoost", "LightGBM", "HuggingFace Transformers", "DistilBERT"],
        "LLM / NLP": ["LangChain", "OpenAI API", "Pinecone", "RAG", "Prompt Engineering", "Fine-tuning"],
        "Data Engineering": ["Airflow", "Pandas", "NumPy", "dbt", "PostgreSQL"],
        "Backend / Infra": ["Flask", "FastAPI", "Spring Boot", "Docker", "Git", "AWS"],
        "Visualisation": ["Streamlit", "Matplotlib", "Seaborn", "Plotly"],
    },
    "certifications": [
        {
            "name": "Deep Learning Specialisation",
            "issuer": "DeepLearning.AI / Coursera",
            "date": "2022",
            "url": "",
        },
        {
            "name": "Machine Learning Engineering for Production (MLOps)",
            "issuer": "DeepLearning.AI / Coursera",
            "date": "2023",
            "url": "",
        },
    ],
}

# ── Save as test session ──────────────────────────────────────────────────────

SESSION_ID = "test001"
save_cv(SESSION_ID, cv)
print(f"✓ Saved CV for '{cv['name']}' as session '{SESSION_ID}'")

# ── Test LaTeX rendering ──────────────────────────────────────────────────────

print("\n── LaTeX Render Test ──")
latex = render_latex(cv)
print(f"✓ Generated {len(latex)} chars of LaTeX")
print("  First 300 chars:", latex[:300].replace('\n', ' '))

# ── Test PDF compilation ──────────────────────────────────────────────────────

print("\n── PDF Compilation Test ──")
print("  Compiling... (this takes ~5s)")
success, pdf_path, error = compile_pdf(cv)

if success:
    import os
    size_kb = os.path.getsize(pdf_path) / 1024
    print(f"✓ PDF compiled successfully!")
    print(f"  Path: {pdf_path}")
    print(f"  Size: {size_kb:.1f} KB")
else:
    print(f"✗ Compilation failed:")
    print(error[:500])

print("\n── All tests done ──")
print(f"Start the app with: cd /home/claude/cv_builder && python app.py")
print(f"Then load your session at: http://localhost:5000/load/{SESSION_ID}")
