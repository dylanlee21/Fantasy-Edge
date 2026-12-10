"""
app.py — Fantasy Edge · Dash Edition · Render Deployment
Run locally:  py -3.12 app.py  →  http://localhost:8050
Deploy:       gunicorn app:server --bind 0.0.0.0:$PORT
"""

from dash import Dash, html, dcc, Input, Output, State, ctx, ALL, no_update
import dash_ag_grid as dag
import pandas as pd
import os
import math
import re
import functools

# ── INIT ──────────────────────────────────────────────────────────────────────
app    = Dash(__name__, suppress_callback_exceptions=True, title="Fantasy Edge")
server = app.server   # exposed for gunicorn

DATA_DIR = "data"

# ── PALETTE ───────────────────────────────────────────────────────────────────
BG      = "#0a0e14"
SURF    = "#10151d"
SURF2   = "#141a24"
BORDER  = "#212a38"
ACCENT  = "#2dd4bf"     # teal
ACCENT2 = "#f2b93a"     # amber, secondary highlight
TEXT    = "#e6ebf2"
TDIM    = "#8b95a7"
TFAINT  = "#5b6478"
GREEN   = "#34d399"
RED     = "#f87171"
POS_C   = {"QB":"#4ade80","RB":"#3b82f6","WR":"#ef4444","TE":"#a78bfa","K":"#facc15","DST":"#94a3b8"}
# Same position colors, keyed for use against "Consensus Pos Rank" values like "RB1"/"WR12"
POS_RANK_C = POS_C

FONT_HEAD = "'Inter', -apple-system, sans-serif"
FONT_MONO = "'JetBrains Mono', monospace"

# ── GLOBAL CSS ────────────────────────────────────────────────────────────────
app.index_string = """<!DOCTYPE html>
<html>
<head>
  {%metas%}<title>{%title%}</title>{%favicon%}{%css%}
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
    html,body{background:#0a0e14;color:#e6ebf2;font-family:'Inter',sans-serif;font-size:14px}
    ::-webkit-scrollbar{width:6px;height:6px}
    ::-webkit-scrollbar-track{background:#0a0e14}
    ::-webkit-scrollbar-thumb{background:#212a38;border-radius:4px}
    ::-webkit-scrollbar-thumb:hover{background:#2dd4bf66}

    .ag-theme-alpine-dark{
      --ag-background-color:#10151d;
      --ag-foreground-color:#e6ebf2;
      --ag-header-background-color:#141a24;
      --ag-header-foreground-color:#8b95a7;
      --ag-odd-row-background-color:#10151d;
      --ag-row-hover-color:#161d29;
      --ag-selected-row-background-color:#132821;
      --ag-border-color:#212a38;
      --ag-row-border-color:#1a212c;
      --ag-font-size:13px;
      --ag-font-family:'Inter',sans-serif;
      --ag-row-height:34px;
      --ag-header-height:38px;
      --ag-cell-horizontal-padding:12px;
    }
    .ag-theme-alpine-dark .ag-header-cell-label{font-weight:700;font-size:11px;letter-spacing:.04em;text-transform:uppercase}
    .ag-theme-alpine-dark .ag-root-wrapper{border:1px solid #212a38!important;border-radius:10px;overflow:hidden}
    .ag-theme-alpine-dark .ag-header{border-radius:10px 10px 0 0}
    .ag-theme-alpine-dark .ag-cell{font-variant-numeric:tabular-nums}
    .ag-theme-alpine-dark .ag-icon{color:#5b6478}
    .ag-theme-alpine-dark .ag-header-cell:hover{background:#1a212c}

    .season-pill{font-family:'Inter',sans-serif;font-size:13px;font-weight:600;
      color:#8b95a7;padding:9px 20px;border-radius:8px;cursor:pointer;border:1px solid transparent}
    .season-pill.sel{color:#0a0e14;background:#2dd4bf}

    .tab-lbl{font-family:'Inter',sans-serif;font-size:12.5px;font-weight:600;letter-spacing:.02em;
      color:#8b95a7;padding:11px 16px;border:none;border-bottom:2px solid transparent;
      background:transparent;cursor:pointer;white-space:nowrap}
    .tab-lbl.sel{color:#2dd4bf;border-bottom:2px solid #2dd4bf}

    .sec-label{font-family:'Inter',sans-serif;font-size:11px;font-weight:700;color:#8b95a7;
      letter-spacing:.08em;text-transform:uppercase;margin-bottom:14px}
    .sec-sub{font-size:12px;color:#5b6478;margin-top:-8px;margin-bottom:14px}
    .stat-card{background:#10151d;border:1px solid #212a38;border-radius:10px;
      padding:14px 18px;flex:1}
    .card-val{font-family:'JetBrains Mono',monospace;font-size:1.5rem;color:#2dd4bf;font-weight:700;line-height:1}
    .card-lbl{font-size:10.5px;color:#5b6478;letter-spacing:.08em;text-transform:uppercase;margin-top:6px;font-weight:600}
    .badge{display:inline-block;background:#132821;border:1px solid #2dd4bf55;color:#2dd4bf;
      border-radius:6px;font-size:11px;font-weight:700;padding:4px 12px;letter-spacing:.04em}
    .ctrl-in{background:#10151d;border:1px solid #212a38;color:#e6ebf2;border-radius:8px;
      font-size:12.5px;padding:8px 12px;outline:none;width:100%}
    .ctrl-in:focus{border-color:#2dd4bf}
    .ctrl-lbl{font-size:10.5px;color:#5b6478;letter-spacing:.08em;text-transform:uppercase;
      margin-bottom:6px;font-weight:700}
    /* ── Dropdowns (Dash 4) — dark theme to match the site ── */
    .dash-dropdown{background:#10151d!important;border:1px solid #212a38!important;border-radius:10px!important;
      color:#e6ebf2!important;min-height:44px;height:auto!important;padding:6px 10px!important;
      box-shadow:none!important;transition:border-color .15s, box-shadow .15s;cursor:pointer}
    .dash-dropdown:hover{border-color:#2dd4bf66!important}
    .dash-dropdown[data-state=open], .dash-dropdown:focus-visible{border-color:#2dd4bf!important;
      box-shadow:0 0 0 3px #2dd4bf22!important;outline:none}
    .dash-dropdown-trigger{color:#e6ebf2!important;align-items:center}
    .dash-dropdown-value{color:#e6ebf2!important;white-space:normal!important;overflow:visible!important;
      display:flex!important;flex-wrap:wrap;gap:6px}
    .dash-dropdown-placeholder{color:#5b6478!important}
    .dash-dropdown-trigger-icon, .dash-dropdown-clear{color:#5b6478!important}
    .dash-dropdown-clear:hover{color:#f87171!important}
    .dash-dropdown-value-count{display:none!important}
    .dash-dropdown-value-item::after, .dash-dropdown-value-item::before{content:none!important}
    /* menu (rendered in a portal) */
    .dash-dropdown-content{background:#10151d!important;border:1px solid #212a38!important;border-radius:10px!important;
      box-shadow:0 12px 32px rgba(0,0,0,.55)!important;color:#e6ebf2!important;overflow:hidden;
      max-height:min(340px, 60vh)!important}
    .dash-dropdown-search-container{background:#141a24!important;border-bottom:1px solid #212a38!important}
    .dash-dropdown-search{background:transparent!important;color:#e6ebf2!important;border:none!important;outline:none!important}
    .dash-dropdown-search::placeholder{color:#5b6478}
    .dash-dropdown-search-icon{color:#5b6478!important}
    .dash-dropdown-actions{display:none!important}
    .dash-dropdown-options{background:#10151d!important}
    .dash-dropdown-option{background:transparent!important;color:#e6ebf2!important;font-size:13px;
      padding:8px 12px!important;border-bottom:1px solid #161d29;cursor:pointer}
    .dash-dropdown-option:hover, .dash-dropdown-option:focus, .dash-dropdown-option:focus-within,
    .dash-dropdown-option--focused, .dash-dropdown-option[data-highlighted]{background:#161d29!important}
    .dash-dropdown-option[aria-selected=true]{background:#132821!important;color:#2dd4bf!important;font-weight:600}
    .dash-dropdown-option .dash-options-list-option-wrapper{display:none!important}
    .dash-dropdown-search-container, .dash-dropdown-search-container:focus-within{border:none!important;
      border-bottom:1px solid #212a38!important;border-radius:0!important;box-shadow:none!important;outline:none!important}
    .dash-dropdown-search:focus{outline:none!important;box-shadow:none!important}
    .toggle-btn{background:#10151d;border:1px solid #212a38;color:#8b95a7;border-radius:8px;
      font-size:12px;font-weight:600;padding:8px 16px;cursor:pointer;margin-right:8px}
    .toggle-btn:hover,.toggle-btn.active{border-color:#2dd4bf;color:#2dd4bf;background:#132821}
    .draft-g{padding:8px 12px;margin:4px 0;background:#0f1d16;border-left:3px solid #34d399;
      border-radius:0 6px 6px 0;font-size:12.5px;font-weight:500}
    .draft-r{padding:8px 12px;margin:4px 0;background:#1d1010;border-left:3px solid #f87171;
      border-radius:0 6px 6px 0;font-size:12.5px;font-weight:500}
    .draft-p{padding:8px 12px;margin:4px 0;background:#0e1a22;border-left:3px solid #2dd4bf;
      border-radius:0 6px 6px 0;font-size:12.5px;font-weight:500}
    .coach-card{background:#10151d;border:1px solid #212a38;border-radius:10px;padding:18px;margin-bottom:14px}
    .coach-card.pos{border-top:3px solid #34d399}
    .coach-card.neg{border-top:3px solid #f87171}
    .coach-card.neu{border-top:3px solid #5b6478}
    .app-shell{max-width:1400px;margin:0 auto}
    .sosg{max-width:1180px}
    .sosg-row{display:grid;grid-template-columns:34px 70px repeat(3,minmax(0,1fr));gap:6px;align-items:stretch;margin-bottom:5px}
    .sosg-head{border-bottom:2px solid #f87171;padding-bottom:4px;margin-bottom:8px}
    .sosg-h{font-size:12px;font-weight:800;letter-spacing:.06em;color:#8b95a7;text-align:center}
    .sosg-head .sosg-team{text-align:left}
    .sosg-wk{color:#f87171}
    .sosg-rk{font-family:'JetBrains Mono',monospace;font-weight:800;font-style:italic;color:#8b95a7;font-size:13px;
      display:flex;align-items:center;justify-content:center}
    .sosg-team{font-weight:800;font-style:italic;color:#e6ebf2;font-size:14px;display:flex;align-items:center}
    .sosg-cell{position:relative;height:42px;border-radius:4px;box-shadow:inset 0 0 0 1px #0000001f}
    .sosg-raw{position:absolute;top:3px;left:6px;font-size:11px;font-weight:800;color:#1a1d22;font-family:'JetBrains Mono',monospace}
    .sosg-adj{position:absolute;bottom:3px;right:6px;font-size:11px;font-weight:800;color:#1a1d22;font-family:'JetBrains Mono',monospace}
    .sosg-opp{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-weight:900;
      font-size:14px;color:#14181f;letter-spacing:.03em}
    .sosg-pos{display:flex;gap:8px;margin:4px 0 14px}
    .sosg-pos label{background:#141a24;border:1px solid #212a38;color:#8b95a7;border-radius:8px;padding:7px 16px;
      font-size:12.5px;font-weight:700;cursor:pointer}
    .sosg-pos label:has(input:checked){background:#132821;border-color:#2dd4bf66;color:#2dd4bf}
    .sosg-lgd{display:flex;align-items:center;gap:10px;margin-bottom:10px;max-width:760px}
    .sosg-bar{flex:1;height:8px;border-radius:4px}
    .sosg-lgd-l,.sosg-lgd-r{font-size:10.5px;font-weight:800;color:#8b95a7;letter-spacing:.05em;text-transform:uppercase;white-space:nowrap}
    .sosg-demo{width:150px;flex-shrink:0}
    .sosg-key{font-size:12px;color:#8b95a7}
    .sosg-key b{color:#e6ebf2}
    .ps-open-btn{background:#132821;border:1px solid #2dd4bf66;color:#2dd4bf;border-radius:8px;padding:9px 16px;
      font-size:12.5px;font-weight:700;cursor:pointer;white-space:nowrap;margin-top:2px}
    .ps-open-btn:hover{background:#18352c}
    .ps-modal{background:#0b0f1a;border:1px solid #212a38;border-radius:16px;padding:22px 20px 26px;max-width:640px;
      width:94%;max-height:88vh;overflow-y:auto;position:relative}
    .ps-x{position:absolute;top:12px;left:16px;background:transparent;border:none;color:#8b95a7;font-size:1.9rem;
      cursor:pointer;line-height:1}
    .ps-title{text-align:center;font-size:1.45rem;font-weight:800;color:#e6ebf2;margin:2px 0 6px}
    .ps-note{text-align:center;font-size:11.5px;color:#5b6478;margin-bottom:18px}
    .ps-card{border:1px solid #232c40;border-radius:16px;margin-bottom:14px;overflow:hidden;background:#0d1220}
    .ps-card.mine{border-color:#2dd4bf88}
    .ps-head{display:flex;align-items:center;gap:12px;padding:12px 16px;background:#0a0e18}
    .ps-avatar{width:46px;height:46px;border-radius:50%;display:flex;align-items:center;justify-content:center;
      font-weight:800;color:#0a0e14;font-size:15px;flex-shrink:0}
    .ps-name{font-size:17px;font-weight:800;color:#e6ebf2}
    .ps-rec{font-size:12.5px;color:#8b95a7;margin-top:2px}
    .ps-body{padding:6px 16px 14px;background:#11172a}
    .ps-block{padding:8px 0 4px}
    .ps-block + .ps-block{border-top:1px solid #1c2438;margin-top:6px}
    .ps-btitle{display:flex;align-items:center;gap:9px;font-size:12.5px;font-weight:800;letter-spacing:.09em;
      color:#e6ebf2;margin:6px 0 8px}
    .ps-ic{width:20px;height:20px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;
      font-size:12px;font-weight:900;color:#0a0e14}
    .ps-ic-po{background:#34d399}
    .ps-ic-bye{background:#a3e635}
    .ps-ic-miss{background:#f87171;font-size:11px}
    .ps-miss{color:#f87171;font-weight:700}
    .ps-ic-seed{background:#60a5fa;font-size:11px}
    .ps-projline{font-size:12px;color:#8b95a7;margin:6px 0 8px}
    .ps-projline b{color:#e6ebf2}
    .ps-pl{margin-top:8px}
    .ps-pl-sum{cursor:pointer;font-size:12px;color:#60a5fa;font-weight:700}
    .ps-pl-row{display:grid;grid-template-columns:30px minmax(0,1fr) 40px 82px 40px 44px;gap:5px;font-size:12px;padding-right:6px;
      color:#cbd3df;padding:3px 0;border-bottom:1px solid #1a2134;align-items:center}
    .ps-pl-head{color:#5b6478;font-size:10.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase}
    .ps-pl-pos{font-weight:800;font-size:11px}
    .ps-pl-name{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .ps-pl-num{text-align:right;font-family:'JetBrains Mono',monospace}
    .ps-seedrow{display:flex;align-items:flex-start;gap:10px;margin:7px 0;font-size:13px}
    .ps-chips{display:flex;flex-wrap:wrap;gap:6px;flex:1}
    .ps-chip{border:1px solid;border-radius:6px;padding:2px 8px;font-size:12px;font-family:'JetBrains Mono',monospace;white-space:nowrap}
    .ps-need{color:#f2b93a;font-weight:800;background:#f2b93a1a;border-radius:4px;padding:0 5px}
    .ps-lead{font-size:13.5px;color:#cbd3df;margin:4px 0 8px}
    .ps-opt{display:flex;gap:10px;align-items:flex-start;font-size:13.5px;color:#cbd3df;margin:7px 0}
    .ps-num{width:20px;height:20px;border:1.5px solid #5b6478;border-radius:50%;display:inline-flex;align-items:center;
      justify-content:center;font-size:11px;color:#8b95a7;flex-shrink:0;margin-top:1px}
    .ps-sub{margin-top:3px;color:#cbd3df}
    .ps-me{color:#22d3ee;font-weight:700}
    .ps-team{font-weight:700;color:#e6ebf2}
    .ps-dot{color:#5b6478}
    .ps-dim{color:#8b95a7}
    .ps-status{display:inline-block;margin:10px 0 2px;font-size:12px;font-weight:800;letter-spacing:.08em;
      border:1px solid;border-radius:8px;padding:6px 10px}
    .ros-team{background:#10151d;border:1px solid #212a38;border-radius:10px;margin-bottom:10px;overflow:hidden}
    .ros-team.mine{border-color:#2dd4bf88;box-shadow:inset 3px 0 0 #2dd4bf}
    .ros-team > summary{list-style:none;cursor:pointer;padding:14px 18px 14px 16px}
    .ros-team > summary::-webkit-details-marker{display:none}
    .ros-team > summary:hover{background:#121822}
    .ros-team[open] .ros-caret{transform:rotate(180deg)}
    .ros-caret{color:#5b6478;font-size:14px;transition:transform .15s}
    .ros-rank{font-family:'JetBrains Mono',monospace;font-weight:800;font-size:20px;width:30px;text-align:center}
    .ros-tname{font-weight:700;font-size:14.5px;color:#e6ebf2}
    .ros-you{margin-left:8px;font-size:10px;font-weight:800;letter-spacing:.08em;color:#0a0e14;background:#2dd4bf;
      border-radius:4px;padding:2px 6px;vertical-align:2px}
    .ros-meta{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:5px;font-size:11.5px;color:#8b95a7}
    .ros-value{font-family:'JetBrains Mono',monospace;font-weight:700;color:#2dd4bf;background:#132821;
      border:1px solid #2dd4bf44;border-radius:5px;padding:1px 8px}
    .ros-stat{white-space:nowrap}
    .ros-bar-track{margin-top:11px;background:#0c1118;border-radius:5px;height:18px;overflow:hidden}
    .ros-bar{display:flex;height:100%}
    .ros-seg{display:flex;align-items:center;justify-content:center;font-size:10.5px;font-weight:800;color:#0a0e14;
      font-family:'JetBrains Mono',monospace;min-width:18px;border-right:1px solid #0a0e14}
    .ros-cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;padding:4px 18px 18px;
      border-top:1px solid #212a38;background:#0d1219}
    @media (max-width:900px){.ros-cols{grid-template-columns:repeat(2,minmax(0,1fr))}}
    .ros-col{min-width:0}
    .ros-colhead{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;margin:12px 0 6px}
    .ros-prow{display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid #161d29;font-size:12.5px}
    .ros-pname{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#e6ebf2;font-weight:600}
    .ros-ir{margin-left:6px;font-size:9.5px;font-weight:800;color:#f87171;border:1px solid #f8717155;border-radius:3px;padding:0 4px}
    .ros-ovr{color:#5b6478;font-family:'JetBrains Mono',monospace;font-size:11.5px;width:38px;text-align:right}
    .ros-badge{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;border:1px solid;border-radius:4px;
      padding:1px 6px;min-width:44px;text-align:center}
    .ros-legend-item{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;color:#8b95a7}
    .ros-dot{width:10px;height:10px;border-radius:3px;display:inline-block}
    .trade-rm-btn{background:transparent;border:1px solid #212a38;color:#5b6478;border-radius:6px;
      width:26px;height:26px;font-size:12px;line-height:1;cursor:pointer;flex-shrink:0}
    .trade-rm-btn:hover{color:#f87171;border-color:#f8717166;background:#1d1010}
  </style>
</head>
<body>
  {%app_entry%}
  <footer>{%config%}{%scripts%}{%renderer%}</footer>
</body>
</html>"""

