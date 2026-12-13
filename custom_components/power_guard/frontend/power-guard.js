/* Power Guard – sidebar panel and Lovelace card (no build step, no dependencies). */

const PG_VERSION = "0.3.2";

const PG_TEXT = {
  en: {
    title: "Power Guard",
    guard: "Guard",
    on: "on",
    off: "off",
    settings: "Settings",
    add: "Add",
    search: "Find a switch to guard: name, entity or area…",
    only_devices: "Only Zigbee / Z-Wave / MQTT devices",
    no_match: "No matching switches.",
    more: "…and {n} more – type more letters",
    switch: "Switch",
    state: "State",
    status: "Status",
    incidents: "Incidents",
    last_event: "Last event",
    actions: "",
    turn_on: "Turn on",
    reset: "Reset",
    remove: "Remove",
    reset_all: "Reset all",
    remove_confirm: "Stop guarding {name}?",
    empty: "No switches are guarded yet. Add one above.",
    empty_card: "No switches are guarded yet. Add them in the Power Guard panel.",
    not_loaded: "Power Guard is not set up.",
    st_ok: "OK",
    st_problem: "Problem",
    st_retrying: "Turning on…",
    st_paused: "Paused",
    st_waiting: "Unavailable",
    s_on: "On",
    s_off: "Off",
    s_unavailable: "Unavailable",
    s_unknown: "Unknown",
    s_missing: "Missing",
    ev_restored: "Turned back on",
    ev_failed: "Turn-on failed",
    ev_off_no_retry: "Switched off",
    ev_unavailable: "Unavailable",
    ev_back_online: "Back online",
    attempt: "attempt",
    summary: "{n} guarded · {p} with problems · {i} incidents",
    guard_paused: "Guard is off – switches are not watched.",
  },
  pl: {
    title: "Power Guard",
    guard: "Strażnik",
    on: "włączony",
    off: "wyłączony",
    settings: "Ustawienia",
    add: "Dodaj",
    search: "Wyszukaj przełącznik do pilnowania: nazwa, encja lub obszar…",
    only_devices: "Tylko urządzenia Zigbee / Z-Wave / MQTT",
    no_match: "Brak pasujących przełączników.",
    more: "…i {n} więcej – wpisz więcej liter",
    switch: "Przełącznik",
    state: "Stan",
    status: "Status",
    incidents: "Incydenty",
    last_event: "Ostatnie zdarzenie",
    actions: "",
    turn_on: "Włącz",
    reset: "Reset",
    remove: "Usuń",
    reset_all: "Resetuj wszystko",
    remove_confirm: "Przestać pilnować: {name}?",
    empty: "Nie pilnujesz jeszcze żadnego przełącznika. Dodaj go powyżej.",
    empty_card: "Nie pilnujesz jeszcze żadnego przełącznika. Dodaj go w panelu Power Guard.",
    not_loaded: "Power Guard nie jest skonfigurowany.",
    st_ok: "OK",
    st_problem: "Problem",
    st_retrying: "Włączam…",
    st_paused: "Wstrzymany",
    st_waiting: "Niedostępne",
    s_on: "Wł.",
    s_off: "Wył.",
    s_unavailable: "Niedostępne",
    s_unknown: "Nieznany",
    s_missing: "Brak encji",
    ev_restored: "Włączone ponownie",
    ev_failed: "Nie udało się włączyć",
    ev_off_no_retry: "Wyłączone",
    ev_unavailable: "Niedostępne",
    ev_back_online: "Znów dostępne",
    attempt: "próba",
    summary: "Pilnowane: {n} · z problemem: {p} · incydenty: {i}",
    guard_paused: "Strażnik jest wyłączony – przełączniki nie są pilnowane.",
  },
};

