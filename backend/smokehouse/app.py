"""烟熏干制房入口。启动时建表，空库则灌种子。"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.smokehouse.db import connect, init_schema
from backend.smokehouse.routes_cuts import router as cut_router
from backend.smokehouse.routes_read import router as read_router
from backend.smokehouse.seed import seed_all

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


def bootstrap() -> None:
    conn = connect()
    try:
        init_schema(conn)
        count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if int(count) == 0:
            seed_all(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    bootstrap()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="烟熏干制房", lifespan=lifespan)
    app.include_router(read_router)
    app.include_router(cut_router)
    app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="ui")
    return app


app = create_app()
