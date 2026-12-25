# Study companion

Step 1: upload notes per subject and search them by meaning, with page numbers.

## Run it
Needs Python 3.10+ and Docker.

    docker compose up -d
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # add your Gemini API key
    streamlit run app.py

Tests (no API key needed): `python -m pytest`

## Done when
Ask 10 questions from your own notes and check the right page is in the top 5.
