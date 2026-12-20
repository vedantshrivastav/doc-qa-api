# Document Q&A and Summarizer API

A REST API where users upload PDF files, get a summary, and ask questions about
them. Summaries and answers come from Google Gemini.

## Tech stack

- Python, FastAPI, Pydantic
- SQLAlchemy, with SQLite by default
- JWT login, passwords hashed with bcrypt
- pypdf for text extraction
- Google Gemini through the `google-genai` SDK

## Endpoints

| Method | Path | What it does |
|---|---|---|
| POST | `/auth/register` | Create an account |
| POST | `/auth/login` | Log in and get a JWT (valid for 1 hour) |
| POST | `/documents` | Upload a PDF (up to 10 MB) and save its text |
| GET | `/documents` | List my documents (`page`, `page_size`) |
| POST | `/documents/{id}/summarize` | Create and save a summary |
| POST | `/documents/{id}/ask` | Ask a question about the document |
| GET | `/history` | My past summaries and questions |
| GET | `/stats` | My document count, questions per document, last activity |

All endpoints except register and login need the header
`Authorization: Bearer <token>`. A document that belongs to another user
returns 404.

## Setup

Needs Python 3.11 or newer. Commands are for Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in `.env`:

| Setting | Meaning |
|---|---|
| `SECRET_KEY` | Signs the JWTs. The app does not start without it. |
| `DATABASE_URL` | Database connection string. Default: a local SQLite file. |
| `GEMINI_API_KEY` | Needed for summaries and answers. Get one at https://aistudio.google.com/apikey |
| `GEMINI_MODEL` | Gemini model name. Default: `gemini-3.8-flash` |

Create a secret key with:

```powershell
.\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
```

Start the server:

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

### Using another database

Set `DATABASE_URL` and install a driver for that database, for example:

- PostgreSQL: `postgresql+psycopg://user:password@localhost/docqa` (install `psycopg[binary]`)
- MySQL: `mysql+pymysql://user:password@localhost/docqa` (install `pymysql`)

The project has been run only on SQLite so far.

## Postman

Import `postman/doc-qa-api.postman_collection.json` and run the requests from top
to bottom. Login saves the token and upload saves the document id, so later
requests use them automatically. In "Upload PDF", choose a file first.

## How answering works

1. The document text is split into chunks of 200 words that overlap by 40 words.
2. Each chunk is scored by how many keywords it shares with the question.
3. The best 4 chunks are sent to Gemini, which is told to answer only from them.
4. If no chunk matches, the API says the answer was not found without calling Gemini.

## Errors

| Status | When |
|---|---|
| 400 | The PDF is invalid, damaged, password-protected, or has no text |
| 401 | Wrong login, or a missing, invalid or expired token |
| 404 | The document does not exist or belongs to someone else |
| 409 | The email is already registered |
| 413 | The file is larger than 10 MB |
| 422 | The input has the wrong format |
| 502 | Gemini failed or gave no answer |
| 503 | `GEMINI_API_KEY` is not set |

## Limitations

- Scanned PDFs do not work, because there is no OCR.
- Keyword matching does not understand synonyms and is designed for English.
- Gemini is told to use only the document, but an LLM can still make mistakes.
- Document text is sent to Google when you summarize or ask.
- There are no database migrations. `create_all` creates missing tables but does
  not change existing ones.
