from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.api import auth_routes, scan, findings, review, history

app = FastAPI(title="Credential Detector", version="1.0.0")

s = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=s.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router, prefix="/api/v1")
app.include_router(scan.router,        prefix="/api/v1")
app.include_router(findings.router,    prefix="/api/v1")
app.include_router(review.router,      prefix="/api/v1")
app.include_router(history.router,     prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
