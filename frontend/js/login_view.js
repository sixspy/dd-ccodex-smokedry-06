export const LoginPanel = {
  emits: ["enter"],
  data() {
    return {
      username: "smoke01",
      password: "smoke01",
      error: "",
      busy: false,
    };
  },
  methods: {
    async submit() {
      this.error = "";
      this.busy = true;
      try {
        const { request } = await import("./api.js");
        const profile = await request("/api/smoke/session/enter", {
          method: "POST",
          body: { username: this.username.trim(), password: this.password },
        });
        this.$emit("enter", profile);
      } catch (err) {
        this.error = err.message || "进不去";
      } finally {
        this.busy = false;
      }
    },
  },
  template: `
    <div class="login-stage">
      <form class="kiln-arch" @submit.prevent="submit">
        <p class="eyebrow">炭房当班</p>
        <h1>烟熏干制房</h1>
        <p class="arch-copy">东厢樟木、西厢果木、北墙冷熏。先报工号，再看房次曲线和挂杆。</p>
        <label>
          <span>工号</span>
          <input v-model="username" autocomplete="username" />
        </label>
        <label>
          <span>口令</span>
          <input v-model="password" type="password" autocomplete="current-password" />
        </label>
        <p v-if="error" class="login-error">{{ error }}</p>
        <button class="ember-btn wide" type="submit" :disabled="busy">{{ busy ? "核对中" : "进入熏房" }}</button>
      </form>
    </div>
  `,
};
