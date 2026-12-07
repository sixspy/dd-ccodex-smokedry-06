const STOPS = [
  [22, 14, 11],
  [92, 48, 28],
  [196, 106, 47],
  [240, 198, 140],
];

export function heatColor(score) {
  const t = Math.max(0, Math.min(100, Number(score) || 0)) / 100;
  const scaled = t * (STOPS.length - 1);
  const index = Math.min(STOPS.length - 2, Math.floor(scaled));
  const mix = scaled - index;
  const left = STOPS[index];
  const right = STOPS[index + 1];
  const rgb = left.map((channel, pos) => Math.round(channel + (right[pos] - channel) * mix));
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

export function heatInk(score) {
  return Number(score) >= 68 ? "#1a120e" : "#f3e6d4";
}
