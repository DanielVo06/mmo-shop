from fastapi import FastAPI

from app.routers import auth

app = FastAPI(title="MMO Shop")
app.include_router(auth.router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}
