function lastPoint(curves) {
  if (!curves || !curves.points || !curves.points.length) {
    return { density: 0, humidity: 0 };
  }
  return curves.points[curves.points.length - 1];
}

function firstSample(flavor, preferOpen) {
  const draws = (flavor && flavor.draws) || [];
  if (!draws.length) {
    return "";
  }
  if (preferOpen) {
    const open = draws.find((draw) => !draw.returned);
    if (open) {
      return open.sample_code;
    }
  }
  return draws[0].sample_code;
}

export function buildCutBody(cut, ctx, extra) {
  const detail = ctx.detail;
  if (!detail) {
    throw new Error("先选定房次");
  }
  const run = detail.run_code;
  const rod = ctx.rodNo || "R1C1";
  const point = lastPoint(ctx.curves);
  const slot = (detail.dehumidifier && detail.dehumidifier[0]) || { slot_code: "" };
  const more = extra || {};
  if (cut === 1) {
    return { run_code: run, density: point.density, humidity: point.humidity };
  }
  if (cut === 2 || cut === 5 || cut === 7 || cut === 8 || cut === 12 || cut === 14) {
    return { run_code: run };
  }
  if (cut === 3) {
    return { run_code: run, rod_no: rod };
  }
  if (cut === 4) {
    return { run_code: run, sample_code: firstSample(ctx.flavor, false) };
  }
  if (cut === 6) {
    return {
      run_code: run,
      rod_no: rod,
      blank_lot: `抢-${rod}`,
      origin_room: detail.room_code,
      wet_kg: 4,
      pieces: 2,
      species: detail.species,
    };
  }
  if (cut === 9 || cut === 10) {
    return { run_code: run, choice: more.choice, rod_no: rod };
  }
  if (cut === 11) {
    return { sample_code: firstSample(ctx.flavor, true), outbound_score: 8 };
  }
  if (cut === 13) {
    return { slot_code: slot.slot_code, run_code: run };
  }
  if (cut === 15) {
    return { room_code: detail.room_code, proposed_run_code: `NEXT-${detail.room_code}` };
  }
  throw new Error("没有这个切口");
}