const PG_STYLE = `
  :host { display: block; color: var(--primary-text-color); }
  .wrap { padding: 16px; max-width: 1100px; margin: 0 auto; box-sizing: border-box; }
  .card { background: var(--ha-card-background, var(--card-background-color, #fff));
          border-radius: var(--ha-card-border-radius, 12px);
          border: 1px solid var(--divider-color, #e0e0e0); padding: 16px; margin-bottom: 16px; }
  .bar { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
  .grow { flex: 1 1 auto; }
  .muted { color: var(--secondary-text-color); font-size: 0.9em; }
  .warn { color: var(--warning-color, #ff9800); font-weight: 500; }
  h1 { font-size: 1.6em; font-weight: 400; margin: 0; }
  button { font: inherit; cursor: pointer; border-radius: 8px; padding: 6px 12px;
           border: 1px solid var(--divider-color, #ccc); background: transparent;
           color: var(--primary-text-color); }
  button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
  button.danger { color: var(--error-color, #db4437); }
  button:disabled { opacity: 0.5; cursor: default; }
  select, input[type=search] { font: inherit; padding: 6px 8px; border-radius: 8px;
           border: 1px solid var(--divider-color, #ccc);
           background: var(--card-background-color, #fff); color: var(--primary-text-color); }
  select { min-width: 260px; max-width: 100%; }
  table { width: 100%; border-collapse: collapse; }
  th { text-align: left; font-weight: 500; color: var(--secondary-text-color); font-size: 0.85em;
       padding: 8px 6px; border-bottom: 1px solid var(--divider-color, #e0e0e0); }
  td { padding: 10px 6px; border-bottom: 1px solid var(--divider-color, #eee); vertical-align: middle; }
  tr:last-child td { border-bottom: none; }
  .name { font-weight: 500; }
  .eid { color: var(--secondary-text-color); font-size: 0.8em; }
  .badge { display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px; border-radius: 12px;
           font-size: 0.85em; white-space: nowrap; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
  .b-on { color: var(--success-color, #43a047); background: rgba(67,160,71,0.12); }
  .b-off { color: var(--error-color, #db4437); background: rgba(219,68,55,0.12); }
  .b-grey { color: var(--secondary-text-color); background: rgba(127,127,127,0.12); }
  .b-warn { color: var(--warning-color, #ff9800); background: rgba(255,152,0,0.14); }
  .num { text-align: center; }
  .acts { text-align: right; white-space: nowrap; }
  .acts button { padding: 4px 8px; margin-left: 4px; font-size: 0.85em; }
  .toggle { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; user-select: none; }
  .toggle input { width: 18px; height: 18px; accent-color: var(--primary-color); cursor: pointer; }
  .picker { position: relative; flex: 1 1 320px; }
  .picker input[type=search] { width: 100%; box-sizing: border-box; padding: 10px 12px; font-size: 1em; }
  .suggest { position: absolute; left: 0; right: 0; top: calc(100% + 4px); z-index: 10; max-height: 360px; overflow-y: auto;
             background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, #ccc);
             border-radius: 8px; box-shadow: 0 6px 20px rgba(0,0,0,0.25); display: none; }
  .suggest.open { display: block; }
  .sg { display: flex; align-items: center; gap: 10px; padding: 8px 12px; cursor: pointer;
        border-bottom: 1px solid var(--divider-color, #eee); }
  .sg:last-child { border-bottom: none; }
  .sg:hover, .sg.active { background: rgba(127,127,127,0.12); }
  .sg .meta { color: var(--secondary-text-color); font-size: 0.8em; }
  .sg .tag { font-size: 0.75em; padding: 1px 6px; border-radius: 6px; background: rgba(127,127,127,0.15);
             color: var(--secondary-text-color); white-space: nowrap; }
  .sg-info { padding: 10px 12px; color: var(--secondary-text-color); }
  .empty { text-align: center; padding: 24px; color: var(--secondary-text-color); }
  .err { color: var(--error-color, #db4437); }
  .header { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px;
            background: var(--app-header-background-color, var(--primary-color));
            color: var(--app-header-text-color, #fff); }
  .header .title { font-size: 20px; }
  @media (max-width: 700px) {
    .hide-narrow { display: none; }
    select { min-width: 0; width: 100%; }
    .wrap { padding: 8px; }
    table.full, table.full tbody, table.full tr, table.full td { display: block; width: auto; }
    table.full thead { display: none; }
    table.full tr { display: grid; grid-template-columns: 32px 1fr auto;
      grid-template-areas: "tog name state" "tog status status" "tog last last" "acts acts acts";
      gap: 6px 8px; padding: 12px 0; border-bottom: 1px solid var(--divider-color, #eee); }
    table.full tr:last-child { border-bottom: none; }
    table.full td { padding: 0; border: none; text-align: left; }
    table.full .c-tog { grid-area: tog; }
    table.full .c-name { grid-area: name; }
    table.full .c-state { grid-area: state; }
    table.full .c-status { grid-area: status; display: flex; gap: 8px; align-items: center; }
    table.full .c-inc { display: none; }
    table.full .c-status::after { content: attr(data-inc); color: var(--secondary-text-color); font-size: 0.85em; }
    table.full .c-last { grid-area: last; font-size: 0.9em; }
    table.full .c-acts { grid-area: acts; text-align: left; }
    table.full .c-acts button { margin: 0 6px 0 0; padding: 6px 12px; }
  }
`;