# ── COL LABELS ────────────────────────────────────────────────────────────────
COL_LABELS = {
    "player_display_name":"Player","recent_team":"Team","games":"GP",
    "fppg_ppr":"FPPG","fantasy_points_ppr":"Total PPR",
    "passing_yards":"Pass Yds","total_tds":"Total TD","interceptions":"INT",
    "total_yards":"Total Yds",
    "team":"Team","pass_rate":"Pass Rate","run_rate":"Run Rate",
    "third_down_pct":"3rd Down Conv%","rz_conv_pct":"RZ Conv%",
    "avg_pts_allowed":"Avg Pts Allowed","sos_rank":"SOS Rank",
    "position":"Pos","consensus_rank":"Consensus Rank","consensus_pos_rank":"Pos Rank",
    "fc_rank":"FantasyCalc",
    "fc_pos_rank":"FC Pos Rank","ffc_rank":"FFC Rank","ffc_adp":"ADP",
    "espn_rank":"ESPN","rb_overall_rank":"RotoBaller","fc_value":"FC Value",
    "yahoo_rank":"Yahoo","yahoo_pos_rank":"Yahoo Pos","2025_fppg_ppr":"2025 FPPG",
    "overall_rank":"Rank","player":"Player",
}

# ── COACHING CHANGES 2026 (kept from prior build) ──────────────────────────────
COACHING_CHANGES = [
    {"team":"ATL","full":"Atlanta Falcons","out":"Raheem Morris","new_hc":"Kevin Stefanski",
     "prev":"Cleveland Browns HC","style":"Run-heavy · play-action · 12 personnel",
     "impact":"POSITIVE","note":"Stefanski's run-first scheme is a massive upgrade for Bijan Robinson. Strong play-action boosts TE/WR targets across the board.",
     "up":["Bijan Robinson","Kyle Pitts Sr.","Drake London"],"down":[]},
    {"team":"ARI","full":"Arizona Cardinals","out":"Jonathan Gannon","new_hc":"Mike LaFleur",
     "prev":"LA Rams Offensive Coordinator","style":"Spread passing · motion-heavy",
     "impact":"NEUTRAL","note":"LaFleur brings a modern pass-heavy scheme but QB situation is murky post-Murray. Trey McBride and Marvin Harrison Jr. could see elevated targets.",
     "up":["Trey McBride","Marvin Harrison Jr."],"down":["Kyler Murray"]},
    {"team":"BAL","full":"Baltimore Ravens","out":"John Harbaugh (18 seasons)","new_hc":"Jesse Minter",
     "prev":"Michigan Wolverines DC","style":"TBD — defensive background",
     "impact":"NEGATIVE","note":"Harbaugh's departure creates major offensive uncertainty. Lamar Jackson's scheme and targets for Henry/Flowers are all up in the air.",
     "up":[],"down":["Lamar Jackson","Derrick Henry","Zay Flowers"]},
    {"team":"BUF","full":"Buffalo Bills","out":"Sean McDermott","new_hc":"Joe Brady",
     "prev":"Bills OC (promoted)","style":"Run-lean · controlled pace · play-action",
     "impact":"POSITIVE","note":"Brady retains play-calling duties and keeps offensive continuity. Josh Allen and James Cook III are the safest beneficiaries.",
     "up":["Josh Allen","James Cook III","DJ Moore"],"down":[]},
    {"team":"CLE","full":"Cleveland Browns","out":"Kevin Stefanski","new_hc":"Todd Monken",
     "prev":"Georgia HC / Former OC","style":"Pass-first · spread · vertical shots",
     "impact":"POSITIVE","note":"Monken's pass-heavy system could unlock Quinshon Judkins as a receiving threat and boost Harold Fannin Jr.'s target share.",
     "up":["Quinshon Judkins","Harold Fannin Jr.","Jerry Jeudy"],"down":[]},
    {"team":"LV","full":"Las Vegas Raiders","out":"Multiple (Kelly / McMahon)","new_hc":"Klint Kubiak",
     "prev":"Seattle Seahawks OC","style":"Pass-heavy · West Coast · TE-friendly",
     "impact":"POSITIVE","note":"Kubiak's pass-friendly scheme from Seattle elevates Brock Bowers significantly. Ashton Jeanty's receiving role could expand.",
     "up":["Brock Bowers","Ashton Jeanty","Tre Tucker"],"down":[]},
    {"team":"MIA","full":"Miami Dolphins","out":"Mike McDaniel","new_hc":"Jeff Hafley",
     "prev":"Green Bay Packers DC","style":"Defensive-minded · OC Bobby Slowik calling plays",
     "impact":"NEGATIVE","note":"McDaniel's elite WR-friendly scheme is gone, replaced by Slowik under new HC Hafley. De'Von Achane and Jaylen Waddle both face real uncertainty in the new offense.",
     "up":[],"down":["De'Von Achane","Jaylen Waddle","Tyreek Hill"]},
    {"team":"LAC","full":"Los Angeles Chargers","out":"Greg Roman (former playcaller)","new_hc":"Mike McDaniel",
     "prev":"Miami Dolphins Head Coach (fired)","style":"WR-friendly · wide zone run game · play-action",
     "impact":"POSITIVE","note":"McDaniel joins as offensive coordinator/play-caller under HC Jim Harbaugh — not a head coaching hire, but he brings the same scheme that made Miami's passing game explosive. Justin Herbert and the Chargers' receiving corps should benefit.",
     "up":["Justin Herbert","Ladd McConkey"],"down":[]},
    {"team":"NYG","full":"New York Giants","out":"Brian Daboll","new_hc":"John Harbaugh",
     "prev":"Baltimore Ravens HC (18 seasons)","style":"Run-heavy · physical · 12 personnel",
     "impact":"POSITIVE","note":"Harbaugh's run-first identity is a major boost for Cam Skattebo. Malik Nabers' target share depends on the new OC hire.",
     "up":["Cam Skattebo","Wan'Dale Robinson"],"down":[]},
    {"team":"PIT","full":"Pittsburgh Steelers","out":"Mike Tomlin","new_hc":"Mike McCarthy",
     "prev":"Dallas Cowboys HC","style":"Pass-first · vertical attack · RPO",
     "impact":"POSITIVE","note":"McCarthy's pass-first system unlocks DK Metcalf and gives Jaylen Warren more receiving opportunities in the passing game.",
     "up":["DK Metcalf","Jaylen Warren","Kenneth Gainwell"],"down":[]},
    {"team":"TEN","full":"Tennessee Titans","out":"Brian Callahan","new_hc":"Robert Saleh",
     "prev":"New York Jets HC","style":"Defensive-minded · run-heavy tendencies",
     "impact":"NEUTRAL","note":"Saleh's defensive background leaves Cam Ward's passing game uncertain. Tony Pollard and Tyjae Spears could see run-heavy usage.",
     "up":["Tony Pollard","Tyjae Spears"],"down":["Cam Ward","Carnell Tate"]},
]

# ── 2026 OFFENSIVE PLAY CALLERS ─────────────────────────────────────────────────
# rank, team, play caller (who actually calls plays), and the other titled coach/OC
PLAY_CALLERS = [
    (1,  "LA Rams",       "Sean McVay",             "Nate Scheelhaase (OC)"),
    (2,  "San Francisco", "Kyle Shanahan",          "Klay Kubiak (OC)"),
    (3,  "Chicago",       "Ben Johnson",            "Press Taylor (OC)"),
    (4,  "Denver",        "Sean Payton",            "Davis Webb (OC)"),
    (5,  "Jacksonville",  "Liam Coen",              "Grant Udinski (OC)"),
    (6,  "New England",   "Josh McDaniels (OC)",    "Mike Vrabel"),
    (7,  "Kansas City",   "Andy Reid",              "Eric Bieniemy (OC)"),
    (8,  "Minnesota",     "Kevin O'Connell",        "Wes Phillips (OC)"),
    (9,  "Green Bay",     "Matt LaFleur",           "Adam Stenavich (OC)"),
    (10, "Indianapolis",  "Shane Steichen",         "Jim Bob Cooter (OC)"),
    (11, "LA Chargers",   "Mike McDaniel (OC)",     "Jim Harbaugh"),
    (12, "New Orleans",   "Kellen Moore",           "Doug Nussmeier (OC)"),
    (13, "Dallas",        "Brian Schottenheimer",   "Klayton Adams (OC)"),
    (14, "Las Vegas",     "Klint Kubiak",           "Andrew Janocko (OC)"),
    (15, "Cleveland",     "Todd Monken",            "Travis Switzer (OC)"),
    (16, "Tennessee",     "Brian Daboll (OC)",      "Robert Saleh"),
    (17, "Buffalo",       "Joe Brady",              "Pete Carmichael (OC)"),
    (18, "Cincinnati",    "Zac Taylor",             "Dan Pitcher (OC)"),
    (19, "Carolina",      "Dave Canales",           "Brad Idzik (OC)"),
    (20, "Atlanta",       "Tommy Rees (OC)",        "Kevin Stefanski"),
    (21, "Tampa Bay",     "Zac Robinson (OC)",      "Todd Bowles"),
    (22, "Pittsburgh",    "Mike McCarthy",          "Brian Angelichio (OC)"),
    (23, "Houston",       "Nick Caley (OC)",        "DeMeco Ryans"),
    (24, "Detroit",       "Drew Petzing (OC)",      "Dan Campbell"),
    (25, "Seattle",       "Brian Fleury (OC)",      "Mike Macdonald"),
    (26, "Arizona",       "Mike LaFleur",           "Nathaniel Hackett (OC)"),
    (27, "Miami",         "Bobby Slowik (OC)",      "Jeff Hafley"),
    (28, "Philadelphia",  "Sean Mannion (OC)",      "Nick Sirianni"),
    (29, "Baltimore",     "Declan Doyle (OC)",      "Jesse Minter"),
    (30, "Washington",    "David Blough (OC)",      "Dan Quinn"),
    (31, "NY Jets",       "Frank Reich (OC)",       "Aaron Glenn"),
    (32, "NY Giants",     "Matt Nagy (OC)",         "John Harbaugh"),
]

# Maps PLAY_CALLERS' full team names to the abbreviations used in team_analytics.csv / schedule data
PLAYCALLER_TEAM_ABBR = {
    "LA Rams": "LA", "San Francisco": "SF", "Chicago": "CHI", "Denver": "DEN",
    "Jacksonville": "JAX", "New England": "NE", "Kansas City": "KC", "Minnesota": "MIN",
    "Green Bay": "GB", "Indianapolis": "IND", "LA Chargers": "LAC", "New Orleans": "NO",
    "Dallas": "DAL", "Las Vegas": "LV", "Cleveland": "CLE", "Tennessee": "TEN",
    "Buffalo": "BUF", "Cincinnati": "CIN", "Carolina": "CAR", "Atlanta": "ATL",
    "Tampa Bay": "TB", "Pittsburgh": "PIT", "Houston": "HOU", "Detroit": "DET",
    "Seattle": "SEA", "Arizona": "ARI", "Miami": "MIA", "Philadelphia": "PHI",
    "Baltimore": "BAL", "Washington": "WAS", "NY Jets": "NYJ", "NY Giants": "NYG",
}

# 2025 final regular-season records (W-L-T), computed from nflreadpy schedule results
TEAM_RECORD_2025 = {
    "ARI": "3-14", "ATL": "8-9", "BAL": "8-9", "BUF": "12-5", "CAR": "8-9",
    "CHI": "11-6", "CIN": "6-11", "CLE": "5-12", "DAL": "7-9-1", "DEN": "14-3",
    "DET": "9-8", "GB": "9-7-1", "HOU": "12-5", "IND": "8-9", "JAX": "13-4",
    "KC": "6-11", "LA": "12-5", "LAC": "11-6", "LV": "3-14", "MIA": "7-10",
    "MIN": "9-8", "NE": "14-3", "NO": "6-11", "NYG": "4-13", "NYJ": "3-14",
    "PHI": "11-6", "PIT": "10-7", "SEA": "14-3", "SF": "12-5", "TB": "8-9",
    "TEN": "3-14", "WAS": "5-12",
}

# ── 2026 O-LINE CONSENSUS RANKINGS ───────────────────────────────────────────────
# rank, team abbr, team name, consensus avg score (lower = better; averaged across major preseason O-line rankings)
OLINE_DATA = [
    (1,  "DEN", "Broncos",     1.0),  (2,  "PHI", "Eagles",      2.5),
    (3,  "LAR", "Rams",        3.8),  (4,  "CHI", "Bears",       4.5),
    (5,  "TB",  "Buccaneers",  6.3),  (6,  "SF",  "49ers",       6.8),
    (7,  "BUF", "Bills",       7.3),  (8,  "CAR", "Panthers",    8.0),
    (9,  "LAC", "Chargers",   12.0),  (10, "IND", "Colts",      12.8),
    (11, "ATL", "Falcons",   13.3),  (12, "MIN", "Vikings",    13.8),
    (13, "NE",  "Patriots",  14.8),  (14, "SEA", "Seahawks",   14.8),
    (15, "DAL", "Cowboys",   15.0),  (16, "DET", "Lions",      16.3),
    (17, "NYJ", "Jets",      17.0),  (18, "NYG", "Giants",     17.5),
    (19, "PIT", "Steelers",  18.0),  (20, "ARI", "Cardinals",  19.3),
    (21, "KC",  "Chiefs",    19.3),  (22, "NO",  "Saints",     20.0),
    (23, "JAX", "Jaguars",   21.0),  (24, "LV",  "Raiders",    21.5),
    (25, "WAS", "Commanders",22.3),  (26, "BAL", "Ravens",     23.8),
    (27, "GB",  "Packers",   28.0),  (28, "CIN", "Bengals",    28.5),
    (29, "HOU", "Texans",    28.8),  (30, "MIA", "Dolphins",   29.5),
    (31, "TEN", "Titans",    29.8),  (32, "CLE", "Browns",     30.5),
]

# ── 2025 O-LINE RUN BLOCK RATING (prior season's board, kept under the 2025 tab) ──
# 2025 OL rank, team abbr, trend, cohesion (1-5), projected '26 rank, QB-runs flag
OLINE_2025_DATA = [
    (1,  "LAR", "down",  4, 4.5, False), (2,  "BUF", "down",  4, 4.5, True),
    (3,  "CHI", "down",  4, 4.0, False), (4,  "DEN", "flat",  5, 5.0, True),
    (5,  "IND", "flat",  4, 4.5, False), (6,  "SF",  "flat",  4, 4.0, False),
    (7,  "JAX", "flat",  5, 4.0, True),  (8,  "DAL", "flat",  5, 4.0, False),
    (9,  "MIN", "up",    4, 4.0, True),  (10, "SEA", "flat",  5, 3.5, False),
    (11, "BAL", "down",  2, 3.0, True),  (12, "PIT", "up",    3, 3.5, False),
    (13, "NE",  "flat",  4, 3.0, False), (14, "PHI", "flat",  5, 4.0, True),
    (15, "DET", "flat",  3, 3.5, False), (16, "CAR", "down",  3, 3.0, False),
    (17, "NYJ", "flat",  4, 3.0, False), (18, "NYG", "up",    4, 3.0, True),
    (19, "CIN", "flat",  5, 3.0, False), (20, "GB",  "down",  3, 2.0, False),
    (21, "ATL", "up",    4, 4.0, False), (22, "KC",  "flat",  4, 3.0, False),
    (23, "ARI", "up",    2, 3.0, False), (24, "WAS", "down",  3, 2.0, True),
    (25, "TEN", "flat",  3, 2.0, False), (26, "TB",  "up2",   5, 4.0, False),
    (27, "CLE", "up",    1, 2.0, False), (28, "LV",  "up2",   3, 2.5, False),
    (29, "HOU", "up",    2, 3.0, False), (30, "NO",  "up",    4, 3.0, True),
    (31, "MIA", "up",    4, 2.5, True),  (32, "LAC", "up2",   2, 3.0, False),
]

# ── DRAFT NOTES DATA (kept from prior build) ────────────────────────────────────
MUST_DRAFT = {
    "Early Round (1-3)":  ["Omarion Hampton","Ashton Jeanty","Malik Nabers","Chase Brown","James Cook III","Brock Bowers","De'Von Achane"],
    "Mid Round (4-7)":    ["Zay Flowers","Ladd McConkey","TreVeyon Henderson","Cam Skattebo","Christian Watson","Emeka Egbuka","Justin Herbert","Bhayshul Tuten","Javonte Williams","DeVonta Smith"],
    "Late Round (8+)":    ["Tucker Kraft","Jadarian Price","George Kittle"],
}
MUST_AVOID = {
    "Early Round (1-3)":  ["Trey McBride","Christian McCaffrey","Jeremiyah Love","George Pickens"],
    "Mid Round (4-7)":    ["Davante Adams","Tyler Warren","Bucky Irving","Luther Burden"],
    "Late Round (8+)":    ["Dallas Goedert","Khalil Shakir","Jacory Croskey-Merritt","Calvin Ridley"],
}
TARGET_PICKS = {
    "Round 1":  ["Jahmyr Gibbs","Bijan Robinson","Jaxon Smith-Njigba","Puka Nacua","Amon-Ra St. Brown","James Cook III"],
    "Round 2":  ["De'Von Achane","Chase Brown","Omarion Hampton","Brock Bowers"],
    "Round 3":  ["Chris Olave","Malik Nabers","Javonte Williams","Zay Flowers"],
    "Round 4":  ["Cam Skattebo","Ladd McConkey","Emeka Egbuka","Tetairoa McMillan","DeVonta Smith","Tee Higgins"],
    "Round 5":  ["Rome Odunze","Bhayshul Tuten"],
    "Round 6":  ["Parker Washington","Christian Watson","Carnell Tate","Mike Evans"],
    "Round 7":  ["Justin Herbert","Tucker Kraft"],
    "Round 8":  ["Tucker Kraft","Sam LaPorta","Michael Wilson"],
    "Round 9":  ["J.K. Dobbins","Michael Pittman Jr.","Kenneth Gainwell","Josh Downs"],
    "Round 10": ["Matthew Golden","George Kittle","Tyler Shough"],
    "Round 11": ["KC Concepcion","Aaron Jones Sr.","Isaiah Likely"],
}
UNDERVALUED = [
    {"name":"Javonte Williams","pos":"RB","proj_rank":"RB18","adp":"4.01","team":"DAL",
     "bullets":["7th easiest SOS for 2026","Improved offense & defense · no backfield competition"]},
    {"name":"Omarion Hampton","pos":"RB","proj_rank":"RB9","adp":"2.03","team":"LAC",
     "bullets":["McDaniel's produced a top-3 fantasy RB each of the last 3 years","Improved O-line · prime scheme","Averaged 20+ pts/game before injury"]},
    {"name":"Rome Odunze","pos":"WR","proj_rank":"WR27","adp":"5.09","team":"CHI",
     "bullets":["Injured mid-season — depressed ADP","WR7 in expected PPG · 9th in Snap%"]},
    {"name":"Parker Washington","pos":"WR","proj_rank":"WR35","adp":"7.03","team":"JAC",
     "bullets":["OTA WR1 · Chris Godwin slot role","Jags' leader in receptions & targets","12th best YPRR at 2.57 yards"]},
    {"name":"Emeka Egbuka","pos":"WR","proj_rank":"WR20","adp":"4.06","team":"TB",
     "bullets":["Lowest catchable target % — massive upside","9th in targets · 2nd in deep targets"]},
    {"name":"Cam Skattebo","pos":"RB","proj_rank":"RB20","adp":"4.09","team":"NYG",
     "bullets":["John Harbaugh's run-first scheme — massive upgrade","No backfield competition"]},
]

# ── DATA LOADING ──────────────────────────────────────────────────────────────
POS_FILES = {"QB":"qb_stats.csv","RB":"rb_stats.csv","WR":"wr_stats.csv","TE":"te_stats.csv"}

def _read(path):
    return pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()

def load_year(year):
    d = os.path.join(DATA_DIR, str(year))
    out = {}
    for pos, f in POS_FILES.items():
        out[pos] = _read(os.path.join(d, f))
    out["SOS"] = _read(os.path.join(d, "sos_by_team.csv"))
    out["ANALYTICS"] = _read(os.path.join(d, "team_analytics.csv"))
    return out

