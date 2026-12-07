import { request } from "./api.js";
import { buildCutBody } from "./cut_actions.js";
import { pairText } from "./format.js";
import { LoginPanel } from "./login_view.js";
import { CurveDesk } from "./curve_desk.js";
import { RodHeat } from "./rod_heat.js";
import { FlavorBoard } from "./flavor_board.js";

const { createApp } = window.Vue;

const TOKEN_KEY = "smoke_token";
const PROFILE_KEY = "smoke_profile";

if (!window.Vue) {
  document.getElementById("app").textContent = "页面没能载入界面库";
} else {
  createApp({
    components: { LoginPanel, CurveDesk, RodHeat, FlavorBoard },
    data() {
      return {
        token: sessionStorage.getItem(TOKEN_KEY) || "",
        profile: JSON.parse(sessionStorage.getItem(PROFILE_KEY) || "null"),
        view: "curve",
        runs: [],
        runCode: "",
        detail: null,
        rods: null,
        curves: null,
        flavor: null,
        shadow: [],
        cutList: [],
        rodNo: "",
        error: "",
        pendingText: "",
        loading: false,
      };
    },
    computed: {
      views() {
        return [
          { id: "curve", label: "房次曲线台" },
          { id: "rods", label: "挂杆热力" },
          { id: "flavor", label: "风味抽检" },
        ];
      },
    },
    mounted() {
      window.addEventListener("keydown", this.onKey);
      if (this.token) {
        this.loadRuns();
      }
    },
    beforeUnmount() {
      window.removeEventListener("keydown", this.onKey);
    },
    methods: {
      pairText,
      authGone(err) {
        return err && (err.message === "未登录" || err.message === "会话失效");
      },
      async onEnter(profile) {
        this.token = profile.token;
        this.profile = profile;
        sessionStorage.setItem(TOKEN_KEY, profile.token);
        sessionStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
        this.error = "";
        await this.loadRuns();
      },
      async leave() {
        try {
          await request("/api/smoke/session/leave", { method: "POST", token: this.token });
        } catch (_err) {
          /* 离开时会话可能已经失效 */
        }
        this.token = "";
        this.profile = null;
        this.runs = [];
        this.detail = null;
        sessionStorage.removeItem(TOKEN_KEY);
        sessionStorage.removeItem(PROFILE_KEY);
      },
      async loadRuns() {
        this.loading = true;
        this.error = "";
        try {
          const [runs, book] = await Promise.all([
            request("/api/smoke/kiln-runs", { token: this.token }),
            request("/api/smoke/cuts", { token: this.token }),
          ]);
          this.runs = runs;
          this.cutList = book.cuts;
          if (!this.runCode && runs.length) {
            this.runCode = runs[0].run_code;
          }
          if (this.runCode) {
            await this.loadRun(this.runCode);
          }
        } catch (err) {
          this.error = err.message;
          if (this.authGone(err)) {
            this.token = "";
            sessionStorage.removeItem(TOKEN_KEY);
          }
        } finally {
          this.loading = false;
        }
      },
      async loadRun(code) {
        this.runCode = code;
        this.pendingText = "";
        this.error = "";
        try {
          const [detail, rods, curves, flavor, shadow] = await Promise.all([
            request(`/api/smoke/kiln-runs/${code}`, { token: this.token }),
            request(`/api/smoke/kiln-runs/${code}/hang-rods`, { token: this.token }),
            request(`/api/smoke/kiln-runs/${code}/curves`, { token: this.token }),
            request(`/api/smoke/kiln-runs/${code}/flavor-draws`, { token: this.token }),
            request(`/api/smoke/shadow-isolates?run_code=${code}`, { token: this.token }),
          ]);
          this.detail = detail;
          this.rods = rods;
          this.curves = curves;
          this.flavor = flavor;
          this.shadow = shadow;
          const occupied = rods.cells.find((cell) => cell.occupied);
          this.rodNo = occupied ? occupied.rod_no : rods.cells[0].rod_no;
        } catch (err) {
          this.error = err.message;
          if (this.authGone(err)) {
            this.token = "";
          }
        }
      },
      pickRod(rodNo) {
        this.rodNo = rodNo;
        this.view = "rods";
      },
      async onCut(cut, extra) {
        const meta = this.cutList.find((item) => item.cut === cut);
        if (!meta) {
          this.error = "切口名册还没读到";
          return;
        }
        this.error = "";
        try {
          const body = buildCutBody(cut, this, extra);
          const data = await request(meta.path, { method: "POST", body, token: this.token });
          this.pendingText = data.observation.text;
        } catch (err) {
          this.error = err.message;
        }
      },
      onKey(evt) {
        if (!this.token || !this.runs.length) {
          return;
        }
        if (evt.target && (evt.target.tagName === "INPUT" || evt.target.tagName === "TEXTAREA")) {
          return;
        }
        if (evt.key !== "ArrowLeft" && evt.key !== "ArrowRight") {
          return;
        }
        const index = this.runs.findIndex((run) => run.run_code === this.runCode);
        const next = evt.key === "ArrowRight" ? index + 1 : index - 1;
        if (next < 0 || next >= this.runs.length) {
          return;
        }
        this.loadRun(this.runs[next].run_code);
      },
    },
    template: `
      <div class="app-root">
        <login-panel v-if="!token" @enter="onEnter" />
        <template v-else>
          <header class="topbar">
            <div class="brand-block">
              <div class="brand">烟熏干制房</div>
              <div class="who" v-if="profile">{{ profile.display_name }} · {{ profile.role_name }}</div>
            </div>
            <nav class="nav">
              <button
                v-for="item in views"
                :key="item.id"
                type="button"
                :class="{ on: view === item.id }"
                @click="view = item.id"
              >{{ item.label }}</button>
              <button type="button" @click="leave">离开</button>
            </nav>
          </header>
          <div class="tags">
            <button
              v-for="run in runs"
              :key="run.run_code"
              type="button"
              class="tag"
              :class="{ on: run.run_code === runCode, trial: run.trial_only }"
              @click="loadRun(run.run_code)"
            >
              <span class="tag-code">{{ run.run_code }}</span>
              <span>{{ run.room_name }}</span>
              <span>{{ run.phase }}</span>
              <span class="num">{{ pairText(run.latest_density, run.latest_humidity) }}</span>
            </button>
          </div>
          <p v-if="error" class="banner">{{ error }}</p>
          <p v-if="pendingText" class="pending-line">{{ pendingText }}</p>
          <curve-desk
            v-if="view === 'curve'"
            :detail="detail"
            :curves="curves"
            :rods="rods"
            @pick="pickRod"
            @cut="onCut"
          />
          <rod-heat
            v-else-if="view === 'rods'"
            :rods="rods"
            :rod-no="rodNo"
            :shadow="shadow"
            @pick="pickRod"
            @cut="onCut"
          />
          <flavor-board
            v-else
            :flavor="flavor"
            :detail="detail"
            @cut="onCut"
          />
        </template>
      </div>
    `,
  }).mount("#app");
}
