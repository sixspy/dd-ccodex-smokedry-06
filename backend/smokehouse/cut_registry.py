"""十五个切口的名册，和空桩文件一一对应。"""

from backend.smokehouse.choices import density_band, mis_hang
from backend.smokehouse.contention import chill_hold, dual_hang, trial_sale
from backend.smokehouse.curveshift import gap_fill
from backend.smokehouse.flavorhold import prefill_outbound
from backend.smokehouse.gates import door_latch, probe_drift, rod_load_review, vent_half
from backend.smokehouse.lineage import cross_room_lot, dehumidifier_token
from backend.smokehouse.weigh import ash_clearance, wet_dry_align

MODULES = (
    door_latch,
    probe_drift,
    rod_load_review,
    vent_half,
    gap_fill,
    dual_hang,
    trial_sale,
    chill_hold,
    mis_hang,
    density_band,
    prefill_outbound,
    cross_room_lot,
    dehumidifier_token,
    wet_dry_align,
    ash_clearance,
)


def all_cuts() -> list[dict]:
    found = [
        {"cut": mod.CUT_NO, "title": mod.TITLE, "path": mod.PATH, "method": "POST"}
        for mod in MODULES
    ]
    found.sort(key=lambda item: item["cut"])
    return found