def load_2026():
    b = os.path.join(DATA_DIR, "2026")
    return (_read(os.path.join(b, "master_rankings.csv")),
            _read(os.path.join(b, "sos_2026.csv")),
            _read(os.path.join(b, "flock_live_rankings.csv")))

master, sos_2026, flock_live = load_2026()
league_rosters = _read(os.path.join(DATA_DIR, "2026", "league_rosters.csv"))
sleeper_rosters = _read(os.path.join(DATA_DIR, "2026", "sleeper_rosters.csv"))
league_matchups = _read(os.path.join(DATA_DIR, "2026", "league_matchups.csv"))
league_projections = _read(os.path.join(DATA_DIR, "2026", "league_projections.csv"))
sos_playoffs = _read(os.path.join(DATA_DIR, "2026", "sos_playoffs.csv"))
player_projections = _read(os.path.join(DATA_DIR, "2026", "player_projections.csv"))
player_proj_priors = _read(os.path.join(DATA_DIR, "2026", "player_proj_priors.csv"))
live_stats = _read(os.path.join(DATA_DIR, "2026", "live_player_stats.csv"))
data_2025 = load_year(2025)
data_2024 = load_year(2024)

def get_data(season): return data_2025 if int(season) == 2025 else data_2024

# ── STAT TABLE PREP ───────────────────────────────────────────────────────────
def prep_position_df(df, pos):
    """Return a trimmed, display-ready dataframe for a position's PPR rankings table."""
    if df.empty:
        return df
    d = df.copy()
    def col(name):
        return d[name].fillna(0) if name in d.columns else 0
    if pos == "QB":
        d["total_tds"] = col("passing_tds") + col("rushing_tds")
        keep = ["player_display_name", "recent_team", "games", "fantasy_points_ppr",
                "fppg_ppr", "passing_yards", "total_tds", "interceptions"]
    else:
        d["total_yards"] = col("rushing_yards") + col("receiving_yards")
        d["total_tds"] = col("rushing_tds") + col("receiving_tds")
        keep = ["player_display_name", "recent_team", "games", "fantasy_points_ppr",
                "fppg_ppr", "total_yards", "total_tds"]
    keep = [c for c in keep if c in d.columns]
    d = d[keep].sort_values("fantasy_points_ppr", ascending=False).reset_index(drop=True)
    d.insert(0, "rk", d.index + 1)
    d["fantasy_points_ppr"] = d["fantasy_points_ppr"].round(1)
    d["fppg_ppr"] = d["fppg_ppr"].round(1)
    return d

def prep_overall_df(data):
    """Combine QB/RB/WR/TE into one all-positions table ranked by total fantasy points."""
    def col0(frame, name):
        return frame[name].fillna(0) if name in frame.columns else pd.Series(0, index=frame.index)

    frames = []
    for pos in ["QB", "RB", "WR", "TE"]:
        d = data.get(pos)
        if d is None or d.empty:
            continue
        dd = d.copy()
        dd["total_yards"] = col0(dd, "passing_yards") + col0(dd, "rushing_yards") + col0(dd, "receiving_yards")
        dd["total_tds"] = col0(dd, "passing_tds") + col0(dd, "rushing_tds") + col0(dd, "receiving_tds")
        dd["position"] = pos
        keep = [c for c in ["player_display_name", "recent_team", "position", "games",
                             "fantasy_points_ppr", "fppg_ppr", "total_yards", "total_tds"] if c in dd.columns]
        frames.append(dd[keep])

    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    out = out.sort_values("fantasy_points_ppr", ascending=False).reset_index(drop=True)
    out.insert(0, "rk", out.index + 1)
    out["fantasy_points_ppr"] = out["fantasy_points_ppr"].round(1)
    out["fppg_ppr"] = out["fppg_ppr"].round(1)
    return out

# ── AG GRID HELPERS ───────────────────────────────────────────────────────────
DGRID = {"suppressMovableColumns": True, "suppressCellFocus": True, "animateRows": False}
DCOL  = {"sortable": True, "resizable": True, "filter": False, "suppressMenu": True,
         "cellDataType": False, "cellStyle": {"color": TEXT}}

def make_grid(gid, records, col_defs, height=560):
    return dag.AgGrid(id=gid, rowData=records, columnDefs=col_defs,
                       defaultColDef=DCOL, dashGridOptions=DGRID,
                       dangerously_allow_code=True,
                       className="ag-theme-alpine-dark",
                       style={"height": f"{height}px", "width": "100%"})

def heat_style(col, invert=False):
    sign = "1-" if invert else ""
    return {"function": f"""(function(p){{
        var v=parseFloat(p.value); if(isNaN(v)) return {{}};
        var all=p.api.getRenderedNodes().map(n=>parseFloat(n.data['{col}'])).filter(x=>!isNaN(x));
        var mn=Math.min(...all), mx=Math.max(...all);
        var r=(v-mn)/((mx-mn)||1); r=({sign}Math.max(0,Math.min(1,r)));
        var red=Math.round(210*(1-r)), grn=Math.round(160*r+50);
        return {{color:'rgb('+red+','+grn+',90)',fontWeight:'700'}};
    }})(params)"""}

def heat_style_avg(avg, spread, invert=False):
    """Diverging red→yellow→green gradient centered on a fixed league-average value
    (rather than the min/max of the visible rows). Green = above average (good),
    red = below average (bad); pass invert=True to flip that direction.

    NOTE: dash-ag-grid's dangerously_allow_code sandbox only supports a single
    top-level expression for cellStyle (no var/if statements — only one bare
    expression, or an IIFE whose body is a single `return <expr>;`), and it does
    not expose parseFloat. So this must (a) be written as one nested-ternary
    expression with the average/spread/sub-terms inlined as literals, and
    (b) receive params.value as a raw number — callers must NOT pre-format the
    field's value as a "41.6%" string; format for display via valueFormatter
    instead, since cellStyle sees the raw (unformatted) value."""
    spread = spread or 1
    sign = "-1*" if invert else ""
    d = f"Math.max(-1,Math.min(1,({sign}(params.value-{avg}))/{spread}))"
    t1 = f"({d}+1)"
    t2 = d
    expr = (
        f"({d} < 0) ? "
        f"{{'color':'rgb(224,'+Math.round(91+105*{t1})+','+Math.round(91-15*{t1})+')','fontWeight':'700'}}"
        f" : "
        f"{{'color':'rgb('+Math.round(224-150*{t2})+',196,'+Math.round(76+44*{t2})+')','fontWeight':'700'}}"
    )
    return {"function": expr}

def pos_style_js():
    c = POS_C
    order = ["QB", "RB", "WR", "TE", "DST", "K"]
    parts = [f"params.value=='{p}' ? {{'color':'{c.get(p, TEXT)}','fontWeight':'700'}} :" for p in order]
    return {"function": " ".join(parts) + f" {{'color':'{TEXT}','fontWeight':'700'}}"}

def pos_rank_style_js():
    """Colors "Consensus Pos Rank" values like 'RB1'/'WR12' by the position prefix."""
    c = POS_RANK_C
    parts = [f"params.value.indexOf('{p}')==0 ? {{'color':'{c[p]}','fontWeight':'700'}} :" for p in ["RB", "WR", "TE", "QB"]]
    return {"function": " ".join(parts) + " {}"}

def stat_table_grid(gid, df, height=600):
    rn = df.rename(columns=COL_LABELS)
    defs = []
    for c in rn.columns:
        d = {"field": c, "headerName": c, "sortable": True, "resizable": True, "flex": 1, "minWidth": 100}
        if c == "rk":
            d.update({"headerName": "#", "pinned": "left", "width": 56, "minWidth": 56, "flex": 0, "sortable": True,
                       "cellStyle": {"color": TFAINT, "fontFamily": FONT_MONO}})
        elif c == "Player":
            d.update({"pinned": "left", "width": 200, "minWidth": 200, "flex": 0,
                      "cellStyle": {"fontWeight": "700", "color": ACCENT, "cursor": "pointer", "textDecoration": "underline"}})
        elif c == "Team":
            d.update({"width": 90, "minWidth": 90, "flex": 0, "cellStyle": {"color": TDIM, "fontFamily": FONT_MONO, "fontWeight": "600"}})
        elif c in ("Total PPR", "FPPG"):
            d["cellStyle"] = heat_style(c)
        defs.append(d)
    return make_grid(gid, rn.to_dict("records"), defs, height)

# ── UI HELPERS ────────────────────────────────────────────────────────────────
def sec(txt, sub=None, mt=0):
    kids = [html.Div(txt, className="sec-label")]
    if sub:
        kids.append(html.Div(sub, className="sec-sub"))
    return html.Div(kids, style={"marginTop": f"{mt}px"})

def stat_card(val, lbl):
    return html.Div([html.Div(str(val), className="card-val"), html.Div(lbl, className="card-lbl")],
                     className="stat-card")

def tab_style(sel=False):
    return {"fontFamily": FONT_HEAD, "fontSize": "12.5px", "fontWeight": "600", "letterSpacing": ".02em",
            "color": ACCENT if sel else TDIM, "padding": "11px 16px", "border": "none",
            "borderBottom": f"2px solid {ACCENT}" if sel else "2px solid transparent",
            "background": "transparent", "cursor": "pointer", "whiteSpace": "nowrap"}

def ctrl(label, child):
    return html.Div([html.Div(label, className="ctrl-lbl"), child])

def dd_style(width="140px"):
    return {"width": width, "fontSize": "12.5px"}

def empty_msg(msg="No data available yet — run the data pipeline first."):
    return html.Div(msg, style={"color": TFAINT, "fontSize": "12.5px", "padding": "40px", "textAlign": "center"})

# ── LAYOUT ────────────────────────────────────────────────────────────────────
_ts = lambda: tab_style(False)
_tsa = lambda: tab_style(True)

app.layout = html.Div([
    html.Div([
        # Header
        html.Div([
            html.Div([
                html.Span("FANTASY", style={"color": TEXT}),
                html.Span("EDGE", style={"color": ACCENT}),
            ], style={"fontFamily": FONT_HEAD, "fontSize": "1.9rem", "fontWeight": "800", "letterSpacing": "-.02em"}),
            html.Div("NFL player analytics & rankings", style={"fontSize": "12.5px", "color": TFAINT, "marginTop": "2px"}),
        ], style={"padding": "24px 0 18px"}),

        # Season selector
        dcc.RadioItems(id="season",
            options=[{"label": "2026", "value": "2026"}, {"label": "2025", "value": "2025"}, {"label": "2024", "value": "2024"}],
            value="2026", inline=True, inputStyle={"display": "none"},
            labelStyle={"display": "inline-flex"},
            style={"marginBottom": "16px"}),
        html.Div(id="season-pills", style={"display": "flex", "gap": "8px", "marginBottom": "18px"}),

        html.Div(id="badge", style={"marginBottom": "14px"}),
        html.Div(id="stat-cards", style={"display": "flex", "gap": "10px", "marginBottom": "18px"}),

        # 2026 view
        html.Div(id="v2026", children=[
            dcc.Tabs(id="t2026", value="rankings26", children=[
                dcc.Tab(label="Pre-Draft Rankings", value="rankings26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Live Rankings", value="liverankings26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Trade Analyzer", value="trade26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Draft Sim", value="draftsim26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="SOS", value="sos26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Sleeper League", value="sleeper26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="ESPN League", value="rosters26", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Draft Notes", value="draft", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Coaching", value="coaching", style=_ts(), selected_style=_tsa()),
            ], colors={"border": BORDER, "primary": ACCENT, "background": "transparent"},
               style={"borderBottom": f"1px solid {BORDER}"}),
            dcc.Store(id="rankings26-pos", data="Overall"),
            dcc.Store(id="liverankings26-pos", data="Overall"),
            html.Div(id="c2026", style={"paddingTop": "18px"}),
        ]),

        # Historical view (2025 / 2024)
        html.Div(id="vhist", style={"display": "none"}, children=[
            dcc.Tabs(id="thist", value="qb-h", children=[
                dcc.Tab(label="Overall", value="overall-h", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="QB", value="qb-h", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="RB", value="rb-h", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="WR", value="wr-h", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="TE", value="te-h", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="Team Splits", value="splits", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="SOS", value="sos-h", style=_ts(), selected_style=_tsa()),
                dcc.Tab(label="O-Line", value="oline-h", style=_ts(), selected_style=_tsa()),
            ], colors={"border": BORDER, "primary": ACCENT, "background": "transparent"},
               style={"borderBottom": f"1px solid {BORDER}"}),
            html.Div(id="chist", style={"paddingTop": "18px"}),
        ]),

    ], className="app-shell", style={"padding": "0 24px 60px"}),

    # Player profile modal
    html.Div(id="player-modal-overlay", style={"display": "none"}, children=[
        html.Div([
            html.Button("×", id="modal-close-btn", n_clicks=0, style={
                "position": "absolute", "top": "12px", "right": "16px", "background": "transparent",
                "border": "none", "color": TDIM, "fontSize": "1.6rem", "cursor": "pointer", "lineHeight": "1"}),
            html.Div(id="player-modal-body"),
        ], style={"background": SURF, "border": f"1px solid {BORDER}", "borderRadius": "12px",
                   "padding": "28px", "maxWidth": "760px", "width": "92%", "maxHeight": "85vh",
                   "overflowY": "auto", "position": "relative"}),
    ]),

    # Playoff Scenarios modal (ESPN + Sleeper league tabs)
    html.Div(id="ps-overlay", style={"display": "none"}, children=[
        html.Div([
            html.Button("×", id="ps-close", n_clicks=0, className="ps-x"),
            html.Div(id="ps-body"),
        ], className="ps-modal"),
    ]),

    # Draft Sim state — list of drafted player names, persists across tab/season switches
    dcc.Store(id="draftsim-store", storage_type="session", data=[]),
    # Trade Analyzer state — {"A": [ranks], "B": [ranks]}, persists across tab switches
    dcc.Store(id="trade-store", storage_type="session", data={"A": [], "B": []}),

], style={"minHeight": "100vh", "background": BG})

# ── SEASON PILLS + TOGGLE ─────────────────────────────────────────────────────
@app.callback(Output("season-pills", "children"), Input("season", "value"))
def render_pills(s):
    opts = ["2026", "2025", "2024"]
    return [html.Button(o, id={"type": "season-pill", "index": o}, n_clicks=0,
                         className=f"season-pill{' sel' if o == s else ''}") for o in opts]

@app.callback(Output("season", "value"),
              Input({"type": "season-pill", "index": "2026"}, "n_clicks"),
              Input({"type": "season-pill", "index": "2025"}, "n_clicks"),
              Input({"type": "season-pill", "index": "2024"}, "n_clicks"),
              prevent_initial_call=True)
def pick_season(a, b, c):
    trig = ctx.triggered_id
    if trig: return trig["index"]
    return "2026"

@app.callback(Output("rankings26-pos", "data"),
              Input({"type": "rankpos-pill", "scope": "rankings26", "index": ALL}, "n_clicks"),
              prevent_initial_call=True)
def pick_rankings26_pos(_):
    trig = ctx.triggered_id
    if trig: return trig["index"]
    return "Overall"

@app.callback(Output("liverankings26-pos", "data"),
              Input({"type": "rankpos-pill", "scope": "liverankings26", "index": ALL}, "n_clicks"),
              prevent_initial_call=True)
def pick_liverankings26_pos(_):
    trig = ctx.triggered_id
    if trig: return trig["index"]
    return "Overall"

@app.callback(
    Output("v2026", "style"), Output("vhist", "style"),
    Output("badge", "children"), Output("stat-cards", "children"),
    Input("season", "value"),
)
def toggle_season(s):
    if s == "2026":
        badge = html.Span("2026 · PRESEASON CONSENSUS RANKINGS", className="badge")
        return {"display": "block"}, {"display": "none"}, badge, []
    badge = html.Span(f"{s} · REGULAR SEASON STATS", className="badge")
    data = get_data(s)
    cards = [stat_card(len(data[p]) if not data[p].empty else 0, lbl)
             for p, lbl in [("QB", "Quarterbacks"), ("RB", "Running Backs"), ("WR", "Wide Receivers"), ("TE", "Tight Ends")]]
    return {"display": "none"}, {"display": "block"}, badge, cards

# ── 2026 TABS ─────────────────────────────────────────────────────────────────
POS_TOGGLE_OPTS = ["Overall", "QB", "RB", "WR", "TE"]
POS_TOGGLE_LABELS = {"Overall": "Overall", "QB": "Quarterbacks", "RB": "Running Backs",
                      "WR": "Wide Receivers", "TE": "Tight Ends"}

def pos_toggle_row(scope, current):
    return html.Div([
        html.Button(o, id={"type": "rankpos-pill", "scope": scope, "index": o}, n_clicks=0,
                    className=f"season-pill{' sel' if o == current else ''}")
        for o in POS_TOGGLE_OPTS
    ], style={"display": "flex", "gap": "8px", "marginBottom": "16px"})

def render_rankings_grid(scope, df, pos_value, title, sub_overall, sub_pos):
    if df.empty: return empty_msg()
    d = df.copy()
    if pos_value != "Overall" and "position" in d.columns:
        d = d[d["position"] == pos_value]
    if pos_value == "Overall":
        keep = [c for c in ["consensus_rank", "player", "position", "team", "consensus_pos_rank"] if c in d.columns]
        extra_rename = {"Pos": "Position"}
    else:
        keep = [c for c in ["consensus_rank", "player", "team", "consensus_pos_rank"] if c in d.columns]
        extra_rename = {}
    d = d[keep].sort_values("consensus_rank")
    rn = d.rename(columns=COL_LABELS).rename(columns={"Consensus Rank": "Rank", "Pos Rank": "Consensus Pos Rank", **extra_rename})
    defs = []
    for c in rn.columns:
        dcol = {"field": c, "headerName": c, "sortable": True, "resizable": True, "flex": 1, "minWidth": 100}
        if c == "Player":
            dcol.update({"pinned": "left", "width": 200, "minWidth": 200, "flex": 0, "cellStyle": {"fontWeight": "700", "color": TEXT}})
            if scope == "liverankings26":   # names open the stats popup
                dcol["cellStyle"] = {"fontWeight": "700", "color": ACCENT, "cursor": "pointer", "textDecoration": "underline"}
        if c == "Rank": dcol.update({"width": 70, "minWidth": 70, "flex": 0, "cellStyle": {"color": TFAINT, "fontFamily": FONT_MONO}})
        if c == "Position": dcol.update({"width": 90, "minWidth": 90, "flex": 0, "cellStyle": pos_style_js()})
        if c == "Consensus Pos Rank": dcol.update({"cellStyle": pos_rank_style_js()})
        defs.append(dcol)
    label = POS_TOGGLE_LABELS[pos_value]
    sub = sub_overall if pos_value == "Overall" else sub_pos
    return html.Div([
        pos_toggle_row(scope, pos_value),
        sec(f"{title} · {label}", sub=sub),
        make_grid({"type": "live-grid", "index": 0} if scope == "liverankings26" else f"g-{scope}",
                  rn.fillna("—").to_dict("records"), defs, 600),
    ])

# ── TRADE ANALYZER ────────────────────────────────────────────────────────────
# Values come from Dylan's Live Rankings (overall rank, all positions together).
# League format is fixed: 12-team PPR, 1QB/2RB/2WR/1TE/1FLEX/K/DST, 7 bench.
#
#   value(rank) = 10000 · e^(-TRADE_K · (rank − 1))
#
# Anti-stacking: on each side the best player counts in full; every extra player
# only counts for the part of his value above replacement level (≈ the 170th
# player, roughly what's rostered in this league format), and that surplus is
# discounted geometrically (×0.33, ×0.11, ×0.036 …). So a package can never be
# worth more than ~1.5× its best player, no matter how many pieces are piled on.
TRADE_K         = 0.022
TRADE_DEPTH     = 0.33
TRADE_REPL_RANK = 170
TRADE_BANDS     = [(5, 0), (15, 1), (30, 2)]   # (max % diff, meter level); above 30% = level 3