function pgEsc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

class PowerGuardBase extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._error = null;
    this._filter = "";
    this._onlyDevices = true;
    this._pickerOpen = false;
    this._active = 0;
    this.shadowRoot.addEventListener("keydown", (ev) => this._onKey(ev));
    this.shadowRoot.addEventListener("focusin", (ev) => {
      if (ev.target.id === "add-filter") { this._pickerOpen = true; this._renderSuggest(); }
    });
    this.shadowRoot.addEventListener("focusout", (ev) => {
      if (ev.target.id === "add-filter") setTimeout(() => {
        if (this.shadowRoot.activeElement && this.shadowRoot.activeElement.id === "add-filter") return;
        this._pickerOpen = false; this._renderSuggest();
      }, 200);
    });
    this._busy = false;
    this._renderKey = "";
    this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
    this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
    this.shadowRoot.addEventListener("input", (ev) => this._onInput(ev));
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || (!this._unsub && this.isConnected)) this._subscribe();
    this._render();
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    if (this._hass && !this._unsub) this._subscribe();
  }

  disconnectedCallback() {
    if (this._unsub) {
      this._unsub.then((unsub) => unsub()).catch(() => {});
      this._unsub = null;
    }
  }

  _subscribe() {
    if (!this._hass || this._unsub) return;
    this._unsub = this._hass.connection
      .subscribeMessage(
        (data) => {
          this._data = data;
          this._error = null;
          this._render(true);
        },
        { type: "power_guard/subscribe" }
      )
      .catch((err) => {
        this._unsub = null;
        this._error = err && err.code === "not_loaded" ? this._t("not_loaded") : (err && err.message) || String(err);
        this._render(true);
      });
  }

  _t(key, values) {
    const lang = (this._hass && this._hass.language) || "en";
    const table = lang.startsWith("pl") ? PG_TEXT.pl : PG_TEXT.en;
    let text = table[key] ?? PG_TEXT.en[key] ?? key;
    if (values) for (const [k, v] of Object.entries(values)) text = text.replace(`{${k}}`, v);
    return text;
  }

  async _call(type, extra) {
    this._busy = true;
    this._render(true);
    try {
      this._data = await this._hass.callWS({ type, ...extra });
      this._error = null;
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render(true);
    }
  }

  _onClick(ev) {
    const btn = ev.target.closest("[data-action]");
    if (!btn || btn.tagName === "INPUT") return;
    const action = btn.dataset.action;
    const entity_id = btn.dataset.entity;
    if (action === "add") {
      this._add(entity_id);
    } else if (action === "remove") {
      if (confirm(this._t("remove_confirm", { name: btn.dataset.name }))) {
        this._call("power_guard/remove", { entity_id });
      }
    } else if (action === "reset") {
      this._call("power_guard/reset", entity_id ? { entity_id } : {});
    } else if (action === "turn_on") {
      this._call("power_guard/turn_on", { entity_id });
    } else if (action === "settings") {
      history.pushState(null, "", "/config/integrations/integration/power_guard");
      window.dispatchEvent(new CustomEvent("location-changed"));
    } else if (action === "more-info") {
      this.dispatchEvent(
        new CustomEvent("hass-more-info", { detail: { entityId: entity_id }, bubbles: true, composed: true })
      );
    }
  }

  _onChange(ev) {
    const el = ev.target;
    if (el.id === "only-devices") {
      this._onlyDevices = el.checked;
      this._active = 0;
      this._renderSuggest();
      return;
    }
    if (el.dataset.action === "guard") {
      this._call("power_guard/set_enabled", { enabled: el.checked });
    } else if (el.dataset.action === "switch-enabled") {
      this._call("power_guard/set_switch_enabled", { entity_id: el.dataset.entity, enabled: el.checked });
    }
  }

  _onInput(ev) {
    if (ev.target.id === "add-filter") {
      this._filter = ev.target.value;
      this._active = 0;
      this._pickerOpen = true;
      this._renderSuggest();
    }
  }

  _onKey(ev) {
    if (ev.target.id !== "add-filter") return;
    const items = this._matches().items;
    if (ev.key === "ArrowDown") { this._active = Math.min(this._active + 1, items.length - 1); this._renderSuggest(); ev.preventDefault(); }
    else if (ev.key === "ArrowUp") { this._active = Math.max(this._active - 1, 0); this._renderSuggest(); ev.preventDefault(); }
    else if (ev.key === "Enter" && items[this._active]) { this._add(items[this._active].id); ev.preventDefault(); }
    else if (ev.key === "Escape") { this._pickerOpen = false; this._renderSuggest(); }
  }

  async _add(entityId) {
    if (!entityId) return;
    this._refocus = true;
    await this._call("power_guard/add", { entity_id: entityId });
  }

  // ------------------------------------------------------------ helpers

  _stateBadge(entityId) {
    const st = this._hass.states[entityId];
    const state = st ? st.state : "missing";
    const cls = state === "on" ? "b-on" : state === "off" ? "b-off" : "b-grey";
    const key = ["on", "off", "unavailable", "unknown"].includes(state) ? `s_${state}` : "s_missing";
    return `<span class="badge ${cls}"><span class="dot"></span>${pgEsc(this._t(key))}</span>`;
  }

  _statusBadge(sw) {
    const st = this._hass.states[sw.entity_id];
    if (!this._data.enabled || !sw.enabled) return `<span class="badge b-grey">${this._t("st_paused")}</span>`;
    if (sw.retrying) return `<span class="badge b-warn">${this._t("st_retrying")}</span>`;
    if (sw.problem) return `<span class="badge b-off">${this._t("st_problem")}</span>`;
    if (st && st.state === "unavailable") return `<span class="badge b-grey">${this._t("st_waiting")}</span>`;
    return `<span class="badge b-on">${this._t("st_ok")}</span>`;
  }

  _lastEvent(sw) {
    if (!sw.last_event) return `<span class="muted">–</span>`;
    let text = this._t(`ev_${sw.last_event}`);
    if (sw.last_attempts && (sw.last_event === "restored" || sw.last_event === "failed")) {
      text += ` (${this._t("attempt")} ${sw.last_attempts})`;
    }
    let when = "";
    if (sw.last_event_time) {
      const d = new Date(sw.last_event_time);
      when = d.toLocaleString(this._hass.language || undefined, {
        day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit",
      });
    }
    return `${pgEsc(text)}<div class="muted">${pgEsc(when)}</div>`;
  }

  _rows(compact) {
    return this._data.switches
      .map((sw) => {
        const st = this._hass.states[sw.entity_id];
        const canTurnOn = st && st.state === "off";
        const actions = compact
          ? canTurnOn
            ? `<button data-action="turn_on" data-entity="${pgEsc(sw.entity_id)}">${this._t("turn_on")}</button>`
            : ""
          : `<button data-action="turn_on" data-entity="${pgEsc(sw.entity_id)}" ${canTurnOn ? "" : "disabled"}>${this._t("turn_on")}</button>
             <button data-action="reset" data-entity="${pgEsc(sw.entity_id)}">${this._t("reset")}</button>
             <button class="danger" data-action="remove" data-entity="${pgEsc(sw.entity_id)}" data-name="${pgEsc(sw.name)}">${this._t("remove")}</button>`;
        const enabledToggle = compact
          ? ""
          : `<td class="num c-tog"><input type="checkbox" data-action="switch-enabled" data-entity="${pgEsc(sw.entity_id)}" ${sw.enabled ? "checked" : ""} title="${this._t("guard")}"></td>`;
        return `<tr>
          ${enabledToggle}
          <td class="c-name"><div class="name" data-action="more-info" data-entity="${pgEsc(sw.entity_id)}" style="cursor:pointer">${pgEsc(sw.name)}</div>
              ${compact ? "" : `<div class="eid">${pgEsc(sw.entity_id)}</div>`}</td>
          <td class="c-state">${this._stateBadge(sw.entity_id)}</td>
          <td class="c-status" data-inc="${pgEsc(this._t("incidents"))}: ${sw.incidents}">${this._statusBadge(sw)}</td>
          <td class="num c-inc ${compact ? "hide-narrow" : ""}">${sw.incidents}</td>
          <td class="c-last ${compact ? "hide-narrow" : ""}">${this._lastEvent(sw)}</td>
          <td class="acts c-acts">${actions}</td>
        </tr>`;
      })
      .join("");
  }

  _table(compact) {
    if (!this._data.switches.length) {
      return `<div class="empty">${this._t(compact ? "empty_card" : "empty")}</div>`;
    }
    return `<table class="${compact ? "compact" : "full"}">
      <thead><tr>
        ${compact ? "" : `<th class="num">${this._t("guard")}</th>`}
        <th>${this._t("switch")}</th><th>${this._t("state")}</th><th>${this._t("status")}</th>
        <th class="num ${compact ? "hide-narrow" : ""}">${this._t("incidents")}</th>
        <th class="${compact ? "hide-narrow" : ""}">${this._t("last_event")}</th><th></th>
      </tr></thead>
      <tbody>${this._rows(compact)}</tbody></table>`;
  }

  _summary() {
    const n = this._data.switches.length;
    const p = this._data.switches.filter((s) => s.problem).length;
    const i = this._data.switches.reduce((sum, s) => sum + s.incidents, 0);
    return this._t("summary", { n, p, i });
  }

  _candidates() {
    const guarded = new Set(this._data.switches.map((s) => s.entity_id));
    const reg = this._hass.entities || {};
    const devices = this._hass.devices || {};
    const areas = this._hass.areas || {};
    const DEVICE_PLATFORMS = ["mqtt", "zha", "zwave_js", "deconz", "tasmota", "shelly", "esphome", "tuya", "tplink"];
    return Object.values(this._hass.states)
      .filter((s) => s.entity_id.startsWith("switch.") && !guarded.has(s.entity_id))
      .filter((s) => !s.entity_id.startsWith("switch.power_guard"))
      .map((s) => {
        const e = reg[s.entity_id] || {};
        const dev = e.device_id ? devices[e.device_id] : undefined;
        const areaId = e.area_id || (dev && dev.area_id);
        return {
          id: s.entity_id,
          name: s.attributes.friendly_name || s.entity_id,
          area: areaId && areas[areaId] ? areas[areaId].name : "",
          platform: e.platform || "",
          device: !e.entity_category && DEVICE_PLATFORMS.includes(e.platform || ""),
          state: s.state,
        };
      })
      .filter((c) => c.platform !== "power_guard")
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  _matches() {
    if (!this._data || !this._hass) return { items: [], total: 0 };
    const words = this._filter.toLowerCase().split(/\s+/).filter(Boolean);
    const all = this._candidates()
      .filter((c) => !this._onlyDevices || c.device)
      .filter((c) => {
        const hay = `${c.name} ${c.id} ${c.area} ${c.platform}`.toLowerCase();
        return words.every((w) => hay.includes(w));
      });
    return { items: all.slice(0, 40), total: all.length };
  }

  _renderSuggest() {
    const box = this.shadowRoot.querySelector("#suggest");
    if (!box) return;
    if (!this._pickerOpen) { box.classList.remove("open"); return; }
    const { items, total } = this._matches();
    if (this._active >= items.length) this._active = Math.max(items.length - 1, 0);
    let html = items
      .map((c, i) => `<div class="sg ${i === this._active ? "active" : ""}" data-action="add" data-entity="${pgEsc(c.id)}">
          <div class="grow"><div class="name">${pgEsc(c.name)}</div>
            <div class="meta">${pgEsc(c.id)}${c.area ? " · " + pgEsc(c.area) : ""}</div></div>
          ${c.platform ? `<span class="tag">${pgEsc(c.platform)}</span>` : ""}
          ${this._stateBadge(c.id)}
          <button class="primary" tabindex="-1">${this._t("add")}</button>
        </div>`)
      .join("");
    if (!items.length) html = `<div class="sg-info">${this._t("no_match")}</div>`;
    else if (total > items.length) html += `<div class="sg-info">${this._t("more", { n: total - items.length })}</div>`;
    box.innerHTML = html;
    box.classList.add("open");
    const active = box.querySelector(".sg.active");
    if (active) active.scrollIntoView({ block: "nearest" });
  }

  /** Re-render only when something visible changed (keeps focus in inputs). */
  _shouldRender(force) {
    if (!this._hass) return false;
    const states = this._data
      ? this._data.switches.map((s) => {
          const st = this._hass.states[s.entity_id];
          return `${s.entity_id}:${st ? st.state : "-"}:${st ? st.attributes.friendly_name : ""}`;
        })
      : [];
    const key = JSON.stringify([this._data, this._error, this._busy, states, this._hass.language, this._candidateKey()]);
    if (!force && key === this._renderKey) return false;
    this._renderKey = key;
    return true;
  }

  _candidateKey() {
    return "";
  }
}

