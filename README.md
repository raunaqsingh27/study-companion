# Study companion

Upload notes per subject and chat with them, with page citations and saved chat memory.

## Run it
Needs Python 3.10+ and Docker.

    docker compose up -d
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # add your Gemini API key
    streamlit run app.py

Tests (no API key needed): `python -m pytest`

