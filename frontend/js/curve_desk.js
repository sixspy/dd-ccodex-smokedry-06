import { twinChart, nearestIndex } from "./chart.js";
import { heatColor, heatInk } from "./heat_color.js";
import { shortTime, pairText } from "./format.js";
import { PendingStrip } from "./pending_strip.js";

const ACTIONS = [
  { cut: 1, label: "落正式烟密度点" },
  { cut: 5, label: "班末均值填平" },
  { cut: 10, label: "越带·整房停熏", extra: { choice: "整房停熏" } },
  { cut: 10, label: "越带·单杆摘除", extra: { choice: "单杆摘除" } },
  { cut: 8, label: "开第二段熏程" },
  { cut: 7, label: "试熏标可售" },
  { cut: 14, label: "湿干同笔对齐" },
  { cut: 15, label: "清灰后开下一房" },
  { cut: 13, label: "抢抽湿机位" },
];

export const CurveDesk = {
  components: { PendingStrip },
  props: ["detail", "curves", "rods"],
  emits: ["cut", "pick"],
  data() {
    return { hover: -1 };
  },
  computed: {
    chart() {
      if (!this.curves) {
        return twinChart([], null, []);
      }
      return twinChart(this.curves.points, this.curves.target_density, this.curves.gaps);
    },
    readout() {
      if (this.hover < 0 || !this.curves || !this.curves.points[this.hover]) {
        return null;
      }
      const point = this.curves.points[this.hover];
      return {
        time: shortTime(point.sampled_at),
        density: point.density,
        humidity: point.humidity,
      };
    },
    actions() {
      return ACTIONS;
    },
  },
  methods: {
    heatColor,
    heatInk,
    shortTime,
    pairText,
    onMove(evt) {
      if (!this.chart.pointXs.length) {
        return;
      }
      const rect = evt.currentTarget.getBoundingClientRect();
      const viewX = ((evt.clientX - rect.left) / rect.width) * this.chart.width;
      this.hover = nearestIndex(this.chart.pointXs, viewX);
    },
    onLeave() {
      this.hover = -1;
    },
  },
  template: `
    <section class="desk" v-if="detail && curves">
      <div class="rail">
        <span
          v-for="step in detail.phase_rail"
          :key="step.name"
          class="rail-step"
          :class="step.state"
        >{{ step.name }}</span>
      </div>
      <p class="kiln-note">{{ detail.kiln_note }}</p>
      <div class="chart-panel">
        <div class="chart-head">
          <div>
            <strong>{{ detail.run_code }}</strong>
            <span>{{ detail.room_name }} · {{ detail.wood }} · {{ detail.batch_label }}</span>
          </div>
          <div class="legend">
            <i class="swatch density"></i><span>烟密度</span>
            <i class="swatch humidity"></i><span>湿度</span>
          </div>
        </div>
        <svg
          v-if="!chart.empty"
          class="curve-svg"
          :viewBox="'0 0 ' + chart.width + ' ' + chart.height"
          @mousemove="onMove"
          @mouseleave="onLeave"
        >
          <rect
            v-if="chart.band"
            class="band"
            :x="chart.band.x"
            :y="chart.band.y"
            :width="chart.band.w"
            :height="chart.band.h"
          />
          <line
            v-for="(g, idx) in chart.grid"
            :key="'g' + idx"
            class="grid-line"
            :x1="g.x1" :y1="g.y1" :x2="g.x2" :y2="g.y2"
          />
          <line
            v-for="(gap, idx) in chart.gapLines"
            :key="'gap' + idx"
            class="gap-line"
            :x1="gap.x" :y1="gap.y1" :x2="gap.x" :y2="gap.y2"
          />
          <path class="line-density" :d="chart.densityPath" />
          <path class="line-humidity" :d="chart.humidityPath" />
          <text
            v-for="tick in chart.ticks"
            :key="'d' + tick.density"
            class="tick density"
            :x="8"
            :y="tick.y + 4"
          >{{ tick.density }}</text>
          <text
            v-for="tick in chart.ticks"
            :key="'h' + tick.humidity"
            class="tick humidity"
            :x="chart.width - 36"
            :y="tick.y + 4"
          >{{ tick.humidity }}</text>
        </svg>
        <p v-else class="empty-curve">这条房次还没有曲线点</p>
        <p class="chart-caption">
          左轴烟密度，右轴湿度。暖色带是目标烟密度。红虚线是长于本房最短采样间隔的断点。
          <template v-if="readout">
            此刻 {{ readout.time }}，烟密度 {{ readout.density }}，湿度 {{ readout.humidity }}。
          </template>
        </p>
      </div>
      <div class="band-row num" v-if="curves.density_band">
        <span>烟密度 欠带 {{ curves.density_band['欠带'] }} · 带内 {{ curves.density_band['带内'] }} · 越带 {{ curves.density_band['越带'] }}</span>
        <span>湿度 欠带 {{ curves.humidity_band['欠带'] }} · 带内 {{ curves.humidity_band['带内'] }} · 越带 {{ curves.humidity_band['越带'] }}</span>
        <span v-if="curves.shift_mean">只读均值 {{ curves.shift_mean.density }} / {{ curves.shift_mean.humidity }}</span>
        <span v-if="curves.live_humidity_drift !== null">主副探湿度差 {{ curves.live_humidity_drift }}</span>
      </div>
      <div class="strip-head">挂杆占用</div>
      <div class="heat-strip" v-if="rods">
        <button
          v-for="cell in rods.cells"
          :key="cell.rod_no"
          type="button"
          class="heat-cell"
          :style="{ background: heatColor(cell.heat), color: heatInk(cell.heat) }"
          :title="cell.rod_no + ' ' + cell.caption"
          @click="$emit('pick', cell.rod_no)"
        >{{ cell.col_ix }}</button>
      </div>
      <div class="slot-line" v-if="detail.dehumidifier">
        <span v-for="slot in detail.dehumidifier" :key="slot.slot_code">{{ slot.text }}</span>
      </div>
      <PendingStrip :actions="actions" @cut="(cut, extra) => $emit('cut', cut, extra)" />
    </section>
    <p v-else class="wait">正在铺房次曲线</p>
  `,
};