// ---------------------------------------------------------------- panel

class PowerGuardPanel extends PowerGuardBase {
  set narrow(value) {
    this._narrow = value;
    const btn = this.shadowRoot.querySelector("ha-menu-button");
    if (btn) btn.narrow = value;
  }

  set panel(value) {
    this._panel = value;
  }

  _candidateKey() {
    if (!this._hass) return "";
    return Object.keys(this._hass.states).filter((e) => e.startsWith("switch.")).length;
  }

  _render(force) {
    if (!this._shouldRender(force)) return;
    const d = this._data;
    let body;
    if (this._error && !d) {
      body = `<div class="card err">${pgEsc(this._error)}</div>`;
    } else if (!d) {
      body = `<div class="card muted">…</div>`;
    } else {
      body = `
        <div class="card">
          <div class="bar">
            <label class="toggle"><input type="checkbox" data-action="guard" ${d.enabled ? "checked" : ""} ${this._busy ? "disabled" : ""}>
              <b>${this._t("guard")}:</b> ${this._t(d.enabled ? "on" : "off")}</label>
            <span class="grow muted">${pgEsc(this._summary())}</span>
            <button data-action="reset">${this._t("reset_all")}</button>
            <button data-action="settings">${this._t("settings")}</button>
          </div>
          ${d.enabled ? "" : `<div class="warn" style="margin-top:8px">${this._t("guard_paused")}</div>`}
        </div>
        <div class="card">
          <div class="bar" style="margin-bottom:12px">
            <div class="picker">
              <input id="add-filter" type="search" autocomplete="off" placeholder="${pgEsc(this._t("search"))}" value="${pgEsc(this._filter)}">
              <div id="suggest" class="suggest"></div>
            </div>
            <label class="toggle muted"><input id="only-devices" type="checkbox" ${this._onlyDevices ? "checked" : ""}>${this._t("only_devices")}</label>
          </div>
          ${this._error ? `<div class="err" style="margin-bottom:8px">${pgEsc(this._error)}</div>` : ""}
          ${this._table(false)}
        </div>`;
    }
    this.shadowRoot.innerHTML = `
      <style>${PG_STYLE}</style>
      <div class="header">
        <ha-menu-button></ha-menu-button>
        <div class="title">Power Guard</div>
        <div class="grow"></div>
        <span style="opacity:.7;font-size:12px">v${PG_VERSION}</span>
      </div>
      <div class="wrap">${body}</div>`;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) {
      menu.hass = this._hass;
      menu.narrow = this._narrow;
    }
    if (this._refocus || this._pickerOpen) {
      const input = this.shadowRoot.querySelector("#add-filter");
      if (input) {
        input.focus();
        input.setSelectionRange(input.value.length, input.value.length);
      }
      this._refocus = false;
    }
    this._renderSuggest();
  }
}

