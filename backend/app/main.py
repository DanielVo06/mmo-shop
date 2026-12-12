from fastapi import FastAPI

from app.routers import admin, auth, catalog, orders, webhook

app = FastAPI(title="MMO Shop")
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(catalog.router)
app.include_router(orders.router)
app.include_router(webhook.router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}
