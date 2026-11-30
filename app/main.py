from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import users


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Geek Text API: Profile Management",
    description="CEN 4010 Software Engineering I. Profile Management feature by Jarif Hasan.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(users.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "docs": "/docs"}
