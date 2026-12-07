"""十五个切口的写入口。它们都返回 pending，不改库。"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.smokehouse.auth import user_dep
from backend.smokehouse.choices.density_band import choose_density_band
from backend.smokehouse.choices.mis_hang import choose_mis_hang
from backend.smokehouse.contention.chill_hold import open_second_smoke
from backend.smokehouse.contention.dual_hang import claim_dual_hang
from backend.smokehouse.contention.trial_sale import mark_trial_sale
from backend.smokehouse.curveshift.gap_fill import fill_shift_mean
from backend.smokehouse.db import session
from backend.smokehouse.flavorhold.prefill_outbound import prefill_outbound
from backend.smokehouse.gates.door_latch import commit_official_point
from backend.smokehouse.gates.probe_drift import start_dry_clock
from backend.smokehouse.gates.rod_load_review import raise_rack
from backend.smokehouse.gates.vent_half import stamp_flavor_pass
from backend.smokehouse.lineage.cross_room_lot import judge_cross_room
from backend.smokehouse.lineage.dehumidifier_token import claim_dehumidifier
from backend.smokehouse.lookup import Missing
from backend.smokehouse.weigh.ash_clearance import open_next_after_ash
from backend.smokehouse.weigh.wet_dry_align import align_wet_dry

router = APIRouter(prefix="/api/smoke", tags=["烟熏空桩"])


class OfficialPointIn(BaseModel):
    run_code: str
    density: float
    humidity: float
    sampled_at: str | None = None


class RunIn(BaseModel):
    run_code: str


class RodIn(BaseModel):
    run_code: str
    rod_no: str


class DualHangIn(BaseModel):
    run_code: str
    rod_no: str
    blank_lot: str
    origin_room: str
    wet_kg: float
    pieces: int = 1
    species: str = "腊肉"


class ChoiceIn(BaseModel):
    run_code: str
    choice: str
    rod_no: str | None = None


class StampIn(BaseModel):
    run_code: str
    sample_code: str


class PrefillIn(BaseModel):
    sample_code: str
    outbound_score: float


class DehuIn(BaseModel):
    slot_code: str
    run_code: str


class AshIn(BaseModel):
    room_code: str
    proposed_run_code: str


def _finish(fn, *args, **kwargs):
    try:
        with session() as conn:
            return fn(conn, *args, **kwargs)
    except Missing as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/gates/door-latch/official-point")
def official_point(body: OfficialPointIn, user: dict = Depends(user_dep)):
    return _finish(
        commit_official_point,
        body.run_code,
        body.density,
        body.humidity,
        body.sampled_at,
        operator=user["display_name"],
    )


@router.post("/gates/probe-drift/start-dry-clock")
def dry_clock(body: RunIn, user: dict = Depends(user_dep)):
    return _finish(start_dry_clock, body.run_code, operator=user["display_name"])


@router.post("/gates/rod-load/raise-rack")
def rack(body: RodIn, user: dict = Depends(user_dep)):
    return _finish(raise_rack, body.run_code, body.rod_no, operator=user["display_name"])


@router.post("/gates/vent/flavor-pass-stamp")
def flavor_stamp(body: StampIn, user: dict = Depends(user_dep)):
    return _finish(stamp_flavor_pass, body.run_code, body.sample_code, operator=user["display_name"])


@router.post("/curveshift/gap-fill/shift-mean")
def gap_mean(body: RunIn, user: dict = Depends(user_dep)):
    return _finish(fill_shift_mean, body.run_code, operator=user["display_name"])


@router.post("/contention/dual-hang")
def dual_hang(body: DualHangIn, user: dict = Depends(user_dep)):
    return _finish(
        claim_dual_hang,
        body.run_code,
        body.rod_no,
        body.blank_lot,
        body.origin_room,
        body.wet_kg,
        body.pieces,
        body.species,
        operator=user["display_name"],
    )


@router.post("/contention/trial-sale-mark")
def trial_sale(body: RunIn, user: dict = Depends(user_dep)):
    return _finish(mark_trial_sale, body.run_code, operator=user["display_name"])


@router.post("/contention/second-smoke")
def second_smoke(body: RunIn, user: dict = Depends(user_dep)):
    return _finish(open_second_smoke, body.run_code, operator=user["display_name"])


@router.post("/choices/mis-hang")
def mis_hang(body: ChoiceIn, user: dict = Depends(user_dep)):
    return _finish(choose_mis_hang, body.run_code, body.choice, body.rod_no, operator=user["display_name"])


@router.post("/choices/density-band")
def density_band(body: ChoiceIn, user: dict = Depends(user_dep)):
    return _finish(
        choose_density_band,
        body.run_code,
        body.choice,
        body.rod_no,
        operator=user["display_name"],
    )


@router.post("/flavorhold/prefill-outbound")
def prefill(body: PrefillIn, user: dict = Depends(user_dep)):
    return _finish(prefill_outbound, body.sample_code, body.outbound_score, operator=user["display_name"])


@router.post("/lineage/cross-room")
def cross_room(body: RunIn, user: dict = Depends(user_dep)):
    return _finish(judge_cross_room, body.run_code, operator=user["display_name"])


@router.post("/lineage/dehumidifier-token")
def dehu_token(body: DehuIn, user: dict = Depends(user_dep)):
    return _finish(claim_dehumidifier, body.slot_code, body.run_code, operator=user["display_name"])


@router.post("/weigh/wet-dry-align")
def wet_dry(body: RunIn, user: dict = Depends(user_dep)):
    return _finish(align_wet_dry, body.run_code, operator=user["display_name"])


@router.post("/weigh/ash-next-run")
def ash_next(body: AshIn, user: dict = Depends(user_dep)):
    return _finish(
        open_next_after_ash,
        body.room_code,
        body.proposed_run_code,
        operator=user["display_name"],
    )