def trade_value(rank):
    return 10000 * math.exp(-TRADE_K * (int(rank) - 1))

TRADE_REPL_VALUE = trade_value(TRADE_REPL_RANK)

def trade_side_breakdown(ranks):
    """Return ([(rank, raw, counted)], total) for one side, best player first."""
    vals = sorted(((r, trade_value(r)) for r in ranks), key=lambda x: -x[1])
    out, total = [], 0.0
    for i, (r, v) in enumerate(vals):
        counted = v if i == 0 else max(0.0, v - TRADE_REPL_VALUE) * TRADE_DEPTH ** i
        out.append((r, v, counted))
        total += counted
    return out, total

def trade_side_total(ranks):
    return trade_side_breakdown(ranks)[1]

def trade_verdict(a, b):
    hi = max(a, b)
    pct = abs(a - b) / hi * 100 if hi else 0.0
    level = 3
    for cap, lvl in TRADE_BANDS:
        if pct <= cap:
            level = lvl
            break
    winner = "A" if a > b else "B"
    text = {0: "Fair trade",
            1: f"Fair · slight edge to Side {winner}",
            2: f"Favors Side {winner}",
            3: f"Robbery · Side {winner} wins"}[level]
    return pct, level, winner, text

def _live_lookup():
    if flock_live.empty: return {}
    return {int(r["consensus_rank"]): r for r in flock_live.to_dict("records")}

TRADE_LEVEL_C = {0: GREEN, 1: ACCENT2, 2: "#fb923c", 3: RED}

def _trade_player_options():
    opts = []
    for r in flock_live.sort_values("consensus_rank").to_dict("records"):
        # Plain-text labels: Dash 4's dropdown throws renderer errors when component labels are
        # combined with a value that gets reset after each pick.
        opts.append({"label": f"{r['player']} · {r['consensus_pos_rank']} · #{int(r['consensus_rank'])}",
                     "value": int(r["consensus_rank"]),
                     "search": f"{r['player']} {r['consensus_pos_rank']} {r.get('team', '')}"})
    return opts

def render_trade_analyzer():
    if flock_live.empty: return empty_msg()
    opts = _trade_player_options()
    def side_picker(side):
        return html.Div([
            html.Div(f"ADD TO SIDE {side}", style={"fontSize": "11px", "fontWeight": "700", "color": TDIM,
                                                   "letterSpacing": ".08em", "marginBottom": "8px"}),
            # Single-select "add player" search: it clears itself after each pick, so the
            # search box always re-opens focused and ready to type.
            dcc.Dropdown(id=f"trade-add-{side.lower()}", options=opts, value=None, multi=False,
                         searchable=True, clearable=False, placeholder="Search players to add…"),
        ], style={"flex": "1", "minWidth": "280px"})
    return html.Div([
        html.Div([
            sec("2026 Trade Analyzer",
                sub="Valued off your Live Rankings by overall rank · 12-team PPR · 1QB/2RB/2WR/1TE/1FLEX · "
                    "stacking lesser players doesn't add up to a star."),
            html.Button("Reset Trade", id="trade-reset", n_clicks=0, style={
                "background": SURF2, "border": f"1px solid {BORDER}", "color": TEXT,
                "borderRadius": "8px", "padding": "9px 16px", "fontSize": "12.5px", "fontWeight": "600",
                "cursor": "pointer", "whiteSpace": "nowrap", "height": "fit-content", "marginTop": "2px"}),
        ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "flex-start", "gap": "16px"}),
        html.Div([side_picker("A"), side_picker("B")], style={"display": "flex", "gap": "18px", "flexWrap": "wrap"}),
        html.Div(id="trade-result", style={"marginTop": "22px"}),
    ])

def _trade_meter(level, winner):
    segs = []
    for side, order in (("A", [3, 2, 1]), ("B", [1, 2, 3])):
        for n in order:
            lit = level >= n and side == winner
            segs.append(html.Div(style={"flex": "1", "height": "10px", "borderRadius": "4px",
                                        "background": TRADE_LEVEL_C[level] if lit else BORDER}))
        if side == "A":
            segs.append(html.Div(style={"width": "10px", "height": "10px", "borderRadius": "50%",
                                        "background": GREEN if level == 0 else BORDER}))
    return html.Div(segs, style={"display": "flex", "gap": "6px", "alignItems": "center"})

def _trade_side_card(side, ranks, lookup):
    rows, total = trade_side_breakdown(ranks) if ranks else ([], 0.0)
    items = []
    for i, (r, raw, counted) in enumerate(rows):
        p = lookup.get(r, {})
        pos = str(p.get("position", ""))
        note = "full value" if i == 0 else f"depth piece · {round(counted / raw * 100) if raw else 0}% counted"
        items.append(html.Div([
            html.Div([
                html.Div(p.get("player", "?"), style={"fontWeight": "700", "fontSize": "13.5px"}),
                html.Div([
                    html.Span(p.get("consensus_pos_rank", ""), style={"color": POS_C.get(pos, TEXT), "fontWeight": "700", "marginRight": "8px"}),
                    html.Span(f"#{r} overall · {p.get('team', '')}", style={"color": TFAINT}),
                ], style={"fontSize": "11.5px", "marginTop": "2px"}),
            ], style={"flex": "1"}),
            html.Div([
                html.Div(f"{counted:,.0f}", style={"fontFamily": FONT_MONO, "fontWeight": "700", "fontSize": "14px",
                                                    "color": TEXT if i == 0 else TDIM}),
                html.Div(note, style={"fontSize": "10.5px", "color": TFAINT, "marginTop": "2px"}),
            ], style={"textAlign": "right"}),
            html.Button("✕", id={"type": "trade-rm", "side": side, "index": r}, n_clicks=0,
                        title="Remove from trade", className="trade-rm-btn"),
        ], style={"display": "flex", "alignItems": "center", "gap": "14px",
                  "padding": "10px 0", "borderBottom": f"1px solid {BORDER}"}))
    if not items:
        items = [html.Div("No players yet — search above to add.", style={
            "color": TFAINT, "fontSize": "12.5px", "padding": "18px 0", "textAlign": "center",
            "borderBottom": f"1px solid {BORDER}"})]
    return html.Div([
        html.Div(f"SIDE {side} RECEIVES", style={"fontSize": "11px", "fontWeight": "700", "color": TDIM,
                                                 "letterSpacing": ".08em", "marginBottom": "4px"}),
        *items,
        html.Div([html.Span("Trade value", style={"color": TDIM, "fontSize": "12px", "fontWeight": "600"}),
                  html.Span(f"{total:,.0f}", style={"fontFamily": FONT_MONO, "fontWeight": "800", "fontSize": "18px", "color": ACCENT})],
                 style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "paddingTop": "12px"}),
    ], style={"flex": "1", "minWidth": "280px", "background": SURF, "border": f"1px solid {BORDER}",
              "borderRadius": "10px", "padding": "16px 18px"})

def _trade_balance(short_side, a, b, lookup, n=3):
    """Players that, added to the short side, bring the trade closest to even."""
    used = set(a) | set(b)
    base_short, other = (a, b) if short_side == "A" else (b, a)
    other_total = trade_side_total(other)
    cands = []
    for r in lookup:
        if r in used: continue
        new_total = trade_side_total(list(base_short) + [r])
        cands.append((abs(new_total - other_total) / max(new_total, other_total), r))
    cands.sort()
    return [r for _, r in cands[:n]]

@app.callback(Output("trade-result", "children"), Input("trade-store", "data"),
              Input("trade-add-a", "id"))   # 2nd input makes it re-render when the tab is reopened
def render_trade_result(store, _):
    store = store or {}
    a = [int(x) for x in store.get("A", [])]
    b = [int(x) for x in store.get("B", [])]
    lookup = _live_lookup()
    a = [r for r in a if r in lookup]
    b = [r for r in b if r in lookup]
    cards = html.Div([_trade_side_card("A", a, lookup), _trade_side_card("B", b, lookup)],
                     style={"display": "flex", "gap": "16px", "flexWrap": "wrap"})
    if not a or not b:
        return [html.Div("Add players to both sides to see the verdict.",
                         style={"color": TFAINT, "fontSize": "12.5px", "padding": "22px", "textAlign": "center",
                                "border": f"1px dashed {BORDER}", "borderRadius": "10px", "marginBottom": "16px"}),
                cards]
    ta, tb = trade_side_total(a), trade_side_total(b)
    pct, level, winner, text = trade_verdict(ta, tb)
    verdict = html.Div([
        html.Div([
            html.Span("SIDE A", style={"color": TDIM, "fontSize": "11px", "fontWeight": "700", "letterSpacing": ".08em"}),
            html.Span(text, style={"color": TRADE_LEVEL_C[level], "fontWeight": "800", "fontSize": "16px"}),
            html.Span("SIDE B", style={"color": TDIM, "fontSize": "11px", "fontWeight": "700", "letterSpacing": ".08em"}),
        ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "10px"}),
        _trade_meter(level, winner),
        html.Div(f"{pct:.1f}% value difference", style={"textAlign": "center", "color": TFAINT, "fontSize": "11.5px",
                                                        "marginTop": "8px", "fontFamily": FONT_MONO}),
    ], style={"background": SURF, "border": f"1px solid {BORDER}", "borderRadius": "10px", "padding": "16px 18px",
              "marginBottom": "16px"})

    kids = [verdict, cards]
    if level > 0:
        short = "B" if winner == "A" else "A"
        picks = _trade_balance(short, a, b, lookup)
        btns = []
        for r in picks:
            p = lookup.get(r, {})
            pos = str(p.get("position", ""))
            btns.append(html.Button([
                html.Span(p.get("player", "?"), style={"fontWeight": "700", "color": TEXT, "marginRight": "8px"}),
                html.Span(p.get("consensus_pos_rank", ""), style={"color": POS_C.get(pos, TEXT), "fontWeight": "700", "marginRight": "6px"}),
                html.Span(f"#{r}", style={"color": TFAINT, "fontFamily": FONT_MONO}),
            ], id={"type": "trade-bal", "side": short, "index": r}, n_clicks=0, className="toggle-btn",
               style={"fontSize": "12.5px"}))
        kids.append(html.Div([
            html.Div(f"BALANCE · add one of these to Side {short} to even it out", style={
                "fontSize": "11px", "fontWeight": "700", "color": ACCENT2, "letterSpacing": ".08em", "marginBottom": "10px"}),
            html.Div(btns, style={"display": "flex", "flexWrap": "wrap", "gap": "4px"}),
        ], style={"marginTop": "16px", "background": SURF, "border": f"1px solid {BORDER}", "borderRadius": "10px",
                  "padding": "16px 18px"}))
    return kids

@app.callback(Output("trade-store", "data"),
              Output("trade-add-a", "value"), Output("trade-add-b", "value"),
              Input("trade-add-a", "value"), Input("trade-add-b", "value"),
              Input("trade-reset", "n_clicks"),
              Input({"type": "trade-rm", "side": ALL, "index": ALL}, "n_clicks"),
              Input({"type": "trade-bal", "side": ALL, "index": ALL}, "n_clicks"),
              State("trade-store", "data"),
              prevent_initial_call=True)
def update_trade(add_a, add_b, _reset, _rm, _bal, store):
    trig = ctx.triggered_id
    val = ctx.triggered[0].get("value") if ctx.triggered else None
    if trig is None or not val:          # ignore component creation / cleared dropdowns
        return no_update, no_update, no_update
    store = {"A": list((store or {}).get("A", [])), "B": list((store or {}).get("B", []))}
    if trig == "trade-reset":
        return {"A": [], "B": []}, None, None
    if trig in ("trade-add-a", "trade-add-b"):
        side = "A" if trig == "trade-add-a" else "B"
        r = int(val)
        other = "B" if side == "A" else "A"
        if r in store[other]: store[other].remove(r)   # a player can only be on one side
        if r not in store[side]: store[side].append(r)
        return store, None, None
    if isinstance(trig, dict) and trig.get("type") == "trade-rm":
        store[trig["side"]] = [x for x in store[trig["side"]] if x != trig["index"]]
        return store, no_update, no_update
    if isinstance(trig, dict) and trig.get("type") == "trade-bal":
        if trig["index"] not in store[trig["side"]]: store[trig["side"]].append(trig["index"])
        return store, no_update, no_update
    return no_update, no_update, no_update

# ── LEAGUE ROSTERS (ESPN · ASU 26) ────────────────────────────────────────────
# Rosters imported from ESPN into data/2026/league_rosters.csv. Every player is valued
# with the same curve as the Trade Analyzer (your Live Rankings, overall rank).
#  · Team value = best legal starting lineup (1QB/2RB/2WR/1TE/1FLEX) at full value
#                 + bench depth at a steep discount (bench can't score for you).
#  · Room rank   = each position group's weighted value (starters count most), ranked 1–12.
MY_OWNER = "Dylan Lee"                 # ESPN (ASU 26)
MY_OWNERS = {"Dylan Lee", "dylannn21"}  # ESPN + Sleeper handles
# Per-league lineup settings. ESPN ASU 26: 12 teams, 1 FLEX, 7 bench.
# Sleeper The League '26: 10 teams, 2 FLEX, 5 bench (full PPR).
LEAGUE_CFG = {
    "espn":    {"flex": 1, "bench_w": [0.35, 0.25, 0.18, 0.12, 0.08, 0.05, 0.03]},
    "sleeper": {"flex": 2, "bench_w": [0.35, 0.25, 0.18, 0.12, 0.08]},
}
ROOM_W = {"QB": [1, .15], "RB": [1, 1, .5, .25, .1], "WR": [1, 1, .6, .3, .15, .05], "TE": [1, .15]}
ROOM_TIERS = {"QB": (6, 12), "RB": (12, 24), "WR": (12, 30), "TE": (6, 12)}   # (green ≤, yellow ≤)
ROSTER_SLOT_TAG = {"IR": "IR"}

def _name_key(n):
    n = str(n).lower().replace(".", "").replace("'", "").replace("-", " ")
    n = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n)
    return " ".join(n.split())

NAME_ALIAS = {"kenny gainwell": "kenneth gainwell"}

def _live_name_index():
    idx = {}
    if flock_live.empty: return idx
    for r in flock_live.to_dict("records"):
        idx.setdefault(_name_key(r["player"]), []).append(r)
    return idx

def _match_live(name, idx):
    k = _name_key(name)
    hits = idx.get(NAME_ALIAS.get(k, k), [])
    if not hits: return None
    with_team = [h for h in hits if str(h.get("team", "-")) not in ("-", "", "nan")]
    return sorted(with_team or hits, key=lambda h: int(h["consensus_rank"]))[0]

def build_league_model(rosters=None, league="espn"):
    rosters = league_rosters if rosters is None else rosters
    cfg = LEAGUE_CFG[league]
    if rosters.empty or flock_live.empty: return [], []
    idx = _live_name_index()
    teams = {}
    rostered = set()
    for r in rosters.to_dict("records"):
        t = teams.setdefault(int(r["team_id"]), {
            "id": int(r["team_id"]), "name": r["team_name"], "owner": r["owner"], "record": r["record"],
            "pf": float(r["points_for"]), "pa": float(r["points_against"]), "players": []})
        pos = r["position"]
        if pos not in ("QB", "RB", "WR", "TE"): continue
        m = _match_live(r["player"], idx)
        rank = int(m["consensus_rank"]) if m is not None else None
        if rank: rostered.add(rank)
        t["players"].append({
            "name": m["player"] if m is not None else r["player"], "pos": pos, "slot": r["lineup_slot"],
            "rank": rank, "pos_rank": m["consensus_pos_rank"] if m is not None else "NR",
            "pos_num": int(str(m["consensus_pos_rank"])[len(pos):]) if m is not None else 999,
            "value": trade_value(rank) if rank else 0.0})
    for t in teams.values():
        ps = sorted(t["players"], key=lambda p: -p["value"])
        starters, used = [], set()
        def take(pos_set, n):
            for p in ps:
                if n == 0: break
                if id(p) in used or p["pos"] not in pos_set: continue
                used.add(id(p)); starters.append(p); n -= 1
        take({"QB"}, 1); take({"RB"}, 2); take({"WR"}, 2); take({"TE"}, 1); take({"RB", "WR", "TE"}, cfg["flex"])
        bench = [p for p in ps if id(p) not in used]
        contrib = {"QB": 0.0, "RB": 0.0, "WR": 0.0, "TE": 0.0}
        for p in starters: contrib[p["pos"]] += p["value"]
        for w, p in zip(cfg["bench_w"], bench): contrib[p["pos"]] += p["value"] * w
        t["contrib"] = contrib
        t["value"] = sum(contrib.values())
        t["room_score"] = {}
        for pos, ws in ROOM_W.items():
            vals = [p["value"] for p in ps if p["pos"] == pos]
            t["room_score"][pos] = sum(v * w for v, w in zip(vals, ws))
        t["rooms"] = {pos: sorted([p for p in ps if p["pos"] == pos], key=lambda p: (p["rank"] or 9999))
                      for pos in ROOM_W}
    tl = sorted(teams.values(), key=lambda t: -t["value"])
    for pos in ROOM_W:
        for i, t in enumerate(sorted(tl, key=lambda t: -t["room_score"][pos]), 1):
            t.setdefault("room_rank", {})[pos] = i
    waivers = [r for r in flock_live.sort_values("consensus_rank").to_dict("records")
               if int(r["consensus_rank"]) not in rostered and r["position"] in ROOM_W][:12]
    return tl, waivers

def _rank_color(n, total=12):
    if n <= max(1, round(total * 0.25)): return GREEN
    if n <= round(total * 0.67): return ACCENT2
    return RED

def _tier_badge(pos, num, text):
    g, y = ROOM_TIERS.get(pos, (6, 12))
    c = GREEN if num <= g else (ACCENT2 if num <= y else RED)
    return html.Span(text, className="ros-badge", style={"color": c, "background": c + "1f", "borderColor": c + "55"})

def _roster_player_row(p):
    tag = ROSTER_SLOT_TAG.get(p["slot"])
    return html.Div([
        html.Span([p["name"], html.Span(tag, className="ros-ir") if tag else None], className="ros-pname"),
        html.Span(f"#{p['rank']}" if p["rank"] else "NR", className="ros-ovr"),
        _tier_badge(p["pos"], p["pos_num"], p["pos_rank"]),
    ], className="ros-prow")

def _vs_proj_map(league):
    """Average (actual - projected) per completed week for each team in a league."""
    if league_projections.empty: return {}
    d = league_projections[league_projections["league"] == league]
    out = {}
    for tid, g in d.groupby("team_id"):
        out[int(tid)] = g
    return out

