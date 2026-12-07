"""房次时刻。全库用同一套不带时区的文本，方便和种子对账。"""

from datetime import datetime, timedelta

FMT = "%Y-%m-%dT%H:%M:%S"


def parse_ts(text: str) -> datetime:
    return datetime.strptime(text, FMT)


def fmt_ts(moment: datetime) -> str:
    return moment.strftime(FMT)


def add_minutes(text: str, minutes: int) -> str:
    return fmt_ts(parse_ts(text) + timedelta(minutes=int(minutes)))


def minutes_between(earlier: str, later: str) -> int:
    delta = parse_ts(later) - parse_ts(earlier)
    return int(delta.total_seconds() // 60)


def earlier_than(left: str, right: str) -> bool:
    return parse_ts(left) < parse_ts(right)


def now_text() -> str:
    return fmt_ts(datetime.now())
