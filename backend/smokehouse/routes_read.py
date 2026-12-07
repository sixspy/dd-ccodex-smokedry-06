"""登录、房次、挂杆、曲线、风味和抽湿牌的读接口。"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.smokehouse.auth import enter, leave, user_dep
from backend.smokehouse.curves import series
from backend.smokehouse.db import session
from backend.smokehouse.flavor_qc import list_draws
from backend.smokehouse.hang_rods import grid
from backend.smokehouse.lookup import Missing
from backend.smokehouse.mutex import slots_for_room
from backend.smokehouse.rooms import get_run, list_runs
from backend.smokehouse.shadow import list_isolates
from backend.smokehouse.cut_registry import all_cuts

router = APIRouter(prefix="/api/smoke", tags=["烟熏读"])


class LoginIn(BaseModel):
    username: str
    password: str


def _read(fn, *args, **kwargs):
    try:
        with session() as conn:
            return fn(conn, *args, **kwargs)
    except Missing as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/health")
def health():
    return {"ok": True, "service": "烟熏干制房"}


@router.post("/session/enter")
def session_enter(body: LoginIn):
    with session() as conn:
        found = enter(conn, body.username, body.password)
    if found is None:
        raise HTTPException(status_code=401, detail="工号或口令不对")
    return found


@router.post("/session/leave")
def session_leave(user: dict = Depends(user_dep)):
    with session() as conn:
        leave(conn, user["token"])
    return {"ok": True}


@router.get("/cuts")
def cuts(_user: dict = Depends(user_dep)):
    return {"cuts": all_cuts()}


@router.get("/kiln-runs")
def kiln_runs(_user: dict = Depends(user_dep)):
    return _read(list_runs)


@router.get("/kiln-runs/{run_code}")
def kiln_run(run_code: str, _user: dict = Depends(user_dep)):
    return _read(get_run, run_code)


@router.get("/kiln-runs/{run_code}/hang-rods")
def hang_rods(run_code: str, _user: dict = Depends(user_dep)):
    return _read(grid, run_code)


@router.get("/kiln-runs/{run_code}/curves")
def curves(run_code: str, _user: dict = Depends(user_dep)):
    return _read(series, run_code)


@router.get("/kiln-runs/{run_code}/flavor-draws")
def flavor_draws(run_code: str, _user: dict = Depends(user_dep)):
    return _read(list_draws, run_code)


@router.get("/rooms/{room_code}/dehumidifier")
def dehumidifier(room_code: str, _user: dict = Depends(user_dep)):
    return _read(slots_for_room, room_code)


@router.get("/shadow-isolates")
def shadow_isolates(run_code: str | None = None, _user: dict = Depends(user_dep)):
    return _read(list_isolates, run_code)