def _roster_team_row(i, t, max_value, n_teams=12, league="espn"):
    mine = t["owner"] in MY_OWNERS
    width = t["value"] / max_value * 100 if max_value else 0
    segs = []
    for pos in ("QB", "RB", "WR", "TE"):
        share = t["contrib"][pos] / t["value"] * 100 if t["value"] else 0
        segs.append(html.Div(str(t["room_rank"][pos]), className="ros-seg",
                             style={"width": f"{share}%", "background": POS_C[pos]}))
    stat = lambda k, v: html.Span([html.Span(k, style={"color": TFAINT, "marginRight": "5px"}), v], className="ros-stat")
    try: games = sum(int(x) for x in str(t["record"]).split("-"))
    except ValueError: games = 0
    ppg = t["pf"] / games if games else None
    vsp = None
    g = _vs_proj_map(league).get(int(t["id"]))
    if g is not None and games:
        g = g[g["week"] <= games]
        if len(g): vsp = float((g["actual"] - g["projected"]).mean())
    summary = html.Summary([
        html.Div([
            html.Div(str(i), className="ros-rank", style={"color": _rank_color(i, n_teams)}),
            html.Div([
                html.Div([
                    html.Span(t["name"], className="ros-tname"),
                    html.Span("YOU", className="ros-you") if mine else None,
                ]),
                html.Div([
                    html.Span(f"{t['value'] / 10:,.0f}", className="ros-value"),
                    stat("Owner", t["owner"]), stat("Record", t["record"]),
                    stat("PF", f"{t['pf']:.2f}"), stat("PA", f"{t['pa']:.2f}"),
                    stat("PPG", f"{ppg:.2f}" if ppg is not None else "—"),
                    stat("vs Proj", html.Span(f"{vsp:+.2f}", style={"color": GREEN if vsp >= 0 else RED})
                         if vsp is not None else "—"),
                ], className="ros-meta"),
            ], style={"flex": "1", "minWidth": "0"}),
            html.Span("▾", className="ros-caret"),
        ], style={"display": "flex", "alignItems": "center", "gap": "14px"}),
        html.Div(html.Div(segs, className="ros-bar", style={"width": f"{width}%"}), className="ros-bar-track"),
    ])
    cols = []
    for pos, label in (("QB", "QB Room"), ("RB", "RB Room"), ("WR", "WR Room"), ("TE", "TE Room")):
        rr = t["room_rank"][pos]
        cols.append(html.Div([
            html.Div([html.Span(f"{label} ", style={"color": POS_C[pos]}),
                      html.Span(f"#{rr}", style={"color": _rank_color(rr, n_teams), "fontFamily": FONT_MONO})],
                     className="ros-colhead"),
            *[_roster_player_row(p) for p in t["rooms"][pos]],
        ], className="ros-col"))
    return html.Details([summary, html.Div(cols, className="ros-cols")],
                        className="ros-team" + (" mine" if mine else ""), open=False)

def render_league_rosters(league="espn"):
    rosters = sleeper_rosters if league == "sleeper" else league_rosters
    teams, waivers = build_league_model(rosters, league)
    if not teams: return empty_msg("No league rosters loaded yet.")
    max_v = max(t["value"] for t in teams)
    legend = html.Div([html.Span([html.Span(className="ros-dot", style={"background": POS_C[p]}), p],
                                 className="ros-legend-item") for p in ("QB", "RB", "WR", "TE")],
                      style={"display": "flex", "gap": "14px", "marginBottom": "12px"})
    waiver_col = html.Div([
        html.Div("BEST AVAILABLE", className="ros-colhead", style={"color": ACCENT2}),
        *[html.Div([
            html.Span(w["player"], className="ros-pname"),
            html.Span(f"#{int(w['consensus_rank'])}", className="ros-ovr"),
            _tier_badge(w["position"], int(str(w["consensus_pos_rank"])[len(w["position"]):]), w["consensus_pos_rank"]),
          ], className="ros-prow") for w in waivers],
    ], className="ros-col", style={"background": SURF, "border": f"1px solid {BORDER}", "borderRadius": "10px",
                                   "padding": "14px 16px"})
    ps_btn = html.Button("Playoff Scenarios", id={"type": "ps-open", "league": league}, n_clicks=0, className="ps-open-btn")
    return html.Div([
        html.Div([html.Div(sec("The League '26 · Sleeper" if league == "sleeper" else "ASU 26 · ESPN League",
            sub=(f"Rosters imported from {'Sleeper' if league == 'sleeper' else 'ESPN'} · teams ranked 1–{len(teams)} by your Live Rankings "
                 f"(best starting lineup: 1QB/2RB/2WR/1TE/{LEAGUE_CFG[league]['flex']}FLEX + bench depth) · "
                 "bar segments = each position group's share of team value, numbers = room rank · click a team to open it.")),
                           style={"flex": "1", "minWidth": "0"}), ps_btn],
                 style={"display": "flex", "justifyContent": "space-between", "alignItems": "flex-start", "gap": "16px"}),
        legend,
        html.Div([
            html.Div([_roster_team_row(i, t, max_v, len(teams), league) for i, t in enumerate(teams, 1)], style={"flex": "1", "minWidth": "0"}),
            html.Div(waiver_col, style={"width": "290px", "flexShrink": "0"}),
        ], style={"display": "flex", "gap": "16px", "alignItems": "flex-start", "flexWrap": "wrap"}),
    ])

# ── PLAYOFF SCENARIOS ─────────────────────────────────────────────────────────
# Both leagues: top 6 make the playoffs, top 2 get a first-round bye. Seeding is by
# record; ties are broken by total points scored. data/2026/league_matchups.csv holds
# the remaining regular-season matchups (league, week, team_a, team_b).
# For each team and each result of its own game, every other team is classed as
# always ahead / never ahead / ahead only under some condition (its result and/or a
# points tiebreak). A team gets in when few enough of those "threats" finish ahead
# of it; the cards state that rule in plain language. The logic is exact for one
# remaining week.
PS_SPOTS = {"playoffs": 6, "bye": 2}

def _ps_standings(rosters):
    teams = {}
    for r in rosters.drop_duplicates("team_id").to_dict("records"):
        parts = [int(x) for x in str(r["record"]).split("-")]
        teams[int(r["team_id"])] = {"id": int(r["team_id"]), "name": str(r["team_name"]), "owner": str(r["owner"]),
                                    "w": parts[0], "l": parts[1], "t": parts[2] if len(parts) > 2 else 0,
                                    "pf": float(r["points_for"])}
    return teams

def _ps_games(league):
    if league_matchups.empty: return []
    m = league_matchups[league_matchups["league"] == league]
    if m.empty: return []
    wk = int(m["week"].max())
    return [(int(a), int(b)) for a, b in m[m["week"] == wk][["team_a", "team_b"]].itertuples(index=False)]

def _ps_opp(tid, games):
    return next((b if a == tid else a for a, b in games if tid in (a, b)), None)

def _ps_result(tid, teams, games, spots, won):
    """State of team `tid` for a cutoff of `spots` given its own result.
    Returns ("clinched",) / ("out",) / ("need", m, items): hold off at least m of items."""
    opp = _ps_opp(tid, games)
    tw = teams[tid]["w"] + (1 if won else 0)
    always, items = 0, []
    for x, X in teams.items():
        if x == tid: continue
        lead = teams[tid]["pf"] - X["pf"]
        if x == opp:
            xw = X["w"] + (0 if won else 1)
            if xw > tw: always += 1
            elif xw == tw:
                if won:            # X ties you even after losing to you: you must beat its points total
                    if lead < 0: items.append({"x": x, "kind": "win_by", "lead": lead})
                else:
                    if lead <= 0: always += 1
                    else: items.append({"x": x, "kind": "lose_by_lt", "lead": lead})
            continue
        def cls(xw):
            return "always" if xw > tw else ("never" if xw < tw else "pf")
        aw, al = cls(X["w"] + 1), cls(X["w"])
        if aw == "always" and al == "always": always += 1
        elif aw == "never" and al == "never": pass
        elif aw == "always" and al == "never": items.append({"x": x, "kind": "loss", "lead": lead})
        elif aw == "always" and al == "pf": items.append({"x": x, "kind": "loss_and_pf", "lead": lead})
        elif aw == "pf" and al == "never": items.append({"x": x, "kind": "loss_or_pf", "lead": lead})
        else: items.append({"x": x, "kind": "pf", "lead": lead})
    k = spots - 1 - always               # how many threats may still finish ahead
    if k < 0: return ("out",)
    if len(items) <= k: return ("clinched",)
    m = len(items) - k                    # threats you must hold off
    if m == len(items):                   # all must be held off: two pure "loss" needs in one game can't both happen
        pure = {i["x"] for i in items if i["kind"] in ("loss", "loss_and_pf")}
        if any(a in pure and b in pure for a, b in games): return ("out",)
    return ("need", m, sorted(items, key=lambda i: (-teams[i["x"]]["w"], -teams[i["x"]]["pf"])))

def _ps_holds(item, tid, res, score, teams):
    """Evaluator used by the self-test: is `item` held off for these results/scores?"""
    x = item["x"]; lead = item["lead"]
    final = lambda t: teams[t]["pf"] + score[t]
    if item["kind"] == "loss": return not res[x]
    if item["kind"] == "loss_and_pf": return (not res[x]) and final(tid) > final(x)
    if item["kind"] == "loss_or_pf": return (not res[x]) or final(tid) > final(x)
    return final(tid) > final(x)

def _ps_fmt(x): return f"{x:,.2f}"

def _ps_pf_atom(item, teams):
    nm, lead = teams[item["x"]]["name"], item["lead"]
    if item["kind"] == "win_by": return [("me", f"Win by {_ps_fmt(-lead + 0.01)}+")]
    if item["kind"] == "lose_by_lt": return [("me", f"Lose by less than {_ps_fmt(lead)}")]
    if lead > 0: return [("txt", "Stay ahead of "), ("team", nm, ""), ("txt", f" in total points (lead: {_ps_fmt(lead)})")]
    return [("txt", "Outscore "), ("team", nm, ""), ("txt", f" by {_ps_fmt(-lead + 0.01)}+ this week")]

def _ps_item_opts(item, teams):
    """Ways to hold off one threat, as a list of alternatives (each a list of atom groups)."""
    nm = teams[item["x"]]["name"]
    loss = [("team", nm, " loss")]
    kind = item["kind"]
    if kind == "loss": return [[loss]]
    if kind == "loss_and_pf": return [[loss, _ps_pf_atom(item, teams)]]
    if kind == "loss_or_pf": return [[loss], [_ps_pf_atom(item, teams)]]
    return [[_ps_pf_atom(item, teams)]]

def _ps_span(part):
    kind = part[0]
    if kind == "me": return html.Span(part[1], className="ps-me")
    if kind == "team": return html.Span([html.Span(part[1], className="ps-team"), part[2]])
    return html.Span(part[1])

def _ps_line(groups):
    kids = []
    for gi, g in enumerate(groups):
        if gi: kids.append(html.Span(" • ", className="ps-dot"))
        kids += [_ps_span(p) for p in g]
    return kids

def _ps_hold_line(item, teams):
    """One threat as a single line: every way of holding it off, joined with 'or'."""
    alts = _ps_item_opts(item, teams)
    kids = []
    for ai, alt in enumerate(alts):
        if ai: kids.append(html.Span(" or ", className="ps-dim"))
        kids += _ps_line(alt)
    return kids

def _ps_numbered(lines):
    return [html.Div([html.Span(str(n), className="ps-num"), html.Div(l, style={"flex": "1"})], className="ps-opt")
            for n, l in enumerate(lines, 1)]

def _ps_need_lines(state, teams):
    """Render a ("need", m, items) state as (lead_text, numbered option lines)."""
    _, m, items = state
    if m == 1:      # hold off any one threat → every way of doing so is its own option
        return "any", [alt_line for it in items for alt_line in (_ps_line(a) for a in _ps_item_opts(it, teams))]
    if m == len(items):
        return "all", [_ps_hold_line(it, teams) for it in items]
    return f"atleast:{m}", [_ps_hold_line(it, teams) for it in items]

def _ps_block(kind, tid, teams, win_st, loss_st):
    title = "CLINCHES PLAYOFFS WITH" if kind == "playoffs" else "CLINCHES A 1ST-ROUND BYE WITH"
    icon = html.Span("✓", className="ps-ic ps-ic-po") if kind == "playoffs" else html.Span("»", className="ps-ic ps-ic-bye")
    body = []
    lead_txt = {"any": "Plus any one of these:", "all": "Plus all of these:"}
    def head(mode, total=None):
        if mode.startswith("atleast:"):
            return html.Span(["Plus ", html.B(f"at least {mode.split(':')[1]} of these {total}", className="ps-need"), ":"])
        return lead_txt[mode]
    W, L = win_st[0], loss_st[0]
    win_lbl = [html.Span("Win", className="ps-me")]
    if W == "clinched" and L == "need":
        mode, lines = _ps_need_lines(loss_st, teams)
        if mode == "any":
            body.append(html.Div("Any one of these:", className="ps-dim ps-lead"))
            body += _ps_numbered([win_lbl] + lines)
        else:
            body.append(html.Div("Any one of these:", className="ps-dim ps-lead"))
            body += _ps_numbered([win_lbl])
            body.append(html.Div([html.Span("2", className="ps-num"), html.Div([
                html.Div([html.Span("Loss", className="ps-me"), html.Span(" • ", className="ps-dot"),
                          html.Span(head(mode, len(lines)), className="ps-dim")]),
                *[html.Div([html.Span("– ", className="ps-dim")] + l, className="ps-sub") for l in lines]],
                style={"flex": "1"})], className="ps-opt"))
    elif W == "clinched":
        body.append(html.Div(win_lbl, className="ps-lead"))
    elif W == "need":
        for res_lbl, st in (("Win", win_st), ("Loss", loss_st)):
            if st[0] == "out": continue
            if st[0] == "clinched":
                body.append(html.Div([html.Span(res_lbl, className="ps-me")], className="ps-lead")); continue
            mode, lines = _ps_need_lines(st, teams)
            if len(lines) == 1:
                body.append(html.Div([html.Span(res_lbl, className="ps-me"), html.Span(" • ", className="ps-dot")] + lines[0],
                                     className="ps-lead"))
            else:
                body.append(html.Div([html.Span(res_lbl, className="ps-me"), html.Span(" • ", className="ps-dot"),
                                      html.Span(head(mode, len(lines)), className="ps-dim")], className="ps-lead"))
                body += _ps_numbered(lines)
    return html.Div([html.Div([icon, title], className="ps-btitle")] + body, className="ps-block")

def _ps_ahead_opts(item, teams):
    """Ways a threat finishes ahead of you (the opposite of holding it off), as alternatives."""
    nm, lead, kind = teams[item["x"]]["name"], item["lead"], item["kind"]
    win = [("team", nm, " win")]
    if lead > 0: passes = [("team", nm, ""), ("txt", f" outscores you by {_ps_fmt(lead + 0.01)}+ this week")]
    else: passes = [("txt", "Fail to outscore "), ("team", nm, ""), ("txt", f" by {_ps_fmt(-lead + 0.01)}+ this week")]
    if kind == "win_by": return [[[("me", f"Win by less than {_ps_fmt(-lead + 0.01)}")]]]
    if kind == "lose_by_lt": return [[[("me", f"Lose by {_ps_fmt(lead)}+")]]]
    if kind == "loss": return [[win]]
    if kind == "loss_and_pf": return [[win], [passes]]
    if kind == "loss_or_pf": return [[win, passes]]
    return [[passes]]

def _ps_ahead_line(item, teams):
    kids = []
    for ai, alt in enumerate(_ps_ahead_opts(item, teams)):
        if ai: kids.append(html.Span(" or ", className="ps-dim"))
        kids += _ps_line(alt)
    return kids

def _ps_miss_need(state, games):
    """For a ("need", m, items) state: how many threats must finish ahead for you to miss, or None if impossible."""
    _, m, items = state
    q = len(items) - m + 1
    if q == len(items):   # every threat must finish ahead: two pure "win" needs in one game can't both happen
        pure = {i["x"] for i in items if i["kind"] in ("loss", "loss_or_pf")}   # these all need the team to win
        if any(a in pure and b in pure for a, b in games): return None
    return q

def _ps_miss_block(tid, teams, games, win_st, loss_st):
    icon = html.Span("✕", className="ps-ic ps-ic-miss")
    rows = []          # (result label, state)
    for lbl, st in (("Loss", loss_st), ("Win", win_st)):
        if st[0] == "out": rows.append((lbl, None, None))
        elif st[0] == "need":
            q = _ps_miss_need(st, games)
            if q is not None: rows.append((lbl, st, q))
    if not rows: return None
    body = []
    if len(rows) > 1: body.append(html.Div("Any one of these:", className="ps-dim ps-lead"))
    for lbl, st, q in rows:
        res = html.Span(lbl, className="ps-miss")
        if st is None:
            body.append(html.Div([res], className="ps-lead")); continue
        items = st[2]
        if q == 1:
            lines = [_ps_line(a) for it in items for a in _ps_ahead_opts(it, teams)]
            head = "Plus any one of these:"
        else:
            lines = [_ps_ahead_line(it, teams) for it in items]
            head = "Plus all of these:" if q == len(items) else \
                html.Span(["Plus ", html.B(f"at least {q} of these {len(lines)}", className="ps-need"), ":"])
        if len(lines) == 1:
            body.append(html.Div([res, html.Span(" • ", className="ps-dot")] + lines[0], className="ps-lead"))
        else:
            body.append(html.Div([res, html.Span(" • ", className="ps-dot"), html.Span(head, className="ps-dim")],
                                 className="ps-lead"))
            body += _ps_numbered(lines)
    return html.Div([html.Div([icon, "MISSES PLAYOFFS WITH"], className="ps-btitle")] + body, className="ps-block")

def _ps_badge(text, color):
    return html.Div(text, className="ps-status", style={"color": color, "borderColor": color + "66", "background": color + "14"})

PS_SIMS, PS_SD, PS_PRIOR_GAMES, PS_PLAYER_PRIOR = 20000, 25.0, 6, 8

def _ps_score_model(league, teams, cur_week):
    """Per-team scoring model for the final week, from data/2026/league_projections.csv.
      residual r = actual − projected (each past week, starting lineup only)
      bias  b_T = (n·mean_T(r) + k·mean_league(r)) / (n + k)      — shrunk toward the league, k = PS_PRIOR_GAMES
      sd    σ_T = sqrt((n·var_T(r) + k·var_league(r)) / (n + k))
      score ~ Normal(projection_this_week + b_T, σ_T)
    Falls back to season average ± PS_SD when no projections are loaded."""
    import numpy as np
    played = max(1, max(t["w"] + t["l"] + t["t"] for t in teams.values()))
    fallback = {t: {"proj": None, "bias": 0.0, "sd": PS_SD, "mean": teams[t]["pf"] / played, "n": 0} for t in teams}
    if league_projections.empty: return fallback
    d = league_projections[league_projections["league"] == league]
    hist, cur = d[d["week"] < cur_week], d[d["week"] == cur_week]
    if hist.empty or cur.empty: return fallback
    res = hist["actual"] - hist["projected"]
    lm, lv = float(res.mean()), float(res.var(ddof=1))
    out = {}
    for t in teams:
        r = (hist[hist["team_id"] == t]["actual"] - hist[hist["team_id"] == t]["projected"]).to_numpy()
        n, k = len(r), PS_PRIOR_GAMES
        bias = (n * (r.mean() if n else 0) + k * lm) / (n + k)
        var = (n * (r.var(ddof=1) if n > 1 else lv) + k * lv) / (n + k)
        pr = cur[cur["team_id"] == t]["projected"]
        if pr.empty: out[t] = fallback[t]; continue
        proj = float(pr.iloc[0])
        out[t] = {"proj": proj, "bias": float(bias), "sd": float(np.sqrt(var)), "mean": proj + float(bias), "n": n,
                  "raw_bias": float(r.mean()) if n else 0.0}
    return out

