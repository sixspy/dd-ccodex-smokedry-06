"""熏房用词。种子、曲线和空桩共用这一套，避免各写各的阶段名。"""

PHASES = ("预热", "一段熏", "冷藏静置", "二段熏", "出熏", "清灰")

VENTS = ("闭合", "半开", "全开")

VERDICTS = ("待回样", "待判定", "已回样", "不合格")

SPECIES = ("腊肉", "熏鱼", "豆干")

CHOICE_MIS = ("整杆回退", "影子隔离")

CHOICE_BAND = ("整房停熏", "单杆摘除")

ROW_NAMES = {1: "上层", 2: "中层", 3: "下层", 4: "底层", 5: "地排"}

RACK_NAMES = {0: "平置", 1: "半升", 2: "升满"}

DRIFT_LIMIT = 1.5

DENSITY_AXIS = 40.0

HUMIDITY_AXIS = 100.0

PROBE_MAIN = "主探"

PROBE_SIDE = "副探"
