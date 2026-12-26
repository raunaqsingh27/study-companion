# Study companion

Chat with your own notes, get answers with page citations, and quiz yourself on what you keep getting wrong.

**Live demo:** https://adhyay-study-companion.streamlit.app (invite only)

![Chat with citations](docs/chat.png)
![Quiz and weak topics](docs/quiz.png)

## Features
- PDF notes organised by subject, private to each user
- Streamed answers citing file and page
- Follow-up questions, with chat history saved per subject
- Multiple-choice quizzes generated from your notes
- Spaced review: a missed question is due immediately; correct answers in a row push it back 1, 3, 7, then 14 days
- Fallback to another model if one fails
- Google login with an invite list

## How it works
```mermaid
flowchart LR
  P[PDF] --> C[Chunks with page numbers] --> E[Gemini embeddings] --> D[(Postgres + pgvector)]
  Q[Question] --> R[Rewrite if follow-up] --> S[Search top 5] --> A[Model writes cited answer]
  D --> S
```

## Retrieval evaluation
20 questions on a 9-page DBMS PDF. A hit means a chunk from a correct page was returned.

| Search | Top 1 | Top 3 | Top 5 | MRR |
|---|---|---|---|---|
| Vector | 16 | 18 | 19 | 0.85 |
| Hybrid (vector + keyword) | 15 | 17 | 19 | 0.82 |

Hybrid search showed no gain, so vector search is the default. The test set is small, so this is not a general claim about either method.

## Run locally
Needs Python 3.10+ and a Postgres database with pgvector (Docker or a hosted one).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # add your API key and database URL
docker compose up -d               # skip if using a hosted database
streamlit run app.py
```

To run without Google login on your own computer, add `ALLOW_NO_LOGIN=1` to `.env`. Never set it on a deployed app.

Tests: `python -m pytest` (needs `DATABASE_URL`). Evaluation: `python evaluate.py <subject>`.

## Stack
Python, Streamlit, Gemini, Groq (fallback), Postgres, pgvector.

## Limitations
- Scanned PDFs are not supported, and images in PDFs are ignored.
- Search returns the closest passages even when none is relevant.
- Generated quiz questions can be wrong; check the cited page.