def _ps_player_model(league, teams, cur_week):
    """Player-level scoring model for the final week (preferred when player data is loaded).
    data/2026/player_projections.csv = this week's starters with their projection and season residuals
    (residual r = actual − projected, every week the player was rostered in the league and projected > 0).
    For each starter i (k = PS_PLAYER_PRIOR games of the position's league-wide average):
      b_i  = (n_i·mean(r_i) + k·mean_pos(r)) / (n_i + k)
      σ²_i = (n_i·var(r_i) + k·var_pos(r)) / (n_i + k)
      starters projected 0 (bye / out) contribute 0 ± 0
    Team: mean = Σ(proj_i + b_i);  sd = c·√Σσ²_i, where c calibrates for correlated players
    (c = √(observed team residual variance / Σ positional variance) over all past team-weeks)."""
    import math
    if player_projections.empty or player_proj_priors.empty: return None
    d = player_projections[(player_projections["league"] == league) & (player_projections["week"] == cur_week)]
    pri = player_proj_priors[player_proj_priors["league"] == league]
    if d.empty or pri.empty: return None
    P = {r["position"]: r for r in pri.to_dict("records")}
    cal = float(pri["team_sd_calibration"].iloc[0])
    k = PS_PLAYER_PRIOR
    out = {}
    for t in teams:
        rows = d[d["team_id"] == t].to_dict("records")
        if not rows: return None
        players, mean, var, proj_sum, adj_sum = [], 0.0, 0.0, 0.0, 0.0
        for r in rows:
            pp = P.get(r["position"], {"mean_resid": 0.0, "var_resid": float(pri["var_resid"].mean())})
            n, proj = int(r["games"]), float(r["projected"])
            if proj <= 0:
                b, v = 0.0, 0.0
            else:
                pv = float(r["var_resid"]) if n > 1 else float(pp["var_resid"])
                b = (n * float(r["mean_resid"]) + k * float(pp["mean_resid"])) / (n + k)
                v = (n * pv + k * float(pp["var_resid"])) / (n + k)
            players.append({"name": r["player"], "pos": r["position"], "proj": proj, "n": n,
                            "raw": float(r["mean_resid"]), "adj": b, "sd": math.sqrt(v)})
            proj_sum += proj; adj_sum += b; mean += proj + b; var += v
        out[t] = {"proj": proj_sum, "bias": adj_sum, "raw_bias": adj_sum, "mean": mean, "sd": cal * math.sqrt(var),
                  "n": len(rows), "players": players, "level": "player"}
    return out

def _ps_seed_sim(teams, games, model):
    """Simulate the final week PS_SIMS times with each team's score ~ Normal(model mean, model sd).
    Returns {team: {"win": {seed: count}, "loss": {...}, "n_win": int, "n_loss": int, "p_win": float}}."""
    import numpy as np
    ids = list(teams)
    ix = {t: i for i, t in enumerate(ids)}
    mean = np.array([model[t]["mean"] for t in ids]); sd = np.array([model[t]["sd"] for t in ids])
    rng = np.random.default_rng(14)
    sc = rng.normal(mean, sd, size=(PS_SIMS, len(ids)))
    wins = np.tile(np.array([teams[t]["w"] for t in ids], float), (PS_SIMS, 1))
    won = np.zeros((PS_SIMS, len(ids)), bool)
    for a, b in games:
        ia, ib = ix[a], ix[b]
        aw = sc[:, ia] > sc[:, ib]
        won[:, ia] = aw; won[:, ib] = ~aw
        wins[:, ia] += aw; wins[:, ib] += ~aw
    final = np.array([teams[t]["pf"] for t in ids]) + sc
    key = wins * 100000 + final                       # record first, then total points
    order = np.argsort(-key, axis=1)
    seed = np.empty_like(order)
    rows = np.arange(PS_SIMS)[:, None]
    seed[rows, order] = np.arange(1, len(ids) + 1)
    out = {}
    for t in ids:
        i = ix[t]
        d = {"p_win": float(won[:, i].mean()), "all": {}}
        vals, cnt = np.unique(seed[:, i], return_counts=True)
        d["all"] = {int(v): int(c) for v, c in zip(vals, cnt)}
        for lbl, mask in (("win", won[:, i]), ("loss", ~won[:, i])):
            vals, cnt = np.unique(seed[mask, i], return_counts=True)
            d[lbl] = {int(v): int(c) for v, c in zip(vals, cnt)}
            d["n_" + lbl] = int(mask.sum())
        out[t] = d
    return out

def _ps_seed_block(tid, teams, games, sim, model):
    has_game = _ps_opp(tid, games) is not None
    d = sim[tid]
    rows = []
    for lbl, key in (("Win", "win"), ("Loss", "loss")) if has_game else (("Final", "loss"),):
        n = d["n_" + key] if has_game else d["n_win"] + d["n_loss"]
        counts = d[key] if has_game else {s: d["win"].get(s, 0) + d["loss"].get(s, 0) for s in set(d["win"]) | set(d["loss"])}
        if not n: continue
        chips = []
        for s in sorted(counts):
            p = counts[s] / n * 100
            color = ACCENT2 if s <= PS_SPOTS["bye"] else (GREEN if s <= PS_SPOTS["playoffs"] else RED)
            label = f"#{s}" if s <= PS_SPOTS["playoffs"] else f"#{s} · out"
            pct = "<1%" if p < 1 else f"{p:.0f}%"
            chips.append(html.Span([html.B(label), f" {pct}"], className="ps-chip",
                                   style={"color": color, "borderColor": color + "55", "background": color + "14"}))
        rows.append(html.Div([html.Span(lbl, className="ps-me" if lbl != "Loss" else "ps-miss", style={"width": "42px"}),
                              html.Div(chips, className="ps-chips")], className="ps-seedrow"))
    m = model[tid]
    starters = None
    if m["proj"] is not None:
        b = m["raw_bias"]
        lbl = "starters vs projection " if m.get("level") == "player" else "season vs projection "
        info = html.Div([
            "This week's projection ", html.B(_ps_fmt(m["proj"])), html.Span(" • ", className="ps-dot"),
            lbl, html.B(f"{b:+.1f}", style={"color": GREEN if b >= 0 else RED}),
            html.Span(" • ", className="ps-dot"), "simulated ", html.B(f"{m['mean']:.1f} ± {m['sd']:.1f}"),
            *([html.Span(" • ", className="ps-dot"), "win chance ", html.B(f"{d['p_win'] * 100:.0f}%")] if has_game else []),
        ], className="ps-projline")
        if m.get("players"):
            prow = lambda p: html.Div([
                html.Span(p["pos"], className="ps-pl-pos", style={"color": POS_C.get(p["pos"], POS_C.get("DST", TDIM))}),
                html.Span(p["name"], className="ps-pl-name"),
                html.Span(f"{p['proj']:.1f}", className="ps-pl-num"),
                html.Span(("bye/out" if p["proj"] <= 0 else f"{p['raw']:+.1f} ({p['n']}g)"), className="ps-pl-num ps-pl-wide",
                          style={"color": TFAINT if p["proj"] <= 0 else (GREEN if p["raw"] >= 0 else RED)}),
                html.Span("—" if p["proj"] <= 0 else f"{p['adj']:+.1f}", className="ps-pl-num",
                          style={"color": TFAINT if p["proj"] <= 0 else (GREEN if p["adj"] >= 0 else RED)}),
                html.Span("—" if p["proj"] <= 0 else f"±{p['sd']:.1f}", className="ps-pl-num"),
            ], className="ps-pl-row")
            starters = html.Details([
                html.Summary("Starters breakdown", className="ps-pl-sum"),
                html.Div([html.Span("", className="ps-pl-pos"), html.Span("Player", className="ps-pl-name"),
                          html.Span("Proj", className="ps-pl-num"), html.Span("Avg vs proj", className="ps-pl-num ps-pl-wide"),
                          html.Span("Used", className="ps-pl-num"), html.Span("±", className="ps-pl-num")],
                         className="ps-pl-row ps-pl-head"),
                *[prow(p) for p in sorted(m["players"], key=lambda p: -p["proj"])],
            ], className="ps-pl")
    else:
        info = html.Div(f"Season average {m['mean']:.1f} ± {m['sd']:.0f} (no projections loaded)", className="ps-projline")
    overall = []
    if has_game:
        tot = sum(d["all"].values())
        p_in = sum(c for s_, c in d["all"].items() if s_ <= PS_SPOTS["playoffs"]) / tot * 100
        p_bye = sum(c for s_, c in d["all"].items() if s_ <= PS_SPOTS["bye"]) / tot * 100
        overall = [html.Div(["Overall: playoffs ", html.B(f"{p_in:.0f}%" if p_in >= 1 or p_in == 0 else "<1%"),
                             html.Span(" • ", className="ps-dot"), "bye ", html.B(f"{p_bye:.0f}%" if p_bye >= 1 or p_bye == 0 else "<1%")],
                            className="ps-projline")]
    return html.Div([html.Div([html.Span("#", className="ps-ic ps-ic-seed"), "PROJECTED SEED"], className="ps-btitle"),
                     info, *rows, *overall, *([starters] if starters is not None else [])], className="ps-block")

def _ps_overall(win_st, loss_st):
    if win_st[0] == "clinched" and loss_st[0] == "clinched": return "clinched"
    if win_st[0] == "out" and loss_st[0] == "out": return "out"
    return "alive"

@functools.lru_cache(maxsize=4)
def _ps_cards_cached(league, key):
    rosters = sleeper_rosters if league == "sleeper" else league_rosters
    teams = _ps_standings(rosters)
    games = _ps_games(league)
    order = sorted(teams.values(), key=lambda t: (-t["w"], -t["pf"]))
    cur_week = int(league_matchups[league_matchups["league"] == league]["week"].max()) if games else None
    model = (_ps_player_model(league, teams, cur_week) or _ps_score_model(league, teams, cur_week)) if games else None
    sim = _ps_seed_sim(teams, games, model) if games else None
    cards = []
    for seed, t in enumerate(order, 1):
        tid = t["id"]
        opp = _ps_opp(tid, games)
        st = {}
        for kind, spots in PS_SPOTS.items():
            if opp is None:      # no game left: both "results" are the same
                s = _ps_result(tid, teams, games, spots, False); st[kind] = (s, s)
            else:
                st[kind] = (_ps_result(tid, teams, games, spots, True), _ps_result(tid, teams, games, spots, False))
        po, bye = _ps_overall(*st["playoffs"]), _ps_overall(*st["bye"])
        blocks = []
        if bye == "clinched":
            blocks.append(_ps_badge("CLINCHED A 1ST-ROUND BYE", ACCENT2))
        elif po == "out":
            blocks.append(_ps_badge("ELIMINATED FROM PLAYOFF CONTENTION", RED))
        else:
            if po == "clinched": blocks.append(_ps_badge("CLINCHED A PLAYOFF SPOT", GREEN))
            if bye == "alive": blocks.append(_ps_block("bye", tid, teams, *st["bye"]))
            if po == "alive":
                blocks.append(_ps_block("playoffs", tid, teams, *st["playoffs"]))
                miss = _ps_miss_block(tid, teams, games, *st["playoffs"])
                if miss is not None: blocks.append(miss)
        mine = t["owner"] in MY_OWNERS
        initials = "".join(w[0] for w in t["name"].split()[:2]).upper() or "?"
        hue = (tid * 47) % 360
        cards.append(html.Div([
            html.Div([
                html.Div(initials, className="ps-avatar", style={"background": f"hsl({hue},65%,62%)"}),
                html.Div([
                    html.Div([t["name"], html.Span("YOU", className="ros-you") if mine else None], className="ps-name"),
                    html.Div([f"{t['w']}-{t['l']}" + (f"-{t['t']}" if t["t"] else ""),
                              html.Span(" • ", className="ps-dot"), f"Seed {seed}",
                              html.Span(" • ", className="ps-dot"), f"{_ps_fmt(t['pf'])} PF",
                              *([html.Span(" • ", className="ps-dot"), "vs ", html.Span(teams[opp]["name"], className="ps-team")]
                                if opp else [])], className="ps-rec"),
                ]),
            ], className="ps-head"),
            html.Div(blocks + ([_ps_seed_block(tid, teams, games, sim, model)] if sim and po != "out" else []),
                     className="ps-body"),
        ], className="ps-card" + (" mine" if mine else "")))
    return cards, len(games)

def render_playoff_scenarios(league):
    rosters = sleeper_rosters if league == "sleeper" else league_rosters
    if rosters.empty: return empty_msg("No league data loaded yet.")
    key = hash((len(rosters), str(rosters["record"].tolist()), str(rosters["points_for"].tolist()),
                str(league_matchups.values.tolist()), str(league_projections.values.tolist()),
                str(player_projections.values.tolist())))
    cards, n_games = _ps_cards_cached(league, key)
    lname = "The League '26 · Sleeper" if league == "sleeper" else "ASU 26 · ESPN"
    note = (f"{lname} · top 6 make the playoffs, top 2 get a bye · ties broken by total points scored · "
            f"{n_games} games left in the regular season · seed odds simulate {PS_SIMS:,} final weeks from each "
            f"team's current starters: each player's projection, adjusted by how that player has scored vs. projection "
            f"this season") if n_games else \
           f"{lname} · no remaining regular-season matchups loaded — seeds are final."
    return html.Div([html.Div("Playoff Scenarios", className="ps-title"), html.Div(note, className="ps-note"), *cards])

@app.callback(
    Output("ps-overlay", "style"),
    Output("ps-body", "children"),
    Input({"type": "ps-open", "league": ALL}, "n_clicks"),
    Input("ps-close", "n_clicks"),
    prevent_initial_call=True,
)
def toggle_playoff_scenarios(_opens, _close):
    hidden = {"display": "none"}
    trig = ctx.triggered_id
    if not isinstance(trig, dict) or not (ctx.triggered and ctx.triggered[0]["value"]):
        return hidden, []
    visible = {"position": "fixed", "inset": 0, "background": "rgba(0,0,0,0.65)", "zIndex": 1000,
               "display": "flex", "alignItems": "center", "justifyContent": "center"}
    return visible, render_playoff_scenarios(trig["league"])

@app.callback(Output("c2026", "children"), Input("t2026", "value"),
              Input("rankings26-pos", "data"), Input("liverankings26-pos", "data"))
def render_2026(tab, rankings26_pos, liverankings26_pos):
    if tab == "rankings26":
        return render_rankings_grid(
            "rankings26", master, rankings26_pos, "2026 Pre-Draft Rankings",
            "All positions ranked together in overall order. Click a column to sort.",
            "Preseason rankings — real season stats populate once games are played. Click a column to sort.")

    if tab == "liverankings26":
        return render_rankings_grid(
            "liverankings26", flock_live, liverankings26_pos, "2026 Live Rankings",
            "Live player rankings updated weekly",
            "Live player rankings updated weekly")

    if tab == "trade26":
        return render_trade_analyzer()

    if tab == "draftsim26":
        if master.empty: return empty_msg()
        return html.Div([
            html.Div([
                sec("2026 Draft Sim · Big Board",
                    sub="All positions ranked together in overall order. Click the ✕ when a player is drafted to remove them from the board — the top remaining player is always your best player available."),
                html.Button("Reset Board", id={"type": "draftsim-reset", "index": 0}, n_clicks=0, style={
                    "background": SURF2, "border": f"1px solid {BORDER}", "color": TEXT,
                    "borderRadius": "8px", "padding": "9px 16px", "fontSize": "12.5px", "fontWeight": "600",
                    "cursor": "pointer", "whiteSpace": "nowrap", "height": "fit-content", "marginTop": "2px"}),
            ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "flex-start", "gap": "16px"}),
            html.Div(id="draftsim-board", style={"marginTop": "18px"}),
        ])

    if tab == "sos26":
        if sos_playoffs.empty: return empty_msg()
        return render_sos26()

    if tab == "draft":
        return html.Div([
            sec("Draft Notes · 2026"),
            html.Div([
                html.Button("Must Drafts & Avoids", id="btn-must", n_clicks=0, className="toggle-btn active"),
                html.Button("Target Picks", id="btn-target", n_clicks=0, className="toggle-btn"),
                html.Button("Undervalued Players", id="btn-uv", n_clicks=0, className="toggle-btn"),
            ], style={"marginBottom": "18px"}),
            html.Div(id="draft-c", children=_render_must()),
        ])

    if tab == "sleeper26":
        return render_league_rosters("sleeper")

    if tab == "rosters26":
        return render_league_rosters("espn")

    if tab == "coaching":
        return _render_coaching()

    return html.Div()

# ── DRAFT SIM ─────────────────────────────────────────────────────────────────
@app.callback(Output("draftsim-board", "children"), Input("draftsim-store", "data"))
def render_draftsim_board(drafted):
    if master.empty: return empty_msg()
    drafted_set = set(drafted or [])
    df = master.copy()
    df = df[~df["player"].isin(drafted_set)].sort_values("consensus_rank")

    header = html.Div([
        html.Div("RANK", style={"width": "60px", "flex": "0 0 auto"}),
        html.Div("PLAYER", style={"flex": "1 1 auto"}),
        html.Div("POS", style={"width": "70px", "flex": "0 0 auto"}),
        html.Div("TEAM", style={"width": "70px", "flex": "0 0 auto"}),
        html.Div("POS RANK", style={"width": "90px", "flex": "0 0 auto"}),
        html.Div("", style={"width": "50px", "flex": "0 0 auto"}),
    ], style={"display": "flex", "alignItems": "center", "padding": "10px 16px",
              "borderBottom": f"1px solid {BORDER}", "color": TFAINT, "fontSize": "11px",
              "fontWeight": "700", "letterSpacing": ".05em"})

    if df.empty:
        rows = [html.Div("All players drafted — hit Reset Board to start over.",
                          style={"color": TFAINT, "fontSize": "12.5px", "padding": "40px", "textAlign": "center"})]
    else:
        rows = []
        for i, (_, r) in enumerate(df.iterrows()):
            best = i == 0
            pos = r.get("position", "")
            rows.append(html.Div([
                html.Div(str(int(r["consensus_rank"])) if pd.notna(r.get("consensus_rank")) else "—",
                          style={"width": "60px", "flex": "0 0 auto", "color": TFAINT, "fontFamily": FONT_MONO}),
                html.Div(r["player"], style={"flex": "1 1 auto", "fontWeight": "700",
                                              "color": ACCENT if best else TEXT}),
                html.Div(pos, style={"width": "70px", "flex": "0 0 auto", "fontWeight": "700",
                                      "color": POS_C.get(pos, TEXT)}),
                html.Div(r.get("team", "—") or "—", style={"width": "70px", "flex": "0 0 auto", "color": TDIM, "fontFamily": FONT_MONO}),
                html.Div(r.get("consensus_pos_rank", "—") or "—", style={"width": "90px", "flex": "0 0 auto",
                          "color": POS_RANK_C.get(pos, TDIM), "fontWeight": "700", "fontFamily": FONT_MONO}),
                html.Div(
                    html.Button("✕", id={"type": "draftsim-x", "player": r["player"]}, n_clicks=0, style={
                        "background": "transparent", "border": f"1px solid {BORDER}", "color": RED,
                        "borderRadius": "6px", "width": "30px", "height": "30px", "cursor": "pointer",
                        "fontSize": "13px", "fontWeight": "700", "lineHeight": "1"}),
                    style={"width": "50px", "flex": "0 0 auto"}),
            ], style={"display": "flex", "alignItems": "center", "padding": "9px 16px",
                      "borderBottom": f"1px solid {BORDER}",
                      "background": "rgba(45,212,191,0.06)" if best else "transparent"}))

    return html.Div([
        html.Div(f"{len(df)} players remaining · {len(drafted_set)} drafted", style={
            "color": TFAINT, "fontSize": "12px", "marginBottom": "10px"}),
        html.Div([header, html.Div(rows, style={"maxHeight": "600px", "overflowY": "auto"})],
                  style={"background": SURF, "border": f"1px solid {BORDER}", "borderRadius": "10px", "overflow": "hidden"}),
    ])

@app.callback(
    Output("draftsim-store", "data"),
    Input({"type": "draftsim-x", "player": ALL}, "n_clicks"),
    Input({"type": "draftsim-reset", "index": ALL}, "n_clicks"),
    State("draftsim-store", "data"),
    prevent_initial_call=True,
)
def update_draftsim(x_clicks, reset_clicks, drafted):
    trig = ctx.triggered_id
    if trig is None or not isinstance(trig, dict):
        return no_update
    if trig.get("type") == "draftsim-reset":
        return []
    if trig.get("type") == "draftsim-x":
        val = ctx.triggered[0]["value"] if ctx.triggered else None
        if not val:  # ignore the initial render (n_clicks None/0)
            return no_update
        drafted = list(drafted or [])
        player = trig.get("player")
        if player and player not in drafted:
            drafted.append(player)
        return drafted
    return no_update

