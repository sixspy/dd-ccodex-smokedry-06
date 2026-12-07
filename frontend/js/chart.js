export function parseStamp(text) {
  const matched = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})$/.exec(text || "");
  if (!matched) {
    return Number.NaN;
  }
  return Date.UTC(
    Number(matched[1]),
    Number(matched[2]) - 1,
    Number(matched[3]),
    Number(matched[4]),
    Number(matched[5]),
    Number(matched[6]),
  );
}

export function twinChart(points, target, gaps) {
  const width = 860;
  const height = 320;
  const padL = 48;
  const padR = 52;
  const padT = 18;
  const padB = 28;
  const innerW = width - padL - padR;
  const innerH = height - padT - padB;
  const densityMax = 40;
  const humidityMax = 100;
  const empty = {
    width,
    height,
    empty: true,
    grid: [],
    ticks: [],
    gapLines: [],
    pointXs: [],
    densityPath: "",
    humidityPath: "",
    band: null,
  };
  if (!points || !points.length) {
    return empty;
  }
  const times = points.map((point) => parseStamp(point.sampled_at));
  const start = times[0];
  const end = times[times.length - 1];
  const span = Math.max(end - start, 1);
  const xOf = (moment) => padL + ((moment - start) / span) * innerW;
  const yDensity = (value) => padT + (1 - Number(value) / densityMax) * innerH;
  const yHumidity = (value) => padT + (1 - Number(value) / humidityMax) * innerH;
  const pathOf = (yOf, key) =>
    points
      .map((point, index) => {
        const command = index === 0 ? "M" : "L";
        return `${command}${xOf(times[index]).toFixed(1)} ${yOf(point[key]).toFixed(1)}`;
      })
      .join(" ");
  const grid = [];
  for (let step = 0; step <= 4; step += 1) {
    const y = padT + (innerH * step) / 4;
    grid.push({ x1: padL, y1: y, x2: width - padR, y2: y });
  }
  const ticks = [];
  for (let step = 0; step <= 4; step += 1) {
    const ratio = step / 4;
    ticks.push({
      y: padT + innerH * (1 - ratio),
      density: Math.round(densityMax * ratio),
      humidity: Math.round(humidityMax * ratio),
    });
  }
  let band = null;
  if (target && target.hi !== undefined && target.lo !== undefined) {
    const yTop = yDensity(target.hi);
    const yBot = yDensity(target.lo);
    band = { x: padL, y: Math.min(yTop, yBot), w: innerW, h: Math.abs(yBot - yTop) };
  }
  const gapLines = (gaps || []).map((gap) => ({
    x: xOf(parseStamp(gap.after)),
    y1: padT,
    y2: padT + innerH,
    minutes: gap.minutes,
  }));
  return {
    width,
    height,
    empty: false,
    densityPath: pathOf(yDensity, "density"),
    humidityPath: pathOf(yHumidity, "humidity"),
    grid,
    ticks,
    band,
    gapLines,
    pointXs: times.map((moment) => xOf(moment)),
    padL,
    padT,
    innerH,
  };
}

export function nearestIndex(pointXs, viewX) {
  if (!pointXs || !pointXs.length) {
    return -1;
  }
  let best = 0;
  let bestDist = Infinity;
  pointXs.forEach((x, index) => {
    const dist = Math.abs(x - viewX);
    if (dist < bestDist) {
      bestDist = dist;
      best = index;
    }
  });
  return best;
}
