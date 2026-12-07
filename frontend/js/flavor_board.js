import { shortTime } from "./format.js";
import { PendingStrip } from "./pending_strip.js";

const ACTIONS = [
  { cut: 4, label: "出烟阀合格戳" },
  { cut: 11, label: "预填出库风味分" },
  { cut: 12, label: "错源检定" },
];

export const FlavorBoard = {
  components: { PendingStrip },
  props: ["flavor", "detail"],
  emits: ["cut"],
  computed: {
    actions() {
      return ACTIONS;
    },
  },
  methods: { shortTime },
  template: `
    <section class="flavor-page" v-if="flavor">
      <header class="flavor-head">
        <div>
          <strong>{{ flavor.species }}抽检</strong>
          <span>{{ flavor.room_name }} · 出烟阀{{ flavor.vent_position }}</span>
        </div>
        <p class="num">
          共 {{ flavor.count }} 张
          <template v-if="flavor.pending_return"> · 未回 {{ flavor.pending_return }}</template>
        </p>
      </header>
      <div class="slips" v-if="flavor.draws.length">
        <article v-for="draw in flavor.draws" :key="draw.sample_code" class="slip">
          <p class="slip-code">{{ draw.sample_code }}</p>
          <p class="slip-rod">挂杆 {{ draw.rod_no }} · {{ draw.verdict }}</p>
          <p class="slip-time">抽取 {{ shortTime(draw.drawn_at) }}</p>
          <p class="slip-time">回样 {{ draw.returned ? shortTime(draw.returned_at) : "未回" }}</p>
          <ul>
            <li v-for="(line, idx) in draw.lines" :key="idx">{{ line }}</li>
          </ul>
        </article>
      </div>
      <p v-else class="wait">这房次还没有风味样</p>
      <PendingStrip :actions="actions" @cut="(cut, extra) => $emit('cut', cut, extra)" />
    </section>
    <p v-else class="wait">正在铺抽检条</p>
  `,
};