# ── HISTORICAL TABS ───────────────────────────────────────────────────────────
@app.callback(Output("chist", "children"), Input("thist", "value"), Input("season", "value"))
def render_hist(tab, season_str):
    if season_str == "2026": return html.Div()
    data = get_data(season_str)

    if tab == "overall-h":
        df = prep_overall_df(data)
        if df.empty: return empty_msg()
        rn = df.rename(columns=COL_LABELS)
        defs = []
        for c in rn.columns:
            d = {"field": c, "headerName": c, "sortable": True, "resizable": True, "flex": 1, "minWidth": 100}
            if c == "rk":
                d.update({"headerName": "#", "pinned": "left", "width": 56, "minWidth": 56, "flex": 0, "sortable": True,
                           "cellStyle": {"color": TFAINT, "fontFamily": FONT_MONO}})
            elif c == "Player":
                d.update({"pinned": "left", "width": 200, "minWidth": 200, "flex": 0,
                          "cellStyle": {"fontWeight": "700", "color": TEXT}})
            elif c == "Pos":
                d.update({"width": 80, "minWidth": 80, "flex": 0, "cellStyle": pos_style_js()})
            elif c == "Team":
                d.update({"width": 90, "minWidth": 90, "flex": 0, "cellStyle": {"color": TDIM, "fontFamily": FONT_MONO, "fontWeight": "600"}})
            elif c in ("Total PPR", "FPPG"):
                d["cellStyle"] = heat_style(c)
            defs.append(d)
        return html.Div([
            sec(f"Overall PPR Rankings · {season_str}",
                sub="All positions ranked together by total fantasy points. Click a column header to sort."),
            make_grid("g-overall-h", rn.fillna("—").to_dict("records"), defs, 640),
        ])

    pos_map = {"qb-h": "QB", "rb-h": "RB", "wr-h": "WR", "te-h": "TE"}
    if tab in pos_map:
        pos = pos_map[tab]
        df = prep_position_df(data[pos], pos)
        if df.empty: return empty_msg()
        label = {"QB": "Quarterback", "RB": "Running Back", "WR": "Wide Receiver", "TE": "Tight End"}[pos]
        return html.Div([
            sec(f"{label} PPR Rankings · {season_str}", sub="Click a column header to sort — click a player's name for their advanced profile."),
            stat_table_grid({"type": "hist-grid", "pos": pos}, df, 600),
        ])

    if tab == "splits":
        df = data["ANALYTICS"]
        if df.empty:
            return html.Div([sec(f"Team Splits · {season_str}"), empty_msg("Team splits data not available for this season.")])
        d = df[["team", "pass_rate", "run_rate", "third_down_pct", "rz_conv_pct"]].copy() if all(
            c in df.columns for c in ["team", "pass_rate", "run_rate", "third_down_pct", "rz_conv_pct"]) else df.copy()
        d = d.sort_values("pass_rate", ascending=False)
        rn = d.rename(columns=COL_LABELS)
        defs = []
        for c in rn.columns:
            dd = {"field": c, "headerName": c, "sortable": True, "resizable": True, "flex": 1, "minWidth": 110}
            if c == "Team": dd.update({"pinned": "left", "width": 90, "minWidth": 90, "flex": 0, "cellStyle": {"fontWeight": "700", "color": TEXT, "fontFamily": FONT_MONO}})
            else: dd["cellStyle"] = heat_style(c)
            defs.append(dd)
        return html.Div([
            sec(f"Team Splits · {season_str}", sub="Pass/run tendency and conversion efficiency by team. Click a column to sort."),
            make_grid("g-splits", rn.to_dict("records"), defs, 620),
        ])

    if tab == "sos-h":
        df = data["SOS"]
        if df.empty: return empty_msg()
        return html.Div([
            sec(f"Strength of Schedule · {season_str}"),
            ctrl("Position", dcc.Dropdown(id="sos-h-pos",
                options=[{"label": p, "value": p} for p in ["QB", "RB", "WR", "TE"]], value="RB",
                clearable=False, style=dd_style())),
            html.Div(id="sos-h-c", style={"marginTop": "14px"}),
        ])

    if tab == "oline-h":
        return _render_oline_hist(season_str)

    return html.Div()

# ── PLAYER ADVANCED PROFILE ─────────────────────────────────────────────────────
def _stat_tile(label, value, color=None):
    return html.Div([
        html.Div(str(value), style={"fontSize": "1.15rem", "fontWeight": "700",
                                     "color": color or TEXT, "fontFamily": FONT_MONO}),
        html.Div(label, style={"fontSize": "10px", "color": TFAINT, "letterSpacing": ".04em", "marginTop": "2px"}),
    ], style={"background": SURF2, "border": f"1px solid {BORDER}", "borderRadius": "8px",
              "padding": "10px 12px", "minWidth": "104px"})

def _safe_div(num, den, decimals=2):
    try:
        num = float(num); den = float(den)
        return round(num / den, decimals) if den else None
    except (TypeError, ValueError):
        return None

def _pct_color(value, series):
    """Flock-style red-to-green heat color for value's percentile within series (higher = better)."""
    try:
        s = pd.to_numeric(series, errors="coerce").dropna()
        v = float(value)
    except (TypeError, ValueError):
        return None
    if len(s) < 4 or pd.isna(v):
        return None
    pct = (s < v).sum() / len(s)
    red = round(210 * (1 - pct))
    grn = round(160 * pct + 50)
    return f"rgb({red},{grn},90)"

def _render_player_profile(r, df, pos, season_str):
    pc = POS_C.get(pos, TEXT)
    ppr = r.get("fantasy_points_ppr")
    fppg = r.get("fppg_ppr")
    games = r.get("games")

    overview = [("GP", games), ("Total PPR", round(ppr, 1) if pd.notna(ppr) else "—"),
                ("FPPG", round(fppg, 1) if pd.notna(fppg) else "—")]
    if pos == "QB":
        overview += [("Pass Yds", int(r.get("passing_yards", 0) or 0)),
                     ("Pass TD", int(r.get("passing_tds", 0) or 0)),
                     ("INT", int(r.get("interceptions", 0) or 0)),
                     ("Rush Yds", int(r.get("rushing_yards", 0) or 0)),
                     ("Rush TD", int(r.get("rushing_tds", 0) or 0))]
    else:
        rush_yds = r.get("rushing_yards", 0) or 0
        rec_yds = r.get("receiving_yards", 0) or 0
        rush_tds = r.get("rushing_tds", 0) or 0
        rec_tds = r.get("receiving_tds", 0) or 0
        overview += [("Total Yds", int(rush_yds + rec_yds)), ("Total TD", int(rush_tds + rec_tds))]

    # Build comparison series (across all players at this position/season) for percentile coloring
    def col0(frame, name):
        return frame[name].fillna(0) if name in frame.columns else pd.Series(0, index=frame.index)
    cdf = df.copy()
    if "yards_per_target" in cdf.columns and not cdf["yards_per_target"].isna().all():
        cdf["_ryds_t"] = cdf["yards_per_target"]
    else:
        cdf["_ryds_t"] = col0(cdf, "receiving_yards") / col0(cdf, "targets").replace(0, pd.NA)
    cdf["_fpr"] = col0(cdf, "fantasy_points_ppr") / col0(cdf, "receptions").replace(0, pd.NA)
    cdf["_fpo"] = col0(cdf, "fantasy_points_ppr") / (col0(cdf, "targets") + col0(cdf, "carries")).replace(0, pd.NA)

    adv = []  # (label, display, raw_value, comparison_series)
    targets = r.get("targets")
    receptions = r.get("receptions")
    carries = r.get("carries")
    if pd.notna(r.get("target_share")):
        adv.append(("Target %", f"{round(r['target_share'] * 100, 1)}%", r["target_share"], cdf.get("target_share")))
    if pd.notna(r.get("avg_snap_pct")):
        adv.append(("Snap %", f"{round(r['avg_snap_pct'] * 100, 1)}%", r["avg_snap_pct"], cdf.get("avg_snap_pct")))
    if pd.notna(r.get("rz20_tgt")):
        adv.append(("<20 RZT", int(r["rz20_tgt"]), r["rz20_tgt"], cdf.get("rz20_tgt")))
    if pd.notna(r.get("rz10_tgt")):
        adv.append(("<10 RZT", int(r["rz10_tgt"]), r["rz10_tgt"], cdf.get("rz10_tgt")))
    if pd.notna(r.get("rz20_pct")):
        adv.append(("<20 RZT%", f"{round(r['rz20_pct'], 1)}%", r["rz20_pct"], cdf.get("rz20_pct")))
    if pd.notna(r.get("rz10_pct")):
        adv.append(("<10 RZT%", f"{round(r['rz10_pct'], 1)}%", r["rz10_pct"], cdf.get("rz10_pct")))
    if pd.notna(r.get("rz20_rush_att")):
        adv.append(("<20 Rush Att", int(r["rz20_rush_att"]), r["rz20_rush_att"], cdf.get("rz20_rush_att")))
    if pd.notna(r.get("rz10_rush_att")):
        adv.append(("<10 Rush Att", int(r["rz10_rush_att"]), r["rz10_rush_att"], cdf.get("rz10_rush_att")))
    if pd.notna(r.get("rz5_rush_att")):
        adv.append(("<5 Rush Att", int(r["rz5_rush_att"]), r["rz5_rush_att"], cdf.get("rz5_rush_att")))
    if pd.notna(r.get("rz20_rush_pct")):
        adv.append(("<20 Rush%", f"{round(r['rz20_rush_pct'], 1)}%", r["rz20_rush_pct"], cdf.get("rz20_rush_pct")))
    if pd.notna(r.get("rz10_rush_pct")):
        adv.append(("<10 Rush%", f"{round(r['rz10_rush_pct'], 1)}%", r["rz10_rush_pct"], cdf.get("rz10_rush_pct")))
    if pd.notna(r.get("rz5_rush_pct")):
        adv.append(("<5 Rush%", f"{round(r['rz5_rush_pct'], 1)}%", r["rz5_rush_pct"], cdf.get("rz5_rush_pct")))
    if pd.notna(r.get("rush_att_5plus")):
        adv.append(("5+ Yd Rush Att", int(r["rush_att_5plus"]), r["rush_att_5plus"], cdf.get("rush_att_5plus")))
    if pd.notna(targets):
        adv.append(("Targets", int(targets), targets, cdf.get("targets")))
    if pd.notna(receptions):
        adv.append(("Receptions", int(receptions), receptions, cdf.get("receptions")))
    ryds_t = r.get("yards_per_target")
    if pd.isna(ryds_t) and pd.notna(targets) and pd.notna(r.get("receiving_yards")):
        ryds_t = _safe_div(r["receiving_yards"], targets, 1)
    if ryds_t is not None and pd.notna(ryds_t):
        adv.append(("RYDS/T", round(ryds_t, 1), ryds_t, cdf.get("_ryds_t")))
    fpr = _safe_div(ppr, receptions, 2)
    if fpr is not None:
        adv.append(("FP/R", fpr, fpr, cdf.get("_fpr")))
    opportunities = (targets or 0) + (carries or 0) if pd.notna(targets) or pd.notna(carries) else None
    fpo = _safe_div(ppr, opportunities, 2) if opportunities else None
    if fpo is not None:
        adv.append(("FP/O", fpo, fpo, cdf.get("_fpo")))

    return html.Div([
        html.Div([
            html.Span(r.get("player_display_name", "—"), style={"fontSize": "1.4rem", "fontWeight": "800", "color": TEXT, "marginRight": "10px"}),
            html.Span(pos, style={"background": pc + "22", "border": f"1px solid {pc}55", "color": pc,
                                   "fontSize": "11px", "fontWeight": "700", "padding": "3px 9px", "borderRadius": "5px"}),
        ], style={"marginBottom": "4px"}),
        html.Div(f"{r.get('recent_team', '—')} · {season_str} season", style={"color": TDIM, "fontSize": "12.5px", "marginBottom": "20px"}),

        html.Div("OVERVIEW", style={"fontSize": "11px", "fontWeight": "700", "color": TFAINT, "letterSpacing": ".06em", "marginBottom": "10px"}),
        html.Div([_stat_tile(l, v) for l, v in overview], style={"display": "flex", "flexWrap": "wrap", "gap": "10px", "marginBottom": "24px"}),

        html.Div("ADVANCED", style={"fontSize": "11px", "fontWeight": "700", "color": ACCENT, "letterSpacing": ".06em", "marginBottom": "10px"}),
        html.Div([_stat_tile(l, disp, _pct_color(raw, series)) for l, disp, raw, series in adv],
                  style={"display": "flex", "flexWrap": "wrap", "gap": "10px"})
        if adv else html.Div("No advanced data available for this player.", style={"color": TFAINT, "fontSize": "12px"}),
    ])

# ── LIVE RANKINGS · PLAYER STATS POPUP ───────────────────────────────────────
# Season stats per player (per-game averages) pulled from Flock Fantasy into
# data/2026/live_player_stats.csv. Colors = percentile vs. same-position players
# who have played, on a red → yellow → green gradient.
LIVE_STAT_GROUPS = [
    ("GENERAL", None, [("fpts", "FPTS/G", "{:.2f}", False), ("played", "Played", "{:.0f}", False),
                       ("snap_pct", "Snap %", "{:.1f}%", False), ("pos_finish", "Pos Finish", "{:.0f}", True),
                       ("ovr_finish", "Ovr Finish", "{:.0f}", True)]),
    ("PASSING", "pass", [("pass_tds", "Pass TD/G", "{:.2f}", False), ("pass_yds", "Pass Yds/G", "{:.1f}", False)]),
    ("RUSHING", "rush", [("rush_att", "Rush Att/G", "{:.2f}", False), ("rush_tds", "Rush TD/G", "{:.2f}", False),
                         ("rush_yds", "Rush Yds/G", "{:.1f}", False), ("opportunities", "Opportunities/G", "{:.2f}", False)]),
    ("RECEIVING", "rec", [("targets", "Targets/G", "{:.2f}", False), ("rec_yds", "Rec Yds/G", "{:.1f}", False),
                          ("rec_tds", "Rec TD/G", "{:.2f}", False), ("yds_per_target", "Yds/Target", "{:.1f}", False),
                          ("rz_targets", "RZ Targets/G", "{:.2f}", False), ("target_share", "Target %", "{:.1f}%", False)]),
]
LIVE_CORE_GROUPS = {"QB": {"pass", "rush"}, "RB": {"rush", "rec"}, "WR": {"rec"}, "TE": {"rec"}}

def _grad_color(pct):
    """0 → red, 0.5 → yellow, 1 → green."""
    pct = max(0.0, min(1.0, pct))
    red, yel, grn = (224, 91, 91), (240, 196, 76), (52, 211, 153)
    a, b, t = (red, yel, pct / 0.5) if pct < 0.5 else (yel, grn, (pct - 0.5) / 0.5)
    return "rgb({},{},{})".format(*[round(x + (y - x) * t) for x, y in zip(a, b)])

def _num(v):
    try:
        f = float(v)
        return None if pd.isna(f) else f
    except (TypeError, ValueError):
        return None

def _live_stat_tile(label, text, color=None):
    c = color or TEXT
    return html.Div([
        html.Div(text, style={"fontFamily": FONT_MONO, "fontWeight": "800", "fontSize": "17px", "color": c}),
        html.Div(label, style={"fontSize": "10.5px", "color": TFAINT, "fontWeight": "700", "letterSpacing": ".05em",
                               "textTransform": "uppercase", "marginTop": "4px"}),
    ], style={"background": (color + "14") if color and color.startswith("#") else SURF2,
              "border": f"1px solid {BORDER}", "borderLeft": f"3px solid {c}", "borderRadius": "8px",
              "padding": "10px 12px", "minWidth": "112px"})

def render_live_player_popup(player_name):
    if flock_live.empty: return None
    lr = flock_live[flock_live["player"] == player_name]
    if lr.empty: return None
    lr = lr.iloc[0]
    pos = str(lr["position"]); pc = POS_C.get(pos, TEXT)
    st = live_stats[live_stats["player"] == player_name] if not live_stats.empty else pd.DataFrame()
    header = html.Div([
        html.Div([
            html.Span(player_name, style={"fontSize": "1.4rem", "fontWeight": "800", "color": TEXT, "marginRight": "10px"}),
            html.Span(lr["consensus_pos_rank"], style={"background": pc + "22", "border": f"1px solid {pc}55", "color": pc,
                      "fontSize": "11px", "fontWeight": "700", "padding": "3px 9px", "borderRadius": "5px"}),
        ], style={"marginBottom": "4px"}),
        html.Div(f"{lr.get('team', '—')} · #{int(lr['consensus_rank'])} in your Live Rankings · 2026 season, per-game averages",
                 style={"color": TDIM, "fontSize": "12.5px", "marginBottom": "18px"}),
    ])
    if st.empty:
        return html.Div([header, html.Div("No 2026 stats yet for this player.", style={"color": TFAINT, "fontSize": "12.5px"})])
    row = st.iloc[0]
    # comparison pool: same position, has played
    pool_names = set(flock_live[flock_live["position"] == pos]["player"])
    pool = live_stats[live_stats["player"].isin(pool_names)].copy()
    pool = pool[pd.to_numeric(pool["played"], errors="coerce").fillna(0) > 0]
    core = LIVE_CORE_GROUPS.get(pos, set())
    sections = []
    for title, gkey, stats in LIVE_STAT_GROUPS:
        tiles = []
        for key, label, fmt, lower_better in stats:
            raw = row.get(key)
            v = _num(raw)
            if v is None:
                if str(raw).strip().upper() == "INJ":
                    tiles.append(_live_stat_tile(label, "INJ", TFAINT))
                continue
            if gkey and gkey not in core and v == 0:
                continue                      # e.g. no passing stats for a RB
            series = pd.to_numeric(pool.get(key), errors="coerce").dropna() if key in pool else pd.Series(dtype=float)
            color = None
            if len(series) >= 5:
                pct = ((series > v).sum() + 0.5 * (series == v).sum()) / len(series) if lower_better \
                      else ((series < v).sum() + 0.5 * (series == v).sum()) / len(series)
                color = _grad_color(pct)
            tiles.append(_live_stat_tile(label, fmt.format(v), color))
        if tiles:
            sections.append(html.Div([
                html.Div(title, style={"fontSize": "11px", "fontWeight": "700", "color": TFAINT if title == "GENERAL" else ACCENT,
                                       "letterSpacing": ".06em", "marginBottom": "10px"}),
                html.Div(tiles, style={"display": "flex", "flexWrap": "wrap", "gap": "10px", "marginBottom": "20px"}),
            ]))
    legend = html.Div([
        html.Span("Color vs. other " + pos + "s: ", style={"color": TFAINT}),
        html.Span("worse", style={"color": _grad_color(0)}), html.Span(" → ", style={"color": TFAINT}),
        html.Span("average", style={"color": _grad_color(.5)}), html.Span(" → ", style={"color": TFAINT}),
        html.Span("better", style={"color": _grad_color(1)}),
    ], style={"fontSize": "11.5px", "fontWeight": "600"})
    return html.Div([header, *sections, legend])

@app.callback(
    Output("player-modal-overlay", "style"),
    Output("player-modal-body", "children"),
    Input({"type": "hist-grid", "pos": ALL}, "cellClicked"),
    Input({"type": "live-grid", "index": ALL}, "cellClicked"),
    Input("modal-close-btn", "n_clicks"),
    State("season", "value"),
    prevent_initial_call=True,
)
def toggle_player_modal(grid_clicks, live_clicks, close_click, season_str):
    hidden = {"display": "none"}
    visible = {"position": "fixed", "top": 0, "left": 0, "right": 0, "bottom": 0,
               "background": "rgba(0,0,0,0.6)", "zIndex": 1000, "display": "flex",
               "alignItems": "center", "justifyContent": "center"}
    trig = ctx.triggered_id
    if trig is None or trig == "modal-close-btn" or not isinstance(trig, dict):
        return hidden, []

    cell = ctx.triggered[0]["value"] if ctx.triggered else None
    if not cell or cell.get("colId") != "Player":
        return hidden, []
    if trig.get("type") == "live-grid":
        body = render_live_player_popup(cell.get("value"))
        return (visible, body) if body is not None else (hidden, [])

    pos = trig.get("pos")

    player_name = cell.get("value")
    if not player_name or season_str == "2026":
        return hidden, []

    df = get_data(season_str)[pos]
    row = df[df["player_display_name"] == player_name]
    if row.empty:
        return hidden, []

    return visible, _render_player_profile(row.iloc[0], df, pos, season_str)

