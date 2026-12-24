from fastapi import FastAPI

from app.routers import (
    block_router,
    flat_membership_router,
    flat_router,
    society_router,
    user_router,
)

app = FastAPI(title="SocietyOS API", version="0.1.0")

app.include_router(society_router)
app.include_router(block_router)
app.include_router(flat_router)
app.include_router(user_router)
app.include_router(flat_membership_router)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