// ----------------------------------------------------------------- card

class PowerGuardCard extends PowerGuardBase {
  setConfig(config) {
    this._config = { title: "Power Guard", show_ok: true, ...config };
    this._renderKey = "";
    if (this._hass) this._render(true);
  }

  static getStubConfig() {
    return { title: "Power Guard" };
  }

  getCardSize() {
    return 2 + (this._data ? this._data.switches.length : 2);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _render(force) {
    if (!this._config || !this._shouldRender(force)) return;
    const d = this._data;
    let body;
    if (this._error && !d) body = `<div class="err">${pgEsc(this._error)}</div>`;
    else if (!d) body = `<div class="muted">…</div>`;
    else {
      const filtered = this._config.show_ok ? d : { ...d, switches: d.switches.filter((s) => s.problem || s.retrying) };
      const saved = this._data;
      this._data = filtered;
      body = `
        <div class="bar" style="margin-bottom:8px">
          <span class="badge ${d.enabled ? "b-on" : "b-grey"}">${this._t("guard")}: ${this._t(d.enabled ? "on" : "off")}</span>
          <span class="grow muted">${pgEsc(this._summary())}</span>
        </div>
        ${this._error ? `<div class="err">${pgEsc(this._error)}</div>` : ""}
        ${this._table(true)}`;
      this._data = saved;
    }
    const title = this._config.title ? `<div style="font-size:1.2em;font-weight:500;margin-bottom:8px">${pgEsc(this._config.title)}</div>` : "";
    this.shadowRoot.innerHTML = `
      <style>${PG_STYLE} .card{margin:0;border:none}</style>
      <ha-card><div class="card">${title}${body}</div></ha-card>`;
  }
}

if (!customElements.get("power-guard-panel")) customElements.define("power-guard-panel", PowerGuardPanel);
if (!customElements.get("power-guard-card")) customElements.define("power-guard-card", PowerGuardCard);

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "power-guard-card")) {
  window.customCards.push({
    type: "power-guard-card",
    name: "Power Guard",
    description: "Status of switches guarded by Power Guard",
    preview: true,
  });
}

console.info(`%c POWER-GUARD %c ${PG_VERSION} `, "background:#1976d2;color:#fff", "background:#ffd54f;color:#000");