# ── SOS 2026 ──────────────────────────────────────────────────────────────────
# ── SOS 2026 · PLAYOFF MATCHUP GRID (Weeks 15–17) ─────────────────────────────
# data/2026/sos_playoffs.csv, from FantasyPoints' Weeks 15–17 matchup grids (@KyleM_FF):
# position, sort_rank (their order: combined ease Wks 15–17), team, week, opponent,
# raw_fpg (fantasy points per game the opponent allows to the position) and
# adj_fpg (schedule-adjusted points allowed vs. an average defense).
# Each cell is split diagonally: top-left colored by raw FPG, bottom-right by schedule-adjusted FPG.
SOS_STOPS = [(0.0, (214, 86, 70)), (0.33, (233, 145, 76)), (0.6, (234, 199, 90)), (1.0, (76, 182, 112))]

def _sos_color(t):
    t = max(0.0, min(1.0, t))
    for (t0, c0), (t1, c1) in zip(SOS_STOPS, SOS_STOPS[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return "#%02x%02x%02x" % tuple(round(a + (b - a) * f) for a, b in zip(c0, c1))
    return "#%02x%02x%02x" % SOS_STOPS[-1][1]

def _sos_cell(r, lo, hi, amax):
    raw_c = _sos_color((r["raw_fpg"] - lo) / (hi - lo) if hi > lo else 0.5)
    adj_c = _sos_color(0.5 + r["adj_fpg"] / (2 * amax) if amax else 0.5)
    adj = f"{r['adj_fpg']:+.1f}" if abs(r["adj_fpg"]) >= 0.05 else "-0.0" if r["adj_fpg"] < 0 else "+0.0"
    return html.Div([
        html.Span(f"{r['raw_fpg']:.1f}", className="sosg-raw"),
        html.Span(r["opponent"], className="sosg-opp"),
        html.Span(adj, className="sosg-adj"),
    ], className="sosg-cell",
       style={"background": f"linear-gradient(to bottom right, {raw_c} 0%, {raw_c} 40%, {adj_c} 60%, {adj_c} 100%)"})

def render_sos26_grid(pos):
    d = sos_playoffs[sos_playoffs["position"] == pos]
    if d.empty: return empty_msg("No playoff matchup grid loaded for " + pos)
    defs = d.drop_duplicates("opponent")
    lo, hi = float(defs["raw_fpg"].min()), float(defs["raw_fpg"].max())
    amax = float(defs["adj_fpg"].abs().max())
    weeks = sorted(d["week"].unique())
    head = html.Div([html.Div("", className="sosg-rk"), html.Div("TEAM", className="sosg-team sosg-h")] +
                    [html.Div(f"WK {w}", className="sosg-h sosg-wk") for w in weeks], className="sosg-row sosg-head")
    rows = []
    for rk, g in d.sort_values(["sort_rank", "week"]).groupby("sort_rank", sort=True):
        g = g.sort_values("week")
        team = g["team"].iloc[0]
        rows.append(html.Div([html.Div(str(rk), className="sosg-rk"), html.Div(team, className="sosg-team")] +
                             [_sos_cell(r, lo, hi, amax) for r in g.to_dict("records")], className="sosg-row"))
    return html.Div([head, *rows], className="sosg")

def render_sos26():
    legend = html.Div([
        html.Div([html.Span("Schedule got harder", className="sosg-lgd-l"),
                  html.Div(className="sosg-bar", style={"background": "linear-gradient(90deg," + ",".join(
                      f"{_sos_color(t)} {t * 100:.0f}%" for t, _ in SOS_STOPS) + ")"}),
                  html.Span("Schedule got easier", className="sosg-lgd-r")], className="sosg-lgd"),
        html.Div([html.Div([html.Span("14.0", className="sosg-raw"), html.Span("OPP", className="sosg-opp"),
                            html.Span("+1.5", className="sosg-adj")], className="sosg-cell sosg-demo",
                           style={"background": f"linear-gradient(to bottom right, {_sos_color(.45)} 40%, {_sos_color(.85)} 60%)"}),
                  html.Span(["▲ top-left = ", html.B("raw FPG allowed"), " to the position (colored vs. all 32 defenses) · ",
                             "▼ bottom-right = ", html.B("schedule-adjusted FPG allowed"), " (+ = allows more than its schedule suggests)"],
                            className="sosg-key")], style={"display": "flex", "alignItems": "center", "gap": "12px"}),
    ], style={"marginBottom": "14px"})
    return html.Div([
        sec("2026 Playoff SOS · Weeks 15–17",
            sub="Fantasy playoff matchups by position · teams sorted by combined matchup ease for Weeks 15–17 "
                "(FantasyPoints grid, @KyleM_FF) · #1 = easiest playoff schedule."),
        dcc.RadioItems(id="sos26-pos", options=[{"label": p, "value": p} for p in ("QB", "RB", "WR", "TE")], value="QB",
                       inline=True, className="sosg-pos", inputStyle={"display": "none"}),
        legend,
        html.Div(id="sos26-grid", children=render_sos26_grid("QB")),
    ])

@app.callback(Output("sos26-grid", "children"), Input("sos26-pos", "value"), prevent_initial_call=True)
def _sos26_pos(pos):
    return render_sos26_grid(pos or "QB")

# ── SOS HISTORICAL ────────────────────────────────────────────────────────────
@app.callback(Output("sos-h-c", "children"), Input("sos-h-pos", "value"), Input("season", "value"))
def render_sos_h(pos, season_str):
    if season_str == "2026": return html.Div()
    df = get_data(season_str)["SOS"]
    if df.empty: return empty_msg()
    tc = next((c for c in ["team", "recent_team", "opponent_team"] if c in df.columns), df.columns[0])
    sos = df[df["position"] == pos].sort_values("avg_pts_allowed", ascending=False).copy()
    sos["avg_pts_allowed"] = sos["avg_pts_allowed"].round(2)
    cols = [c for c in [tc, "avg_pts_allowed", "sos_rank"] if c in sos.columns]
    rn = {tc: "Team", "avg_pts_allowed": "Avg Pts Allowed", "sos_rank": "SOS Rank"}
    records = sos[cols].rename(columns=rn).fillna("—").to_dict("records")
    defs = [{"field": c, "headerName": c, "sortable": True, "resizable": True, "flex": 1, "minWidth": 120,
             **({"pinned": "left", "width": 90, "minWidth": 90, "flex": 0, "cellStyle": {"fontWeight": "700", "fontFamily": FONT_MONO}} if c == "Team" else {})}
            for c in list(rn.values()) if c in (records[0] if records else {})]
    return make_grid("sos-h-g", records, defs, 560)

# ── DRAFT NOTES RENDERING ──────────────────────────────────────────────────────
def _render_must():
    col1 = html.Div([
        html.Div("MUST DRAFTS", style={"fontSize": "12px", "fontWeight": "700", "color": GREEN, "letterSpacing": ".06em", "marginBottom": "12px"}),
        *[html.Div([
            html.Div(k.upper(), style={"fontSize": "10.5px", "fontWeight": "700", "color": TFAINT, "letterSpacing": ".06em", "borderBottom": f"1px solid {BORDER}", "paddingBottom": "6px", "marginTop": "16px", "marginBottom": "8px"}),
            *[html.Div(p, className="draft-g") for p in v]
          ]) for k, v in MUST_DRAFT.items()]
    ], style={"flex": "1"})
    col2 = html.Div([
        html.Div("MUST AVOIDS", style={"fontSize": "12px", "fontWeight": "700", "color": RED, "letterSpacing": ".06em", "marginBottom": "12px"}),
        *[html.Div([
            html.Div(k.upper(), style={"fontSize": "10.5px", "fontWeight": "700", "color": TFAINT, "letterSpacing": ".06em", "borderBottom": f"1px solid {BORDER}", "paddingBottom": "6px", "marginTop": "16px", "marginBottom": "8px"}),
            *[html.Div(p, className="draft-r") for p in v]
          ]) for k, v in MUST_AVOID.items()]
    ], style={"flex": "1"})
    return html.Div([col1, col2], style={"display": "flex", "gap": "28px"})

def _render_target():
    items = list(TARGET_PICKS.items())
    mid = (len(items) + 1) // 2
    def col(subset):
        return [html.Div([
            html.Div(r.upper(), style={"fontSize": "10.5px", "fontWeight": "700", "color": TFAINT, "letterSpacing": ".06em", "borderBottom": f"1px solid {BORDER}", "paddingBottom": "6px", "marginTop": "16px", "marginBottom": "8px"}),
            *[html.Div(p, className="draft-p") for p in ps]
        ]) for r, ps in subset]
    return html.Div([
        html.Div([html.Div("FAVORITE PICKS BY ROUND", style={"fontSize": "12px", "fontWeight": "700", "color": ACCENT, "letterSpacing": ".06em", "marginBottom": "12px"}), *col(items[:mid])], style={"flex": "1"}),
        html.Div(col(items[mid:]), style={"flex": "1", "marginTop": "38px"}),
    ], style={"display": "flex", "gap": "28px"})

def _render_uv():
    cards = []
    for p in UNDERVALUED:
        pc = POS_C.get(p["pos"], TEXT)
        card = html.Div([
            html.Div([
                html.Span(p["name"], style={"fontSize": "1.05rem", "color": TEXT, "fontWeight": "700", "marginRight": "10px"}),
                html.Span(f"{p['pos']} · {p['team']}", style={"background": pc + "22", "border": f"1px solid {pc}55", "color": pc, "fontSize": "10.5px", "fontWeight": "700", "padding": "3px 9px", "borderRadius": "5px"}),
            ], style={"marginBottom": "6px"}),
            html.Div(f"Projected {p['proj_rank']} · ADP round {p['adp']}", style={"color": TDIM, "fontSize": "11.5px", "marginBottom": "12px"}),
            *[html.Div(b, className="draft-p") for b in p["bullets"]],
        ], className="coach-card")
        cards.append(card)
    left, right = cards[0::2], cards[1::2]
    return html.Div([
        html.Div("UNDERVALUED PLAYERS · 2026 TARGETS", style={"fontSize": "12px", "fontWeight": "700", "color": ACCENT, "letterSpacing": ".06em", "marginBottom": "16px"}),
        html.Div([html.Div(left, style={"flex": "1"}), html.Div(right, style={"flex": "1"})], style={"display": "flex", "gap": "16px"}),
    ])

@app.callback(
    Output("draft-c", "children"),
    Output("btn-must", "className"), Output("btn-target", "className"), Output("btn-uv", "className"),
    Input("btn-must", "n_clicks"), Input("btn-target", "n_clicks"), Input("btn-uv", "n_clicks"),
    prevent_initial_call=True,
)
def toggle_draft(nm, nt, nu):
    t = ctx.triggered_id
    if t == "btn-target": return _render_target(), "toggle-btn", "toggle-btn active", "toggle-btn"
    if t == "btn-uv": return _render_uv(), "toggle-btn", "toggle-btn", "toggle-btn active"
    return _render_must(), "toggle-btn active", "toggle-btn", "toggle-btn"

# ── PLAY CALLERS ──────────────────────────────────────────────────────────────
def _render_playcallers():
    adf = get_data("2025")["ANALYTICS"]
    arow = {} if adf.empty else {r["team"]: r for r in adf.to_dict("records")}

    def _avg_spread(col):
        if adf.empty or col not in adf.columns:
            return 0, 1
        avg = adf[col].mean()
        spread = (adf[col] - avg).abs().max()
        return round(avg, 2), round(spread, 2) or 1

    run_avg, run_spread = _avg_spread("run_rate")
    pass_avg, pass_spread = _avg_spread("pass_rate")
    rz_avg, rz_spread = _avg_spread("rz_conv_pct")

    records = []
    for r, t, pc, co in PLAY_CALLERS:
        abbr = PLAYCALLER_TEAM_ABBR.get(t)
        a = arow.get(abbr, {})
        records.append({
            "Rk": r, "Team": t, "Play Caller": pc,
            "Run Rate": a.get("run_rate"),
            "Pass Rate": a.get("pass_rate"),
            "RZ Conv%": a.get("rz_conv_pct"),
            "2025 Record": TEAM_RECORD_2025.get(abbr, "—"),
        })
    pct_fmt = {"function": "params.value == null ? '—' : params.value + '%'"}
    defs = [
        {"field": "Rk", "headerName": "#", "pinned": "left", "width": 60, "minWidth": 60, "flex": 0,
         "sortable": True, "cellStyle": {"color": TFAINT, "fontFamily": FONT_MONO}},
        {"field": "Team", "headerName": "Team", "width": 150, "minWidth": 150, "flex": 0, "sortable": True,
         "cellStyle": {"fontWeight": "700", "color": TEXT}},
        {"field": "Play Caller", "headerName": "Play Caller", "flex": 1, "minWidth": 170, "sortable": True,
         "cellStyle": {"color": ACCENT, "fontWeight": "600"}},
        {"field": "Run Rate", "headerName": "2025 Run Rate", "width": 130, "minWidth": 130, "flex": 0,
         "sortable": True, "valueFormatter": pct_fmt, "cellStyle": heat_style_avg(run_avg, run_spread)},
        {"field": "Pass Rate", "headerName": "2025 Pass Rate", "width": 135, "minWidth": 135, "flex": 0,
         "sortable": True, "valueFormatter": pct_fmt, "cellStyle": heat_style_avg(pass_avg, pass_spread)},
        {"field": "RZ Conv%", "headerName": "2025 RZ Conv%", "width": 135, "minWidth": 135, "flex": 0,
         "sortable": True, "valueFormatter": pct_fmt, "cellStyle": heat_style_avg(rz_avg, rz_spread)},
        {"field": "2025 Record", "headerName": "2025 Record", "width": 130, "minWidth": 130, "flex": 0,
         "sortable": True, "cellStyle": {"color": TDIM, "fontFamily": FONT_MONO, "fontWeight": "600"}},
    ]
    return html.Div([
        sec("2026 Offensive Play Callers",
            sub="Who actually calls plays for each team — the highlighted name — plus how that offense performed in 2025. Click a column to sort."),
        make_grid("g-playcallers", records, defs, 760),
    ])

# ── O-LINE ────────────────────────────────────────────────────────────────────
def _trend_arrow(t):
    return {"up": ("↑", GREEN), "up2": ("↑↑", GREEN), "down": ("↓", RED), "flat": ("–", TFAINT)}[t]

def _render_oline_hist(season_str):
    if season_str != "2025":
        return html.Div([sec(f"O-Line Run Block Rating · {season_str}"),
                          empty_msg("O-Line run block ratings are only tracked for the 2025 board.")])
    records = []
    for rk, team, trend, cohesion, rank26, qb_runs in OLINE_2025_DATA:
        sym, _ = _trend_arrow(trend)
        records.append({"Rk": rk, "Team": team, "Trend": sym, "Cohesion": cohesion,
                         "26 Rank": rank26, "QB Runs": "✓" if qb_runs else "—"})
    defs = [
        {"field": "Rk", "headerName": "2025 OL", "pinned": "left", "width": 80, "minWidth": 80, "flex": 0,
         "sortable": True, "cellStyle": {"color": TFAINT, "fontFamily": FONT_MONO}},
        {"field": "Team", "headerName": "Team", "width": 90, "minWidth": 90, "flex": 0, "sortable": True,
         "cellStyle": {"fontWeight": "700", "color": TEXT, "fontFamily": FONT_MONO}},
        {"field": "Trend", "headerName": "Trend", "width": 90, "minWidth": 90, "flex": 0, "sortable": True,
         "cellStyle": {"function": f"""(function(p){{
             var m={{"↑":"{GREEN}","↑↑":"{GREEN}","↓":"{RED}","–":"{TFAINT}"}};
             return {{color:m[p.value]||"{TFAINT}",fontWeight:"800",textAlign:"center"}};
         }})(params)"""}},
        {"field": "Cohesion", "headerName": "Cohesion", "flex": 1, "minWidth": 110, "sortable": True,
         "cellStyle": heat_style("Cohesion")},
        {"field": "26 Rank", "headerName": "26 Rank", "flex": 1, "minWidth": 110, "sortable": True,
         "cellStyle": heat_style("26 Rank")},
        {"field": "QB Runs", "headerName": "QB Runs", "width": 100, "minWidth": 100, "flex": 0, "sortable": True,
         "cellStyle": {"color": ACCENT, "fontWeight": "700", "textAlign": "center"}},
    ]
    return html.Div([
        sec("2025 O-Line Run Block Rating",
            sub="2025 season O-line rank, trend, unit cohesion (1-5), projected 2026 rank, and whether the QB adds rushing juice. Click a column to sort."),
        make_grid("g-oline-h", records, defs, 900),
    ])

# ── COACHING CHANGES ──────────────────────────────────────────────────────────
def _render_coaching():
    cards = []
    for c in COACHING_CHANGES:
        imp = c["impact"]
        border_c = GREEN if imp == "POSITIVE" else (RED if imp == "NEGATIVE" else TFAINT)
        chip_style = lambda col: {"background": col + "18", "border": f"1px solid {col}44", "color": col,
                                   "fontSize": "10.5px", "fontWeight": "700", "padding": "3px 9px",
                                   "borderRadius": "5px", "marginRight": "6px", "marginBottom": "6px", "display": "inline-block"}
        up_chips = html.Div([html.Span(f"↑ {p}", style=chip_style(GREEN)) for p in c["up"]]) if c["up"] else html.Div()
        down_chips = html.Div([html.Span(f"↓ {p}", style=chip_style(RED)) for p in c["down"]]) if c["down"] else html.Div()
        card = html.Div([
            html.Div([
                html.Span(c["team"], style={"fontSize": "1.2rem", "color": ACCENT, "fontWeight": "800", "letterSpacing": ".02em", "marginRight": "10px", "fontFamily": FONT_MONO}),
                html.Span(imp, style={"background": border_c + "22", "border": f"1px solid {border_c}55", "color": border_c, "fontSize": "10px", "padding": "3px 9px", "borderRadius": "5px", "fontWeight": "700"}),
            ], style={"display": "flex", "alignItems": "center", "marginBottom": "4px"}),
            html.Div(c["full"], style={"color": TDIM, "fontSize": "12px", "marginBottom": "12px"}),
            html.Div([
                html.Span(c["out"], style={"color": RED, "fontSize": "12.5px", "fontWeight": "600"}),
                html.Span(" → ", style={"color": TFAINT}),
                html.Span(c["new_hc"], style={"color": GREEN, "fontSize": "12.5px", "fontWeight": "600"}),
            ], style={"marginBottom": "2px"}),
            html.Div(f"from {c['prev']}", style={"color": TFAINT, "fontSize": "11px", "marginBottom": "10px"}),
            html.Div(c["style"], style={"color": TEXT, "fontSize": "12px", "marginBottom": "10px", "fontStyle": "italic"}),
            html.Div(c["note"], style={"color": TEXT, "fontSize": "12.5px", "lineHeight": "1.6", "marginBottom": "12px"}),
            up_chips, down_chips,
        ], className=f"coach-card {'pos' if imp=='POSITIVE' else 'neg' if imp=='NEGATIVE' else 'neu'}")
        cards.append(card)
    left, right = cards[0::2], cards[1::2]
    return html.Div([
        sec("2026 Coaching Changes", sub="↑ = players likely to benefit · ↓ = players facing uncertainty"),
        html.Div([
            html.Div(left, style={"flex": "1", "display": "flex", "flexDirection": "column", "gap": "14px"}),
            html.Div(right, style={"flex": "1", "display": "flex", "flexDirection": "column", "gap": "14px"}),
        ], style={"display": "flex", "gap": "14px"}),
    ])

# ── RUN ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=False, port=8050)
