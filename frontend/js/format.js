export function shortTime(stamp) {
  if (!stamp) {
    return "—";
  }
  const matched = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(stamp);
  if (!matched) {
    return stamp;
  }
  return `${matched[2]}-${matched[3]} ${matched[4]}:${matched[5]}`;
}

export function kg(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  return `${value} 公斤`;
}

export function pairText(density, humidity) {
  if (density === null || density === undefined) {
    return "无点";
  }
  return `${density} / ${humidity}`;
}
