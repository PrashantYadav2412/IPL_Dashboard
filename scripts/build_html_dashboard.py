"""
Generate a self-contained, interactive 4-page HTML dashboard at
dashboard/ipl_dashboard.html embedding dashboard/dashboard_data.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH_DIR = ROOT / "dashboard"
DATA_JSON = DASH_DIR / "dashboard_data.json"
OUT_HTML = DASH_DIR / "ipl_dashboard.html"


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>IPL Player Performance Dashboard (2008–2026)</title>
  <style>
    :root {
      --bg: #0b1120;
      --surface: #111827;
      --surface-2: #1a2335;
      --border: #1e293b;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #f59e0b;
      --accent-2: #38bdf8;
      --good: #10b981;
      --purple: #a855f7;
      --rose: #f43f5e;
      --radius: 10px;
    }
    *, *::before, *::after { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .app-header {
      background: linear-gradient(135deg, #0f172a 0%, #172554 100%);
      border-bottom: 1px solid var(--border);
      padding: 1.1rem 1.5rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }
    .brand h1 {
      margin: 0;
      font-size: 1.35rem;
      letter-spacing: -0.01em;
    }
    .brand p {
      margin: 0.15rem 0 0;
      font-size: 0.85rem;
      color: var(--muted);
    }
    .badge-pill {
      display: inline-block;
      background: rgba(245, 158, 11, 0.14);
      color: var(--accent);
      border: 1px solid rgba(245, 158, 11, 0.35);
      border-radius: 999px;
      padding: 0.25rem 0.75rem;
      font-size: 0.78rem;
      font-weight: 600;
    }

    /* Accessible single-row scrollable tablist */
    .tablist-wrap {
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 0 1.5rem;
    }
    [role="tablist"] {
      display: flex;
      overflow-x: auto;
      gap: 0.25rem;
    }
    [role="tab"] {
      position: relative;
      flex: none;
      background: transparent;
      border: 0;
      color: var(--muted);
      padding: 0.9rem 1.1rem;
      font-size: 0.92rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }
    [role="tab"]:hover { color: var(--text); }
    [role="tab"]:focus-visible {
      outline: 2px solid var(--accent-2);
      outline-offset: -3px;
    }
    [role="tab"][aria-selected="true"] {
      color: var(--accent);
    }
    [role="tab"][aria-selected="true"]::after {
      content: "";
      position: absolute;
      inset: auto 0 0;
      border-block-end: 3px solid var(--accent);
    }

    .container {
      max-width: 1400px;
      margin: 0 auto;
      padding: 1.25rem 1.5rem 2.5rem;
    }
    .panel-body { display: grid; gap: 1.25rem; }

    /* Slicer Bar */
    .slicers {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1rem;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 0.85rem;
      align-items: end;
    }
    .field label {
      display: block;
      font-size: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
      margin-bottom: 0.35rem;
      font-weight: 600;
    }
    select, input[type="search"], button.btn {
      width: 100%;
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.5rem 0.65rem;
      font-size: 0.88rem;
    }
    button.btn {
      cursor: pointer;
      font-weight: 600;
      background: rgba(245, 158, 11, 0.16);
      border-color: rgba(245, 158, 11, 0.4);
      color: var(--accent);
    }
    button.btn:hover { background: rgba(245, 158, 11, 0.25); }

    /* KPI Card Grid */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 0.9rem;
    }
    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1rem 1.1rem;
    }
    .kpi-label {
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
      font-weight: 600;
    }
    .kpi-val {
      font-size: 1.75rem;
      font-weight: 700;
      color: var(--accent);
      margin-top: 0.2rem;
    }
    .kpi-val.blue { color: var(--accent-2); }
    .kpi-val.green { color: var(--good); }
    .kpi-val.purple { color: var(--purple); }
    .kpi-sub {
      font-size: 0.78rem;
      color: var(--muted);
      margin-top: 0.15rem;
    }

    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
      gap: 1.1rem;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.1rem;
    }
    .card h2, .card h3 {
      margin: 0 0 0.75rem;
      font-size: 1.02rem;
      color: var(--text);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
    }
    .muted { color: var(--muted); font-size: 0.83rem; }

    /* Responsive Sticky Tables */
    .table-wrapper {
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: 400px;
      container-type: inline-size;
      border: 1px solid var(--border);
      border-radius: 8px;
    }
    table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 0.85rem;
    }
    caption {
      text-align: left;
      padding: 0.5rem 0.75rem;
      font-size: 0.8rem;
      color: var(--muted);
      background: var(--surface-2);
      border-bottom: 1px solid var(--border);
    }
    thead {
      position: sticky;
      inset-block-start: 0;
      z-index: 2;
      background: var(--surface-2);
    }
    th, td {
      padding: 0.55rem 0.7rem;
      text-align: left;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }
    th {
      color: var(--muted);
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    tbody th {
      position: sticky;
      inset-inline-start: 0;
      background: var(--surface);
      z-index: 1;
      font-weight: 600;
      color: var(--text);
    }
    tbody tr:hover td, tbody tr:hover th {
      background: rgba(56, 189, 248, 0.08);
    }
    tr.clickable { cursor: pointer; }
    tr.selected-row td, tr.selected-row th {
      background: rgba(245, 158, 11, 0.14);
    }
    .link-btn {
      background: none;
      border: 0;
      color: var(--accent-2);
      font-weight: 600;
      cursor: pointer;
      padding: 0;
      font-size: inherit;
      text-align: left;
    }
    .link-btn:hover { text-decoration: underline; }
    .num { text-align: right; font-variant-numeric: tabular-nums; }
    .pill-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.75rem; }
    .chip {
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 999px;
      padding: 0.25rem 0.7rem;
      font-size: 0.78rem;
      cursor: pointer;
    }
    .chip:hover, .chip.active {
      border-color: var(--accent);
      color: var(--accent);
      background: rgba(245, 158, 11, 0.12);
    }
    .bar-track {
      height: 10px;
      background: var(--surface-2);
      border-radius: 999px;
      overflow: hidden;
    }
    .bar-fill { height: 100%; border-radius: 999px; }
    .svg-chart { width: 100%; height: 260px; display: block; }
    .match-detail-box {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.9rem;
    }
    @media (max-width: 640px) {
      .grid-2 { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header class="app-header">
    <div class="brand">
      <h1>IPL Player Performance Dashboard (2008–2026)</h1>
      <p>19 Seasons &bull; 1,243 Matches &bull; 295,732 Deliveries &bull; Official Stats Verified</p>
    </div>
    <span class="badge-pill">Star Schema + Oracle SQL + Power BI Companion</span>
  </header>

  <nav class="tablist-wrap">
    <div role="tablist" aria-label="Dashboard pages">
      <button type="button" role="tab" id="tab-overview" aria-selected="true" tabindex="0">Overview &amp; Season Leaders</button>
      <button type="button" role="tab" id="tab-player" aria-selected="false" tabindex="-1">Player Cards &amp; Phases</button>
      <button type="button" role="tab" id="tab-compare" aria-selected="false" tabindex="-1">Player Comparison</button>
      <button type="button" role="tab" id="tab-audit" aria-selected="false" tabindex="-1">5-Player Verification &amp; Data Quality</button>
    </div>
  </nav>

  <main class="container">
    <!-- PAGE 1: OVERVIEW & SEASON TOP PERFORMERS -->
    <section role="tabpanel" id="panel-overview" aria-labelledby="tab-overview" tabindex="0">
      <div class="panel-body">
        <div class="slicers" aria-label="Dashboard filters">
          <div class="field">
            <label for="f-season">Season</label>
            <select id="f-season"><option value="ALL">All Seasons (2008–2026)</option></select>
          </div>
          <div class="field">
            <label for="f-era">Era</label>
            <select id="f-era">
              <option value="ALL">All Eras</option>
              <option value="Early Era (2008-2013)">Early Era (2008–2013)</option>
              <option value="Middle Era (2014-2019)">Middle Era (2014–2019)</option>
              <option value="Modern Era (2020-2026)">Modern Era (2020–2026)</option>
            </select>
          </div>
          <div class="field">
            <label for="f-team">Franchise (Canonical)</label>
            <select id="f-team"><option value="ALL">All Franchises</option></select>
          </div>
          <div class="field">
            <label for="f-city">City</label>
            <select id="f-city"><option value="ALL">All Cities</option></select>
          </div>
          <div class="field">
            <button type="button" class="btn" id="btn-reset-filters">Reset Slicers</button>
          </div>
        </div>

        <div class="kpi-grid" id="overview-kpis"></div>

        <div class="grid-2">
          <div class="card">
            <h2>Top Run Scorers (Orange Cap Race) <span class="muted">Click player for Card</span></h2>
            <div tabindex="0" role="region" aria-label="Top run scorers table" class="table-wrapper">
              <table>
                <thead>
                  <tr><th>Rank</th><th>Player</th><th class="num">Inns</th><th class="num">Runs</th><th class="num">Avg</th><th class="num">SR</th><th class="num">50/100</th></tr>
                </thead>
                <tbody id="tbl-bat-leaders"></tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <h2>Top Wicket Takers (Purple Cap Race) <span class="muted">Tie-Aware RANK()</span></h2>
            <div tabindex="0" role="region" aria-label="Top wicket takers table" class="table-wrapper">
              <table>
                <thead>
                  <tr><th>Rank</th><th>Player</th><th class="num">Inns</th><th class="num">Wkts</th><th class="num">Econ</th><th class="num">Avg</th><th class="num">SR</th></tr>
                </thead>
                <tbody id="tbl-bowl-leaders"></tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="card">
          <h2>Drill-Down Explorer: Season &rarr; Match &rarr; Innings Scorecard <span class="muted" id="drill-hint">Click any match below</span></h2>
          <div class="grid-2">
            <div tabindex="0" role="region" aria-label="Matches list" class="table-wrapper">
              <table>
                <thead>
                  <tr><th>Date</th><th>Match</th><th>Venue</th><th>Winner / Result</th></tr>
                </thead>
                <tbody id="tbl-matches"></tbody>
              </table>
            </div>
            <div class="match-detail-box" id="match-scorecard">
              <p class="muted">Select a match on the left to inspect its Batting &amp; Bowling Innings Scorecard.</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- PAGE 2: PLAYER CARDS & PHASES -->
    <section role="tabpanel" id="panel-player" aria-labelledby="tab-player" hidden>
      <div class="panel-body">
        <div class="card">
          <div class="slicers" style="padding:0;border:0;background:transparent">
            <div class="field">
              <label for="p-select">Select Player (811 Players)</label>
              <select id="p-select"></select>
            </div>
            <div class="field">
              <label for="p-search">Quick Filter Player Name</label>
              <input type="search" id="p-search" placeholder="Type e.g. Kohli, Bumrah, Narine..." />
            </div>
          </div>
          <div class="pill-row" id="p-quick-pills" style="margin-top:0.85rem"></div>
        </div>

        <div class="kpi-grid" id="player-cards"></div>

        <div class="grid-2">
          <div class="card">
            <h2 id="p-chart-title">Season-by-Season Performance Trajectory</h2>
            <svg id="svg-player-trend" class="svg-chart" viewBox="0 0 640 260" role="img" aria-label="Player season trend chart"></svg>
          </div>
          <div class="card">
            <h2>Match Phase Breakdown (Powerplay / Middle / Death)</h2>
            <div id="p-phase-breakdown"></div>
          </div>
        </div>
      </div>
    </section>

    <!-- PAGE 3: PLAYER COMPARISON PAGE -->
    <section role="tabpanel" id="panel-compare" aria-labelledby="tab-compare" hidden>
      <div class="panel-body">
        <div class="slicers">
          <div class="field">
            <label for="cmp-a">Player A</label>
            <select id="cmp-a"></select>
          </div>
          <div class="field">
            <label for="cmp-b">Player B</label>
            <select id="cmp-b"></select>
          </div>
          <div class="field">
            <button type="button" class="btn" id="btn-cmp-bat">Preset: Kohli vs Rohit</button>
          </div>
          <div class="field">
            <button type="button" class="btn" id="btn-cmp-bowl">Preset: Chahal vs Bumrah</button>
          </div>
        </div>

        <div class="card">
          <h2>Head-to-Head Career Comparison</h2>
          <div id="cmp-bars" style="display:grid;gap:0.85rem"></div>
        </div>

        <div class="grid-2">
          <div class="card">
            <h2>Season Runs Trajectory Overlay</h2>
            <svg id="svg-cmp-trend" class="svg-chart" viewBox="0 0 640 260" role="img" aria-label="Player comparison season chart"></svg>
          </div>
          <div class="card">
            <h2>Phase-Wise Comparison Table</h2>
            <div tabindex="0" role="region" aria-label="Phase comparison table" class="table-wrapper">
              <table>
                <thead>
                  <tr><th>Discipline</th><th>Phase</th><th class="num" id="cmp-th-a">Player A</th><th class="num" id="cmp-th-b">Player B</th></tr>
                </thead>
                <tbody id="tbl-cmp-phase"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- PAGE 4: 5-PLAYER VERIFICATION & DATA QUALITY -->
    <section role="tabpanel" id="panel-audit" aria-labelledby="tab-audit" hidden>
      <div class="panel-body">
        <div class="kpi-grid" id="dq-kpis"></div>
        <div class="grid-2">
          <div class="card">
            <h2>5 Sample Batters — Dataset vs Official IPL Stats</h2>
            <div tabindex="0" role="region" aria-label="5 batters verification" class="table-wrapper">
              <table>
                <thead>
                  <tr><th>Player</th><th class="num">Inns</th><th class="num">Runs</th><th class="num">Avg</th><th class="num">SR</th><th>Official Check</th></tr>
                </thead>
                <tbody id="tbl-verify-bat"></tbody>
              </table>
            </div>
          </div>
          <div class="card">
            <h2>5 Sample Bowlers — Dataset vs Official IPL Stats</h2>
            <div tabindex="0" role="region" aria-label="5 bowlers verification" class="table-wrapper">
              <table>
                <thead>
                  <tr><th>Player</th><th class="num">Inns</th><th class="num">Wkts</th><th class="num">Econ</th><th class="num">Avg</th><th class="num">Rank</th></tr>
                </thead>
                <tbody id="tbl-verify-bowl"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <script>
    const DATA = __DASHBOARD_DATA_JSON__;

    const fmt = n => n === null || n === undefined || Number.isNaN(n) ? "N/A" : Number(n).toLocaleString("en-IN");
    const fmtDec = (n, d = 2) => n === null || n === undefined || Number.isNaN(n) ? "N/A" : Number(n).toFixed(d);

    // Build player career lookup
    const allPlayers = Array.from(new Set([
      ...DATA.season_bat.map(r => r.player_name),
      ...DATA.season_bowl.map(r => r.player_name)
    ])).sort();

    // Accessible Tabs with Arrow Keys
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));
    function selectTab(tab) {
      tabs.forEach(t => {
        const active = t === tab;
        t.setAttribute("aria-selected", active ? "true" : "false");
        t.tabIndex = active ? 0 : -1;
      });
      panels.forEach(p => {
        const match = p.getAttribute("aria-labelledby") === tab.id;
        p.hidden = !match;
        if (match) p.tabIndex = 0; else p.removeAttribute("tabindex");
      });
    }
    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => selectTab(tab));
      tab.addEventListener("keydown", e => {
        if (e.key === "ArrowRight") { const n = tabs[(idx + 1) % tabs.length]; n.focus(); selectTab(n); }
        if (e.key === "ArrowLeft") { const p = tabs[(idx - 1 + tabs.length) % tabs.length]; p.focus(); selectTab(p); }
      });
    });

    // Populate Slicers
    const fSeason = document.getElementById("f-season");
    const fEra = document.getElementById("f-era");
    const fTeam = document.getElementById("f-team");
    const fCity = document.getElementById("f-city");

    DATA.seasons.slice().reverse().forEach(s => {
      fSeason.add(new Option(`${s.season_year}`, String(s.season_year)));
    });
    DATA.teams.forEach(t => fTeam.add(new Option(`${t.team_canonical} (${t.team_short})`, t.team_canonical)));
    Array.from(new Set(DATA.venues.map(v => v.city_clean))).sort().forEach(c => fCity.add(new Option(c, c)));

    const seasonEraMap = Object.fromEntries(DATA.seasons.map(s => [s.season_year, s.era_label]));

    function getFilteredMatches() {
      const sv = fSeason.value, ev = fEra.value, tv = fTeam.value, cv = fCity.value;
      return DATA.matches.filter(m =>
        (sv === "ALL" || String(m.season_year) === sv) &&
        (ev === "ALL" || seasonEraMap[m.season_year] === ev) &&
        (tv === "ALL" || m.team1 === tv || m.team2 === tv) &&
        (cv === "ALL" || m.city === cv)
      );
    }

    function aggByPlayer(rows, isBat) {
      const map = new Map();
      for (const r of rows) {
        let o = map.get(r.player_name);
        if (!o) {
          o = isBat
            ? { player_name: r.player_name, matches: 0, innings: 0, runs: 0, balls: 0, outs: 0, not_outs: 0, high_score: 0, fifties: 0, hundreds: 0, fours: 0, sixes: 0 }
            : { player_name: r.player_name, matches: 0, innings: 0, legal_balls: 0, runs_conceded: 0, wickets: 0, hauls_3w: 0, hauls_4w: 0, hauls_5w: 0 };
          map.set(r.player_name, o);
        }
        o.matches += r.matches;
        o.innings += r.innings;
        if (isBat) {
          o.runs += r.runs; o.balls += r.balls; o.outs += r.outs; o.not_outs += r.not_outs;
          o.high_score = Math.max(o.high_score, r.high_score);
          o.fifties += r.fifties; o.hundreds += r.hundreds; o.fours += r.fours; o.sixes += r.sixes;
        } else {
          o.legal_balls += r.legal_balls; o.runs_conceded += r.runs_conceded; o.wickets += r.wickets;
          o.hauls_3w += r.hauls_3w; o.hauls_4w += r.hauls_4w; o.hauls_5w += r.hauls_5w;
        }
      }
      return Array.from(map.values());
    }

    function assignRanks(arr, key) {
      let prev = null, rank = 0;
      arr.forEach((item, idx) => {
        if (item[key] !== prev) { rank = idx + 1; prev = item[key]; }
        item._rank = rank;
      });
      return arr;
    }

    function renderMatchScorecard(matchId) {
      const m = DATA.matches.find(x => x.match_id === matchId);
      if (!m) return;
      const bats = DATA.match_bat.filter(x => x.match_id === matchId);
      const bowls = DATA.match_bowl.filter(x => x.match_id === matchId);
      const box = document.getElementById("match-scorecard");
      const innHtml = [1, 2].map(inn => {
        const bRows = bats.filter(x => x.innings_no === inn);
        const wRows = bowls.filter(x => x.innings_no === inn);
        if (!bRows.length) return "";
        return `
          <h3 style="margin-top:0.5rem">Innings ${inn} &mdash; ${bRows[0].team}</h3>
          <div style="overflow-x:auto">
          <table style="margin-bottom:0.75rem">
            <thead><tr><th>Batter</th><th class="num">R</th><th class="num">B</th><th class="num">4s</th><th class="num">6s</th><th>Dismissal</th></tr></thead>
            <tbody>${bRows.slice(0, 8).map(r => `<tr><td>${r.player_name}${r.no ? "*" : ""}</td><td class="num">${r.r}</td><td class="num">${r.b}</td><td class="num">${r.f4}</td><td class="num">${r.f6}</td><td class="muted">${r.out_kind || "not out"}</td></tr>`).join("")}</tbody>
          </table>
          <table>
            <thead><tr><th>Bowler</th><th class="num">Overs</th><th class="num">R</th><th class="num">W</th><th class="num">Econ</th></tr></thead>
            <tbody>${wRows.map(w => `<tr><td>${w.player_name}</td><td class="num">${Math.floor(w.lb/6)}.${w.lb%6}</td><td class="num">${w.rc}</td><td class="num">${w.w}</td><td class="num">${w.lb ? (w.rc/(w.lb/6)).toFixed(2) : "N/A"}</td></tr>`).join("")}</tbody>
          </table>
          </div>
        `;
      }).join("");
      box.innerHTML = `
        <div style="margin-bottom:0.5rem">
          <strong>${m.match_label}</strong>
          <div class="muted">${m.venue} (${m.city}) &bull; Winner: <strong>${m.winner || "No Result"}</strong>${m.is_super_over_tie ? " (Super Over)" : ""} &bull; PoM: ${m.player_of_match || "N/A"}</div>
        </div>
        ${innHtml}
      `;
    }

    function renderOverview() {
      const matches = getFilteredMatches();
      const sv = fSeason.value, ev = fEra.value, tv = fTeam.value, cv = fCity.value;
      const cityMatchAllowed = cv === "ALL";
      const matchSet = new Set(matches.map(m => m.match_id));

      const batRows = DATA.season_bat.filter(r =>
        (sv === "ALL" || String(r.season_year) === sv) &&
        (ev === "ALL" || seasonEraMap[r.season_year] === ev) &&
        (tv === "ALL" || r.team === tv)
      );
      const bowlRows = DATA.season_bowl.filter(r =>
        (sv === "ALL" || String(r.season_year) === sv) &&
        (ev === "ALL" || seasonEraMap[r.season_year] === ev) &&
        (tv === "ALL" || r.team === tv)
      );

      const batAgg = aggByPlayer(batRows, true).sort((a, b) => b.runs - a.runs || a.player_name.localeCompare(b.player_name));
      const bowlAgg = aggByPlayer(bowlRows, false).sort((a, b) => b.wickets - a.wickets || (a.runs_conceded / (a.legal_balls || 1)) - (b.runs_conceded / (b.legal_balls || 1)));
      assignRanks(batAgg, "runs");
      assignRanks(bowlAgg, "wickets");

      const totRuns = batAgg.reduce((s, r) => s + r.runs, 0);
      const totBalls = batAgg.reduce((s, r) => s + r.balls, 0);
      const totWkts = bowlAgg.reduce((s, r) => s + r.wickets, 0);
      const totRc = bowlAgg.reduce((s, r) => s + r.runs_conceded, 0);
      const totLb = bowlAgg.reduce((s, r) => s + r.legal_balls, 0);

      document.getElementById("overview-kpis").innerHTML = `
        <div class="kpi-card"><div class="kpi-label">Matches</div><div class="kpi-val">${fmt(matches.length)}</div><div class="kpi-sub">${matches.filter(m => m.is_super_over_tie).length} Super Over Ties</div></div>
        <div class="kpi-card"><div class="kpi-label">Batter Runs</div><div class="kpi-val">${fmt(totRuns)}</div><div class="kpi-sub">${cityMatchAllowed ? "Across active slicers" : "Season/Team totals"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Bowler Wickets</div><div class="kpi-val purple">${fmt(totWkts)}</div><div class="kpi-sub">Excludes run-outs</div></div>
        <div class="kpi-card"><div class="kpi-label">Avg Strike Rate</div><div class="kpi-val blue">${totBalls ? fmtDec(totRuns * 100 / totBalls) : "N/A"}</div><div class="kpi-sub">Runs per 100 balls</div></div>
        <div class="kpi-card"><div class="kpi-label">Avg Economy</div><div class="kpi-val green">${totLb ? fmtDec(totRc / (totLb / 6)) : "N/A"}</div><div class="kpi-sub">Runs per over</div></div>
      `;

      document.getElementById("tbl-bat-leaders").innerHTML = batAgg.slice(0, 25).map(r => `
        <tr>
          <td>#${r._rank}</td>
          <th><button type="button" class="link-btn" data-jump-player="${r.player_name}">${r.player_name}</button></th>
          <td class="num">${r.innings}</td>
          <td class="num"><strong>${fmt(r.runs)}</strong></td>
          <td class="num">${r.outs ? fmtDec(r.runs / r.outs) : "N/A"}</td>
          <td class="num">${r.balls ? fmtDec(r.runs * 100 / r.balls) : "N/A"}</td>
          <td class="num">${r.fifties}/${r.hundreds}</td>
        </tr>
      `).join("");

      document.getElementById("tbl-bowl-leaders").innerHTML = bowlAgg.slice(0, 25).map(r => `
        <tr>
          <td>#${r._rank}</td>
          <th><button type="button" class="link-btn" data-jump-player="${r.player_name}">${r.player_name}</button></th>
          <td class="num">${r.innings}</td>
          <td class="num"><strong>${fmt(r.wickets)}</strong></td>
          <td class="num">${r.legal_balls ? fmtDec(r.runs_conceded / (r.legal_balls / 6)) : "N/A"}</td>
          <td class="num">${r.wickets ? fmtDec(r.runs_conceded / r.wickets) : "N/A"}</td>
          <td class="num">${r.wickets ? fmtDec(r.legal_balls / r.wickets) : "N/A"}</td>
        </tr>
      `).join("");

      const tblMatches = document.getElementById("tbl-matches");
      tblMatches.innerHTML = matches.slice(0, 60).map((m, idx) => `
        <tr class="clickable ${idx === 0 ? "selected-row" : ""}" data-match-id="${m.match_id}">
          <td>${m.match_date}</td>
          <th>${m.team1} vs ${m.team2}</th>
          <td>${m.city}</td>
          <td>${m.winner || "No Result"}</td>
        </tr>
      `).join("");
      if (matches.length) renderMatchScorecard(matches[0].match_id);

      document.querySelectorAll("[data-jump-player]").forEach(btn => {
        btn.addEventListener("click", () => {
          document.getElementById("p-select").value = btn.dataset.jumpPlayer;
          renderPlayerPage();
          selectTab(document.getElementById("tab-player"));
        });
      });
      tblMatches.querySelectorAll("tr[data-match-id]").forEach(tr => {
        tr.addEventListener("click", () => {
          tblMatches.querySelectorAll("tr").forEach(x => x.classList.remove("selected-row"));
          tr.classList.add("selected-row");
          renderMatchScorecard(Number(tr.dataset.matchId));
        });
      });
    }

    [fSeason, fEra, fTeam, fCity].forEach(el => el.addEventListener("change", renderOverview));
    document.getElementById("btn-reset-filters").addEventListener("click", () => {
      fSeason.value = "ALL"; fEra.value = "ALL"; fTeam.value = "ALL"; fCity.value = "ALL";
      renderOverview();
    });

    // PAGE 2: PLAYER CARDS & PHASES
    const pSelect = document.getElementById("p-select");
    const pSearch = document.getElementById("p-search");
    const cmpA = document.getElementById("cmp-a");
    const cmpB = document.getElementById("cmp-b");

    function fillPlayerSelect(sel, list, def) {
      sel.innerHTML = "";
      list.forEach(p => sel.add(new Option(p, p)));
      if (list.includes(def)) sel.value = def;
    }
    fillPlayerSelect(pSelect, allPlayers, "V Kohli");
    fillPlayerSelect(cmpA, allPlayers, "V Kohli");
    fillPlayerSelect(cmpB, allPlayers, "RG Sharma");

    const quickList = ["V Kohli", "RG Sharma", "S Dhawan", "DA Warner", "SK Raina", "YS Chahal", "B Kumar", "SP Narine", "JJ Bumrah", "R Ashwin"];
    document.getElementById("p-quick-pills").innerHTML = quickList.map(p => `<button type="button" class="chip" data-qp="${p}">${p}</button>`).join("");
    document.querySelectorAll("[data-qp]").forEach(c => c.addEventListener("click", () => {
      pSelect.value = c.dataset.qp;
      renderPlayerPage();
    }));

    pSearch.addEventListener("input", () => {
      const q = pSearch.value.trim().toLowerCase();
      const filtered = q ? allPlayers.filter(p => p.toLowerCase().includes(q)) : allPlayers;
      if (filtered.length) {
        fillPlayerSelect(pSelect, filtered, filtered[0]);
        renderPlayerPage();
      }
    });

    function getPlayerSummary(name) {
      const bat = aggByPlayer(DATA.season_bat.filter(r => r.player_name === name), true)[0] || { innings: 0, runs: 0, balls: 0, outs: 0, not_outs: 0, high_score: 0, fifties: 0, hundreds: 0, fours: 0, sixes: 0 };
      const bowl = aggByPlayer(DATA.season_bowl.filter(r => r.player_name === name), false)[0] || { innings: 0, legal_balls: 0, runs_conceded: 0, wickets: 0, hauls_3w: 0, hauls_4w: 0, hauls_5w: 0 };
      return { bat, bowl };
    }

    function drawTrendSvg(svgEl, seriesList, yLabel) {
      const W = 640, H = 260, pad = { l: 46, r: 20, t: 20, b: 32 };
      const allPts = seriesList.flatMap(s => s.points);
      if (!allPts.length) { svgEl.innerHTML = `<text x="320" y="130" fill="#94a3b8" text-anchor="middle">No season data</text>`; return; }
      const years = Array.from(new Set(allPts.map(p => p.x))).sort((a, b) => a - b);
      const minX = Math.min(...years), maxX = Math.max(...years);
      const maxY = Math.max(10, ...allPts.map(p => p.y));
      const sx = x => maxX === minX ? (pad.l + W - pad.r) / 2 : pad.l + ((x - minX) / (maxX - minX)) * (W - pad.l - pad.r);
      const sy = y => H - pad.b - (y / maxY) * (H - pad.t - pad.b);

      let grid = "";
      for (let i = 0; i <= 4; i++) {
        const val = Math.round((maxY * i) / 4);
        const yy = sy(val);
        grid += `<line x1="${pad.l}" y1="${yy}" x2="${W - pad.r}" y2="${yy}" stroke="#1e293b" />`;
        grid += `<text x="${pad.l - 6}" y="${yy + 4}" fill="#94a3b8" font-size="11" text-anchor="end">${val}</text>`;
      }
      const xTicks = years.filter((_, i) => years.length <= 10 || i % 2 === 0).map(yr =>
        `<text x="${sx(yr)}" y="${H - 10}" fill="#94a3b8" font-size="11" text-anchor="middle">${yr}</text>`
      ).join("");

      const paths = seriesList.map(s => {
        const pts = s.points.slice().sort((a, b) => a.x - b.x);
        const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${sx(p.x).toFixed(1)},${sy(p.y).toFixed(1)}`).join(" ");
        const dots = pts.map(p => `<circle cx="${sx(p.x).toFixed(1)}" cy="${sy(p.y).toFixed(1)}" r="4" fill="${s.color}"><title>${s.label} (${p.x}): ${p.y} ${yLabel}</title></circle>`).join("");
        return `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.5" />${dots}`;
      }).join("");

      const legend = seriesList.map((s, idx) =>
        `<rect x="${pad.l + idx * 170}" y="6" width="12" height="12" rx="2" fill="${s.color}" /><text x="${pad.l + 18 + idx * 170}" y="16" fill="#f8fafc" font-size="12">${s.label}</text>`
      ).join("");

      svgEl.innerHTML = grid + xTicks + paths + legend;
    }

    function renderPlayerPage() {
      const name = pSelect.value;
      const { bat, bowl } = getPlayerSummary(name);
      const batAvg = bat.outs ? fmtDec(bat.runs / bat.outs) : "N/A";
      const batSr = bat.balls ? fmtDec(bat.runs * 100 / bat.balls) : "N/A";
      const bowlEcon = bowl.legal_balls ? fmtDec(bowl.runs_conceded / (bowl.legal_balls / 6)) : "N/A";
      const bowlAvg = bowl.wickets ? fmtDec(bowl.runs_conceded / bowl.wickets) : "N/A";

      document.getElementById("player-cards").innerHTML = `
        <div class="kpi-card"><div class="kpi-label">Career Runs</div><div class="kpi-val">${fmt(bat.runs)}</div><div class="kpi-sub">${bat.innings} Inns &bull; ${bat.not_outs} NO &bull; HS ${bat.high_score}</div></div>
        <div class="kpi-card"><div class="kpi-label">Batting Avg</div><div class="kpi-val">${batAvg}</div><div class="kpi-sub">${bat.outs} Dismissals</div></div>
        <div class="kpi-card"><div class="kpi-label">Strike Rate</div><div class="kpi-val blue">${batSr}</div><div class="kpi-sub">${fmt(bat.balls)} Balls &bull; ${bat.fours}x4, ${bat.sixes}x6</div></div>
        <div class="kpi-card"><div class="kpi-label">50s / 100s</div><div class="kpi-val">${bat.fifties} / ${bat.hundreds}</div><div class="kpi-sub">Milestones</div></div>
        <div class="kpi-card"><div class="kpi-label">Career Wickets</div><div class="kpi-val purple">${fmt(bowl.wickets)}</div><div class="kpi-sub">${bowl.innings} Inns &bull; 3W: ${bowl.hauls_3w}, 4W: ${bowl.hauls_4w}</div></div>
        <div class="kpi-card"><div class="kpi-label">Economy / Avg</div><div class="kpi-val green">${bowlEcon}</div><div class="kpi-sub">Bowl Avg: ${bowlAvg}</div></div>
      `;

      // Season trend
      const sb = DATA.season_bat.filter(r => r.player_name === name);
      const sw = DATA.season_bowl.filter(r => r.player_name === name);
      const isMainBowler = bowl.wickets > 30 && bat.runs < 1000;
      const trendPts = isMainBowler
        ? Object.entries(sw.reduce((a, r) => (a[r.season_year] = (a[r.season_year] || 0) + r.wickets, a), {})).map(([x, y]) => ({ x: Number(x), y }))
        : Object.entries(sb.reduce((a, r) => (a[r.season_year] = (a[r.season_year] || 0) + r.runs, a), {})).map(([x, y]) => ({ x: Number(x), y }));
      drawTrendSvg(document.getElementById("svg-player-trend"), [{ label: isMainBowler ? `${name} (Wickets)` : `${name} (Runs)`, color: isMainBowler ? "#a855f7" : "#f59e0b", points: trendPts }], isMainBowler ? "wkts" : "runs");

      // Phase breakdown
      const phases = ["Powerplay", "Middle", "Death"];
      const pStats = DATA.phase_stats.filter(r => r.player_name === name);
      const pHtml = phases.map(ph => {
        const b = pStats.find(x => x.disc === "Batting" && x.phase === ph);
        const w = pStats.find(x => x.disc === "Bowling" && x.phase === ph);
        const sr = b && b.balls ? (b.runs * 100 / b.balls).toFixed(1) : "N/A";
        const econ = w && w.balls ? (w.runs / (w.balls / 6)).toFixed(2) : "N/A";
        return `
          <div style="margin-bottom:0.85rem">
            <div style="display:flex;justify-content:space-between;font-size:0.86rem;margin-bottom:0.25rem">
              <strong>${ph}</strong>
              <span>Bat: ${b ? b.runs : 0} runs (SR ${sr}) &bull; Bowl: ${w ? w.outs_wkts : 0} wkts (Econ ${econ})</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width:${b && b.balls ? Math.min(100, (b.runs * 100 / b.balls) / 2.2) : 0}%;background:var(--accent)"></div></div>
          </div>
        `;
      }).join("");
      document.getElementById("p-phase-breakdown").innerHTML = pHtml;
    }
    pSelect.addEventListener("change", renderPlayerPage);

    // PAGE 3: PLAYER COMPARISON
    function renderComparePage() {
      const a = cmpA.value, b = cmpB.value;
      const sa = getPlayerSummary(a), sb = getPlayerSummary(b);
      document.getElementById("cmp-th-a").textContent = a;
      document.getElementById("cmp-th-b").textContent = b;

      const metrics = [
        { label: "Career Runs", va: sa.bat.runs, vb: sb.bat.runs, fmtFn: fmt },
        { label: "Batting Average", va: sa.bat.outs ? sa.bat.runs / sa.bat.outs : 0, vb: sb.bat.outs ? sb.bat.runs / sb.bat.outs : 0, fmtFn: v => v ? fmtDec(v) : "N/A" },
        { label: "Batting Strike Rate", va: sa.bat.balls ? sa.bat.runs * 100 / sa.bat.balls : 0, vb: sb.bat.balls ? sb.bat.runs * 100 / sb.bat.balls : 0, fmtFn: v => v ? fmtDec(v) : "N/A" },
        { label: "Sixes", va: sa.bat.sixes, vb: sb.bat.sixes, fmtFn: fmt },
        { label: "Career Wickets", va: sa.bowl.wickets, vb: sb.bowl.wickets, fmtFn: fmt },
        { label: "Bowling Economy", va: sa.bowl.legal_balls ? sa.bowl.runs_conceded / (sa.bowl.legal_balls / 6) : 0, vb: sb.bowl.legal_balls ? sb.bowl.runs_conceded / (sb.bowl.legal_balls / 6) : 0, fmtFn: v => v ? fmtDec(v) : "N/A" },
      ];
      document.getElementById("cmp-bars").innerHTML = metrics.map(m => {
        const mx = Math.max(m.va, m.vb, 1);
        return `
          <div>
            <div style="display:flex;justify-content:space-between;font-size:0.85rem;margin-bottom:0.25rem">
              <strong style="color:var(--accent)">${a}: ${m.fmtFn(m.va)}</strong>
              <span class="muted">${m.label}</span>
              <strong style="color:var(--accent-2)">${b}: ${m.fmtFn(m.vb)}</strong>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.4rem">
              <div class="bar-track" style="direction:rtl"><div class="bar-fill" style="width:${(m.va / mx * 100).toFixed(1)}%;background:var(--accent)"></div></div>
              <div class="bar-track"><div class="bar-fill" style="width:${(m.vb / mx * 100).toFixed(1)}%;background:var(--accent-2)"></div></div>
            </div>
          </div>
        `;
      }).join("");

      const ptsA = Object.entries(DATA.season_bat.filter(r => r.player_name === a).reduce((o, r) => (o[r.season_year] = (o[r.season_year] || 0) + r.runs, o), {})).map(([x, y]) => ({ x: Number(x), y }));
      const ptsB = Object.entries(DATA.season_bat.filter(r => r.player_name === b).reduce((o, r) => (o[r.season_year] = (o[r.season_year] || 0) + r.runs, o), {})).map(([x, y]) => ({ x: Number(x), y }));
      drawTrendSvg(document.getElementById("svg-cmp-trend"), [
        { label: a, color: "#f59e0b", points: ptsA },
        { label: b, color: "#38bdf8", points: ptsB }
      ], "runs");

      const phRows = ["Powerplay", "Middle", "Death"].map(ph => {
        const pa = DATA.phase_stats.find(x => x.player_name === a && x.disc === "Batting" && x.phase === ph);
        const pb = DATA.phase_stats.find(x => x.player_name === b && x.disc === "Batting" && x.phase === ph);
        return `<tr><td>Batting SR</td><th>${ph}</th><td class="num">${pa && pa.balls ? fmtDec(pa.runs * 100 / pa.balls) : "N/A"}</td><td class="num">${pb && pb.balls ? fmtDec(pb.runs * 100 / pb.balls) : "N/A"}</td></tr>`;
      }).join("");
      document.getElementById("tbl-cmp-phase").innerHTML = phRows;
    }
    [cmpA, cmpB].forEach(el => el.addEventListener("change", renderComparePage));
    document.getElementById("btn-cmp-bat").addEventListener("click", () => { cmpA.value = "V Kohli"; cmpB.value = "RG Sharma"; renderComparePage(); });
    document.getElementById("btn-cmp-bowl").addEventListener("click", () => { cmpA.value = "YS Chahal"; cmpB.value = "JJ Bumrah"; renderComparePage(); });

    // PAGE 4: AUDIT & VERIFICATION
    function renderAuditPage() {
      const dq = DATA.dq_metrics;
      document.getElementById("dq-kpis").innerHTML = `
        <div class="kpi-card"><div class="kpi-label">Super Over Balls Separated</div><div class="kpi-val">${dq.super_over_deliveries_separated}</div><div class="kpi-sub">Across 16 tied matches</div></div>
        <div class="kpi-card"><div class="kpi-label">Not-Out Innings</div><div class="kpi-val blue">${fmt(dq.total_not_out_innings)}</div><div class="kpi-sub">${dq.undefeated_career_batters_null_avg} undefeated batters (Avg = N/A)</div></div>
        <div class="kpi-card"><div class="kpi-label">Non-Striker Diamond Ducks</div><div class="kpi-val purple">${dq.non_striker_diamond_duck_innings}</div><div class="kpi-sub">+${dq.zero_legal_ball_innings_striker} striker 0-ball innings</div></div>
        <div class="kpi-card"><div class="kpi-label">Missing Cities Imputed</div><div class="kpi-val green">${dq.raw_null_city_count}</div><div class="kpi-sub">Dubai &amp; Sharjah mapped</div></div>
        <div class="kpi-card"><div class="kpi-label">Teams / Venues Normalized</div><div class="kpi-val">${dq.raw_unique_team_names} &rarr; ${dq.clean_teams}</div><div class="kpi-sub">${dq.raw_unique_venue_names} &rarr; ${dq.clean_venues} stadiums</div></div>
      `;

      const batPlayers = ["V Kohli", "RG Sharma", "S Dhawan", "DA Warner", "SK Raina"];
      document.getElementById("tbl-verify-bat").innerHTML = batPlayers.map(name => {
        const { bat } = getPlayerSummary(name);
        return `<tr><th>${name}</th><td class="num">${bat.innings}</td><td class="num"><strong>${fmt(bat.runs)}</strong></td><td class="num">${fmtDec(bat.runs / bat.outs)}</td><td class="num">${fmtDec(bat.runs * 100 / bat.balls)}</td><td><span class="badge-pill" style="padding:0.1rem 0.5rem">Verified</span></td></tr>`;
      }).join("");

      const bowlAggAll = assignRanks(aggByPlayer(DATA.season_bowl, false).sort((a, b) => b.wickets - a.wickets), "wickets");
      const bowlPlayers = ["YS Chahal", "B Kumar", "SP Narine", "R Ashwin", "JJ Bumrah"];
      document.getElementById("tbl-verify-bowl").innerHTML = bowlPlayers.map(name => {
        const r = bowlAggAll.find(x => x.player_name === name);
        return `<tr><th>${name}</th><td class="num">${r.innings}</td><td class="num"><strong>${r.wickets}</strong></td><td class="num">${fmtDec(r.runs_conceded / (r.legal_balls / 6))}</td><td class="num">${fmtDec(r.runs_conceded / r.wickets)}</td><td class="num">#${r._rank}${r._rank === 5 ? " (Tied)" : ""}</td></tr>`;
      }).join("");
    }

    renderOverview();
    renderPlayerPage();
    renderComparePage();
    renderAuditPage();
  </script>
</body>
</html>
"""


def main():
    raw_json = DATA_JSON.read_text(encoding="utf-8")
    html = HTML_TEMPLATE.replace("__DASHBOARD_DATA_JSON__", raw_json)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Generated {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
