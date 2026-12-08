import { heatColor, heatInk } from "./heat_color.js";
import { kg } from "./format.js";
import { PendingStrip } from "./pending_strip.js";

const ACTIONS = [
  { cut: 3, label: "升降挂架" },
  { cut: 6, label: "双路抢挂" },
  { cut: 9, label: "错挂·整杆回退", extra: { choice: "整杆回退" } },
  { cut: 9, label: "错挂·影子隔离", extra: { choice: "影子隔离" } },
  { cut: 2, label: "启动干制计时" },
];

export const RodHeat = {
  components: { PendingStrip },
  props: ["rods", "rodNo", "shadow"],
  emits: ["pick", "cut"],
  computed: {
    gridStyle() {
      const cols = this.rods ? this.rods.cols : 6;
      return { gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` };
    },
    selected() {
      if (!this.rods) {
        return null;
      }
      return this.rods.cells.find((cell) => cell.rod_no === this.rodNo) || null;
    },
    actions() {
      return ACTIONS;
    },
  },
  methods: { heatColor, heatInk, kg },
  template: `
    <section class="rod-page" v-if="rods">
      <div class="rod-head">
        <div>
          <strong>{{ rods.room_name }}</strong>
          <span class="num">占用 {{ rods.occupied_count }} / {{ rods.rod_count }} · 均热 {{ rods.mean_heat }}</span>
        </div>
        <div class="heat-legend">
          <i :style="{ background: heatColor(8) }"></i><span>空杆</span>
          <i :style="{ background: heatColor(40) }"></i><span>低热</span>
          <i :style="{ background: heatColor(62) }"></i><span>中热</span>
          <i :style="{ background: heatColor(88) }"></i><span>高热</span>
        </div>
      </div>
      <div class="rod-grid" :style="gridStyle">
        <button
          v-for="cell in rods.cells"
          :key="cell.rod_no"
          type="button"
          class="rod"
          :class="{ on: cell.rod_no === rodNo, empty: !cell.occupied, bad: cell.mis_origin || !cell.load_reviewed }"
          :style="{ background: heatColor(cell.heat), color: heatInk(cell.heat) }"
          @click="$emit('pick', cell.rod_no)"
        >
          <span class="rod-no">{{ cell.row_name }} {{ cell.rod_no }}</span>
          <span class="rod-cap">{{ cell.caption }}</span>
          <span class="rod-kg num">{{ cell.occupied ? cell.wet_kg : "" }}</span>
        </button>
      </div>
      <div class="rod-tape" v-if="selected">
        <strong>{{ selected.rod_no }}</strong>
        <span>{{ selected.caption }}</span>
        <span>额定 {{ kg(selected.rated_kg) }}</span>
        <span>在挂 {{ kg(selected.wet_kg) }} · {{ selected.pieces }} 件</span>
        <span>挂架 {{ selected.rack_name }}</span>
        <span v-if="selected.lots.length">批次 {{ selected.lots.join("、") }}</span>
        <span v-if="selected.origin_rooms.length">来源 {{ selected.origin_rooms.join("、") }}</span>
      </div>
      <p class="shadow-line" v-if="shadow && shadow.length">
        影子搁置：
        <span v-for="item in shadow" :key="item.blank_lot">{{ item.blank_lot }} {{ item.reason }}</span>
      </p>
      <PendingStrip :actions="actions" @cut="(cut, extra) => $emit('cut', cut, extra)" />
      <p class="shadow-line">
        抢挂口径：一根杆只留一批生坯；甲路占杆与挂坯同笔，乙路草案先进影子匣再升正。
        当日路线选定后不混用，后到的一袋整笔撤销。
      </p>
    </section>
    <p v-else class="wait">正在铺挂杆</p>
  `,
};
