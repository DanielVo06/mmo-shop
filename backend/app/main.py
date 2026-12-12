from fastapi import FastAPI

app = FastAPI(title="MMO Shop")


@app.get("/health")
def health() -> dict:
    return {"ok": True}
