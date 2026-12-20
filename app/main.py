from fastapi import FastAPI

from app import models
from app.database import engine
from app.routers import auth, documents, history, stats

# Create any tables that do not exist yet.
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Document Q&A and Summarizer API")

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(history.router)
app.include_router(stats.router)
