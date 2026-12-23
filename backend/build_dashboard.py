#!/usr/bin/env python3
"""
Premier Energies After-Sales Dashboard — Builder

HOW TO USE:
1. Run ingest.py first to produce data.db
2. Then run this script: python build_dashboard.py
3. Outputs ../frontend/index.html (dashboard UI) — data.db is fetched at runtime

TO ADD A NEW MONTH:
- Update the MONTHS and MLABEL constants in the HTML template below (search for const MONTHS)
- The data itself comes from ingest.py, not this file

INSTALL REQUIREMENT:
No extra packages needed beyond standard Python
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

with open(os.path.join(BASE_DIR, "favicon_b64.txt"), encoding="utf-8") as f:
    favicon_b64 = f.read().strip()
with open(os.path.join(BASE_DIR, "hero_b64.txt"), encoding="utf-8") as f:
    hero_b64 = f.read().strip()

with open(os.path.join(BASE_DIR, "header_b64.txt"), encoding="utf-8") as f:
    header_b64 = f.read().strip()

# glass ball with liquid, used by the rail button, the phone button and the panel header
ORB = ('<span class="ask-x" aria-hidden="true"><span class="ask-shadow"></span><span class="ask-y"><span class="ask-ball">'
       '<span class="ask-slosh"><span class="ask-wave ask-w1"></span><span class="ask-wave ask-w2"></span><span class="ask-glow"></span>'
       '<span class="ask-wave ask-w3"></span><span class="ask-cur"></span><span class="ask-bub"></span><span class="ask-bub"></span></span>'
       '<span class="ask-glass"></span></span></span></span>')

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dashboard 2026</title>
<link rel="icon" type="image/png" href="data:image/png;base64,__FAVICON__">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js" integrity="sha384-9nhczxUqK87bcKHh20fSQcTGD4qq5GhayNYSYWqwBkINBhOfQLg/P5HG5lF1urn4" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/sql.js@1.10.3/dist/sql-wasm.min.js" integrity="sha384-duTnTXzdX2OJqAotlbsY+3m2wDVo2ups6zXrknvFg2oMp8ldxmiMP8USHQmRu6z0" crossorigin="anonymous"></script>
<style>
/* ==========================================================================
   Design tokens — sampled from design reference/Shopeers dashboard — editable.png
   Scale: PNG 1878px = 1440px design viewport (÷1.3). See restyle-log.md.
   ========================================================================== */
:root{
  /* surfaces — light theme */
  --bg-app:#f5f5f7;
  --bg-surface:#ffffff;
  --bg-subtle:#fafafc;
  --bg-muted:#eeeef0;
  /* glass material (Liquid Glass v2, dark-canvas intensity) */
  --glass:rgba(255,255,255,.58);
  --glass-2:rgba(255,255,255,.48);
  --glass-brd:rgba(0,0,0,.056);
  --glass-brd-2:rgba(0,0,0,.04);
  --sheen:linear-gradient(180deg,rgba(255,255,255,.74),rgba(255,255,255,.5));
  --shadow-card:0 1px 2px rgba(0,0,0,.05),0 10px 30px rgba(0,0,0,.07),inset 0 1px 0 rgba(255,255,255,.7);
  --row-tint:rgba(0,0,0,.02);
  /* borders */
  --border:#eeeef1;
  --border-strong:#e2e3e6;
  --grid:rgba(0,0,0,.05);
  /* text */
  --text-1:#191b1e;
  --text-2:#5b5d62;
  --text-3:#6e7076; /* sampled #85858f = 3.65:1 on white, AA fail — darkened, hue kept */
  --text-4:#a3a3ab; /* decorative/disabled only, never body text */
  /* brand */
  --primary:#2861ff;
  --primary-600:#1f4fe0;
  --primary-50:#eff4ff;
  --primary-100:#d6e2ff;
  --primary-bar:#4e7cff;
  /* semantic — text shades AA-checked; tint bgs as sampled */
  --success:#147a58;   /* sampled #43ba8b fails AA as text (2.2:1 on tint) */
  --success-tone:#2ea276; /* chart fill, ≥3:1 on white */
  --success-50:#eaf8f1;
  --danger:#d93064;    /* sampled #eb4776 fails AA as text on white */
  --danger-50:#fceaf0;
  --warn-text:#b45309; /* sampled orange fails AA as text */
  --warning:#ea6a10;   /* chart fill / accents, ≥3:1 */
  --warning-50:#fff3ea;
  /* misc viz */
  --gauge-on:#42c78b;
  --gauge-off:#d2d3d6;
  --tooltip-bg:#191b1e;
  /* KPI icon slots — per-metric accent (closed/rate/tat/wip) */
  --k1:#0071e3; --k2:#248a3d; --k3:#b25000; --k4:#8a3b12;
  /* 8 chart slots — category order CAT_ORDER; all ≥3:1 vs white except c6 (unused slot, see log) */
  --c0:#2861ff; --c1:#ea6a10; --c2:#2ea276; --c3:#eb4776;
  --c4:#8b5cf6; --c5:#0f9aa5; --c6:#f5b400; --c7:#94949d;
  /* type */
  --font:system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
  --fs-display:36px; --fs-h1:21px; --fs-kpi:27px; --fs-h2:16px; --fs-h3:15px; --fs-kpi-label:11.5px; --fs-kpi-sub:11px;
  --fs-body:14px; --fs-small:12px; --fs-micro:11px; --fs-chip:10.5px;
  /* spacing (4px scale) */
  --s-1:4px; --s-2:8px; --s-3:12px; --s-4:16px; --s-5:20px;
  --s-6:24px; --s-8:32px; --s-10:40px;
  /* radius */
  --r-xl:20px; --r-lg:12px; --r-md:10px; --r-sm:6px; --r-pill:999px;
  /* elevation — reference is flat; hover shadows estimated (static PNG) */
  --shadow-0:none;
  --shadow-1:0 1px 2px rgba(16,24,40,.04);
  --shadow-2:0 4px 16px rgba(16,24,40,.06);
  --shadow-3:0 12px 32px rgba(16,24,40,.12);
  --focus-ring:0 0 0 3px rgba(40,97,255,.25);
  /* component dims */
  --rail-w:216px;
  --topbar-h:56px;    /* sampled 57px */
  --h-nav:44px;
  --h-kpi:0px;
  --h-chart:280px;
  --h-chart-tall:300px;
  --h-hero:340px;
  --h-table:520px;
  --h-row:56px;
  --h-pill:24px;
  --h-ctl:38px;       /* filter select / reset height */
  --h-btn-sm:36px;
  --h-touch:44px;
  --w-page:1600px;
  --w-fg-min:120px;
  --w-kpi-min:220px;
  --w-g2:440px;
  --w-g3:320px;

  --w-cell:56px;
  --w-pop:340px;
  --w-search-open:248px;
  --w-search-min:240px;
  --w-jump:56px;
  --logo:96px;        /* loading logo */
  --logo-s:30px;      /* rail/topbar brand mark */
  --bw:1px;
  --bw-2:2px;
  /* glass skin literals */
  --edge:16px; --blur:19px; --blur-sm:14px; --blur-lg:24px; --n-lift:-1px; --ring-inset:inset 0 0 0 1px var(--primary-100);
  /* prototype-match round 2 */
  --chip-bg:rgba(0,0,0,.05); --knob:linear-gradient(135deg,#ffd60a,#ff9f0a); --knob-w:52px; --knob-d:23px;
  --knob-h:30px; --knob-r:15px; --knob-oy:2.5px; --knob-ox:3px; --knob-slide:22px; --knob-light:linear-gradient(135deg,#4f8cff,#0a84ff); --tool-fs:12px; --tool-py:7px; --tool-px:12px; --mchip-py:5px; --mchip-px:10px;
  --mark:linear-gradient(135deg,#4d9bff,#0a84ff); --mark-glow:0 4px 14px rgba(10,132,255,.3);
  --icon-badge:26px; --icon-badge-m:26px; --icon-pad:6px; --icon-pad-m:6px; --icon-r:8px; --chip-r:7px; --chip-px:7px;
  --fs-nav:12.5px; --fs-label:9.5px; --fs-brand:13px; --fs-foot:10px; --nav-py:8px; --nav-px:10px; --nav-r:9px; --nav-ic:16px; --nav-ic-r:5px;
  --knob-shadow:0 2px 8px rgba(0,0,0,.35); --pad-tiny:2px; --fpanel-vacant:180px; --fpanel-w:880px; --hero-photo:url("data:image/jpeg;base64,__HERO_BG__") center/cover no-repeat fixed;
}

/* ---------- base ---------- */
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:var(--font);font-size:var(--fs-body);line-height:1.5;color:var(--text-1);background:var(--hero-photo) var(--bg-app);-webkit-font-smoothing:antialiased;transition:background .45s cubic-bezier(.34,1.3,.64,1),color .45s cubic-bezier(.34,1.3,.64,1)}
button,input,select{font-family:var(--font)}
:focus-visible{outline:none;box-shadow:var(--focus-ring)}
[id^="sec-"]{scroll-margin-top:calc(var(--topbar-h) + var(--s-4))}

/* ---------- left rail ---------- */
.rail{position:fixed;left:0;top:0;bottom:0;width:var(--rail-w);background:var(--bg-surface);border-right:var(--bw) solid var(--border);display:flex;flex-direction:column;z-index:30}
.rail-brand{display:flex;align-items:center;gap:var(--s-3);height:var(--topbar-h);padding:0 var(--s-5);border-bottom:var(--bw) solid var(--border);flex:none}
.rail-logo{width:var(--logo-s);height:var(--logo-s);object-fit:contain;flex:none}
.rail-name{font-size:var(--fs-h3);font-weight:600;letter-spacing:-.01em}
.rail-label{font-size:var(--fs-micro);font-weight:500;color:var(--text-3);text-transform:uppercase;letter-spacing:.04em;padding:var(--s-5) var(--s-5) var(--s-2)}
.rail-nav{display:flex;flex-direction:column;padding:0 var(--s-3)}
.rl{display:flex;align-items:center;gap:var(--s-3);height:var(--h-nav);padding:0 var(--s-3);border-radius:var(--r-md);color:var(--text-1);font-size:var(--fs-body);font-weight:500;text-decoration:none;transition:background .15s}
.rl svg{width:var(--s-5);height:var(--s-5);flex:none;color:var(--text-2)}
.rl:hover{background:var(--bg-subtle)}
.rl.active{background:var(--primary-50);color:var(--primary-600)}
.rl.active svg{color:var(--primary-600)}
.rail-foot{margin-top:auto;padding:var(--s-4) var(--s-5);border-top:var(--bw) solid var(--border)}
.rail-foot-k{font-size:var(--fs-micro);font-weight:500;color:var(--text-3);text-transform:uppercase;letter-spacing:.04em}
.rail-foot-v{font-size:var(--fs-h3);font-weight:600;color:var(--text-1)}

/* ---------- topbar + page canvas ---------- */
.main{margin-left:var(--rail-w);min-height:100vh}
.topbar{position:sticky;top:0;z-index:40;display:flex;align-items:center;justify-content:flex-end;gap:var(--s-3);min-height:var(--topbar-h);padding:0 var(--s-8);background:var(--bg-surface);border-bottom:var(--bw) solid var(--border)}
.topbar-brand{display:none;align-items:center;gap:var(--s-2);font-weight:600;font-size:var(--fs-h3)}
.topbar-brand img{width:var(--logo-s);height:var(--logo-s);object-fit:contain}
.topbar-end{display:flex;align-items:center;gap:var(--s-2)}
.page{padding:var(--s-6) var(--s-8) var(--s-10);max-width:var(--w-page)}
.pagehead{margin-bottom:var(--s-5)}
.pagehead h1{font-size:calc(var(--fs-h1) + 2px);font-weight:800;letter-spacing:-.022em;line-height:1.25;text-transform:uppercase}
.pagehead .sub{color:#404349;font-size:var(--fs-small);margin-top:var(--s-1)}

/* ---------- note banner (removed in prototype v2 match) ---------- */

/* ---------- filter bar ---------- */
.filters{display:flex;flex-wrap:wrap;gap:var(--s-3) var(--s-4);background:var(--bg-surface);padding:var(--s-4) var(--s-5);border-radius:var(--r-xl);border:var(--bw) solid var(--border);margin-bottom:var(--s-6);align-items:flex-end}
.fg{display:flex;flex-direction:column;gap:var(--s-2);flex:1;min-width:var(--w-fg-min)}
.fg label{font-size:var(--fs-micro);font-weight:500;color:var(--text-3);text-transform:uppercase;letter-spacing:.04em}
.fg select{height:var(--h-ctl);padding:0 var(--s-3);background:var(--bg-surface);color:var(--text-1);border:var(--bw) solid var(--border-strong);border-radius:var(--r-md);font-size:var(--fs-body);font-weight:500;cursor:pointer;transition:border-color .15s}
.fg select:focus{outline:none;border-color:var(--primary);box-shadow:var(--focus-ring)}
.resetbtn{height:var(--h-ctl);padding:0 var(--s-4);background:var(--bg-surface);color:var(--primary);border:var(--bw) solid var(--border-strong);border-radius:var(--r-md);cursor:pointer;font-size:var(--fs-body);font-weight:500;white-space:nowrap;transition:background .15s}
.resetbtn:hover{background:var(--bg-subtle)}

/* ---------- KPI cards ---------- */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(var(--w-kpi-min),1fr));gap:var(--s-6);margin-bottom:var(--s-6)}
.kpi{background:var(--bg-surface);border:var(--bw) solid var(--border);border-radius:var(--r-xl);padding:var(--s-6);min-height:var(--h-kpi);transition:border-color .2s,box-shadow .2s}
.kpi:hover{border-color:var(--border-strong);box-shadow:var(--shadow-card)}
.kpi-top{display:flex;justify-content:space-between;align-items:center}
.kpi .label{font-size:var(--fs-h3);font-weight:500;color:var(--text-1)}
.kpi-icon{width:var(--s-5);height:var(--s-5);color:var(--primary);flex:none}
.kpi .val{font-size:var(--fs-kpi);font-weight:700;letter-spacing:-.02em;line-height:1.2;margin-top:var(--s-4);font-variant-numeric:tabular-nums}
.kpi .note{font-size:var(--fs-small);color:var(--text-3);margin-top:var(--s-5)}
.kpi .chip{display:none;margin-top:var(--s-3);height:var(--h-pill);padding:0 var(--s-2);border-radius:var(--r-pill);font-size:var(--fs-chip);font-weight:600;width:max-content;align-items:center;letter-spacing:.01em}
.kpi .chip.on{display:inline-flex}
.kpi .chip.good{background:var(--success-50);color:var(--success)}
.kpi .chip.bad{background:var(--danger-50);color:var(--danger)}

/* ---------- cards / grids ---------- */
.section-title{font-size:var(--fs-micro);font-weight:500;color:var(--text-3);text-transform:uppercase;letter-spacing:.04em;margin:var(--s-6) 0 var(--s-3)}
.grid{display:grid;gap:var(--s-6);margin-bottom:var(--s-6)}
.g2{grid-template-columns:repeat(auto-fit,minmax(var(--w-g2),1fr))}
.g3{grid-template-columns:repeat(auto-fit,minmax(var(--w-g3),1fr))}
.card{background:var(--bg-surface);border:var(--bw) solid var(--border);border-radius:var(--r-xl);padding:var(--s-6);transition:border-color .2s,box-shadow .2s}
.card:hover{border-color:var(--border-strong);box-shadow:var(--shadow-card)}
.card h3{font-size:var(--fs-h2);font-weight:600;letter-spacing:-.01em}
.card .hint{font-size:var(--fs-small);color:var(--text-3);margin-top:var(--s-1);margin-bottom:var(--s-4)}
.card.span2{grid-column:span 2}
.chartbox{position:relative;height:var(--h-chart)}
.chartbox.tall{height:var(--h-chart-tall)}
.chartbox.hero{height:var(--h-hero)}
.toptrend{margin-bottom:var(--s-6)}

/* ---------- top-3 strip ---------- */
.t3cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s-3);margin-bottom:var(--s-4)}
.t3card{display:flex;flex-direction:column;gap:var(--s-3);text-align:left;font:inherit;color:var(--text-1);padding:var(--s-3) var(--s-4);border-radius:var(--r-lg);border:var(--bw) solid var(--border);background:var(--bg-surface);cursor:pointer}
.t3card[aria-pressed="true"]{border-color:var(--sc);box-shadow:0 0 0 1px var(--sc)}
.t3card:focus-visible{outline:2px solid var(--sc);outline-offset:2px}
.t3top{display:flex;justify-content:space-between;gap:var(--s-3)}
.t3l{display:flex;flex-direction:column;gap:var(--s-1);min-width:0}
.t3n{display:flex;align-items:center;gap:var(--s-2);font-size:var(--fs-small);font-weight:600}
.t3n i,.t3lh i{width:10px;height:10px;border-radius:50%;background:var(--sc);flex:none;display:inline-block}
.t3v{font-size:26px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.1}
.t3s{font-size:var(--fs-small);color:var(--text-3)}
.t3r{display:flex;flex-direction:column;align-items:flex-end;justify-content:space-between;gap:var(--s-1);flex:none}
.t3r polyline{fill:none;stroke:var(--sc);stroke-width:1.5;stroke-linejoin:round}
.t3ch{font-size:var(--fs-small);font-weight:700;border-radius:999px;padding:2px 8px;font-variant-numeric:tabular-nums}
.t3ch.up{color:var(--danger);background:color-mix(in srgb,var(--danger) 12%,transparent)}
.t3ch.dn{color:var(--success);background:color-mix(in srgb,var(--success) 12%,transparent)}
.t3bar{display:block;height:4px;border-radius:999px;background:var(--bg-subtle);overflow:hidden}
.t3bar span{display:block;height:100%;background:var(--sc)}
.t3insight{font-size:var(--fs-body);color:var(--text-1);margin-bottom:var(--s-3)}
.t3lane{margin-top:var(--s-3)}
.t3lh{display:flex;justify-content:space-between;flex-wrap:wrap;gap:var(--s-1) var(--s-3);font-size:var(--fs-small);color:var(--text-3)}
.t3lh span{display:flex;align-items:center;gap:6px}
.t3lh b{color:var(--text-1);font-weight:600;font-variant-numeric:tabular-nums}
.chartbox.lane{height:56px}

/* ---------- table ---------- */
table{width:100%;border-collapse:collapse;font-size:var(--fs-body)}
thead th{text-align:left;height:var(--s-10);padding:0 var(--s-4);color:var(--text-3);font-size:var(--fs-micro);font-weight:500;text-transform:uppercase;letter-spacing:.04em;border-bottom:var(--bw) solid var(--border);cursor:pointer;white-space:nowrap;user-select:none;background:var(--bg-surface)}
thead th:hover{color:var(--text-1)}
tbody td{padding:var(--s-3) var(--s-4);border-bottom:var(--bw) solid var(--border);color:var(--text-2);height:var(--h-row);font-variant-numeric:tabular-nums}
tbody td:first-child{color:var(--text-1);font-weight:500}
tbody tr:hover td{background:var(--bg-subtle)}
.empty{text-align:center;color:var(--text-3);padding:var(--s-8) 0;height:auto}
.pill{height:var(--h-pill);display:inline-flex;align-items:center;padding:0 var(--s-3);border-radius:var(--r-pill);font-size:var(--fs-chip);font-weight:600}
.pill.closed{background:var(--success-50);color:var(--success)}
.pill.wip{background:var(--warning-50);color:var(--warn-text)}
.tablebar{display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--s-3);flex-wrap:wrap;gap:var(--s-2)}
.tablebar input{height:var(--s-10);padding:0 var(--s-4);background:var(--bg-subtle);border:var(--bw) solid var(--border);border-radius:var(--r-pill);color:var(--text-1);font-size:var(--fs-body);min-width:var(--w-search-min)}
.tablebar input:focus{outline:none;background:var(--bg-surface);border-color:var(--primary);box-shadow:var(--focus-ring)}
.tablebar input::placeholder{color:var(--text-3)}
.tablebar .hint{margin:0}
.tableScroll{overflow:auto;max-height:var(--h-table)}
.tableScroll thead{position:sticky;top:0;z-index:1}
.pager{display:flex;gap:var(--s-2);align-items:center;margin-top:var(--s-3);justify-content:flex-end;color:var(--text-3);font-size:var(--fs-small)}
.pager button{height:var(--s-8);padding:0 var(--s-3);background:var(--bg-surface);border:var(--bw) solid var(--border-strong);border-radius:var(--r-md);color:var(--text-1);cursor:pointer;font-size:var(--fs-small);font-weight:500;transition:background .15s}
.pager button:hover{background:var(--bg-subtle)}
.pager button:disabled{opacity:.45;cursor:not-allowed}
.pager-jump{height:var(--s-8);width:var(--w-jump);border:var(--bw) solid var(--border-strong);border-radius:var(--r-md);text-align:center;color:var(--text-1);background:var(--bg-surface);font-size:var(--fs-small)}

/* ---------- header tools (built by JS) ---------- */
.months{display:flex;gap:var(--s-2);align-items:center}
.mbtn{height:var(--h-btn-sm);padding:0 var(--s-4);border:var(--bw) solid var(--border);background:var(--bg-subtle);color:var(--text-1);border-radius:var(--r-md);cursor:pointer;font-size:var(--fs-small);font-weight:500;transition:background .15s,border-color .15s}
.mbtn:hover{border-color:var(--primary)}
.mbtn.active{background:var(--primary);border-color:var(--primary);color:var(--bg-surface)}
.hdr-search{display:flex;align-items:center;height:var(--s-10);border:var(--bw) solid var(--border);border-radius:var(--r-pill);background:var(--bg-subtle);overflow:hidden;width:var(--s-10);transition:width .28s cubic-bezier(.4,0,.2,1)}
.hdr-search.open{width:var(--w-search-open)}
.hdr-search-btn{flex:none;width:var(--s-10);height:calc(var(--s-10) - var(--s-1));display:flex;align-items:center;justify-content:center;background:transparent;border:none;cursor:pointer;color:var(--text-3);padding:0}
.hdr-search-btn.on{color:var(--primary)}
.hdr-search-input{flex:1;min-width:0;height:100%;border:none;outline:none;background:transparent;font-size:var(--fs-body);color:var(--text-1);padding:0 var(--s-3) 0 0}
.hdr-search-input::placeholder{color:var(--text-3)}
.cal-btn{width:var(--s-10);height:var(--s-10);display:flex;align-items:center;justify-content:center;border:var(--bw) solid var(--border);background:var(--bg-subtle);color:var(--text-3);border-radius:var(--r-pill);cursor:pointer;transition:.15s;padding:0;flex:none}
.cal-btn:hover{border-color:var(--primary);color:var(--text-1)}
.cal-btn.active{border-color:var(--glass-brd-2);background:var(--glass-2);color:var(--text-1)}
.month-pop{display:none;position:absolute;top:calc(var(--s-10) + var(--s-1));left:0;z-index:50;width:var(--w-pop);background:var(--bg-surface);border:var(--bw) solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow-3);padding:var(--s-5)}
.month-pop.open{display:block}
.mp-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--s-1)}
.mp-title{font-size:var(--fs-body);font-weight:600;color:var(--text-1)}
.mp-all{height:var(--s-8);padding:0 var(--s-4);border:var(--bw) solid var(--border-strong);background:var(--bg-surface);color:var(--text-2);border-radius:var(--r-md);cursor:pointer;font-size:var(--fs-small);font-weight:600;transition:.12s}
.mp-all:hover{border-color:var(--text-2);color:var(--text-1)}
.mp-all.active{background:var(--text-2);color:var(--bg-surface);border-color:var(--text-2)}
.fd-list{position:fixed;z-index:200;background:var(--bg-surface);border:var(--bw) solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow-3);padding:var(--s-2);max-height:min(46vh,320px);overflow:auto;min-width:120px}
.fd-row{padding:var(--s-2) var(--s-3);border-radius:var(--r-md);cursor:pointer;font-size:var(--fs-body);font-weight:500;color:var(--text-1)}
.fd-row.hit{background:var(--bg-subtle)}
.fd-row.sel{background:var(--text-2);color:var(--bg-surface)}
.mp-hint{font-size:var(--fs-micro);color:var(--text-3);margin-bottom:var(--s-4)}
.mp-year{margin-top:var(--s-4)}
.mp-year:first-of-type{margin-top:0}
.mp-year-lbl{font-size:var(--fs-micro);font-weight:600;color:var(--text-3);letter-spacing:.04em;text-transform:uppercase;margin-bottom:var(--s-2)}
.mp-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--s-2)}
.mp-chip{padding:var(--s-2) 0;text-align:center;border-radius:var(--r-md);cursor:pointer;font-size:var(--fs-small);font-weight:600;transition:.12s;border:var(--bw) solid var(--border);background:var(--bg-subtle);color:var(--text-1)}
.mp-chip:hover{border-color:var(--primary)}
.mp-chip.sel{border-color:var(--text-2);background:var(--text-2);color:var(--bg-surface)}
.mp-foot{margin-top:var(--s-4);padding-top:var(--s-3);border-top:var(--bw) solid var(--border);font-size:var(--fs-micro);color:var(--text-3)}
.mp-foot span{color:var(--text-1);font-weight:600}

/* ---------- heatmap ---------- */
.heatmap{height:var(--h-chart-tall);overflow:auto}
.heatmap table{border-collapse:separate;border-spacing:var(--s-1)}
.heatmap th{background:transparent;text-transform:none;letter-spacing:0;cursor:default;font-size:var(--fs-small);font-weight:500;padding:var(--s-1) var(--s-2);color:var(--text-3);text-align:center;vertical-align:bottom}
.heatmap th.rowlbl{text-align:right;white-space:nowrap;font-weight:600;color:var(--text-1)}
.heatmap td{padding:0;border:none;height:auto}
.heatmap .cell{min-width:var(--w-cell);height:var(--s-10);border-radius:var(--r-sm);display:flex;align-items:center;justify-content:center;font-size:var(--fs-small);font-weight:600;transition:.15s}
.heatmap .cell:hover{outline:var(--bw-2) solid var(--primary)}

/* ---------- loading ---------- */
.loading{position:fixed;inset:0;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:9999;transition:opacity .35s}
.loading.done{opacity:0;pointer-events:none}
.loading-logo{position:relative;width:var(--logo);height:var(--logo);margin-bottom:var(--s-5)}
.loading-logo img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
.loading-dim{filter:grayscale(1) opacity(.2)}
.loading-fill{position:absolute;left:0;right:0;bottom:0;height:0%;overflow:hidden;transition:height .3s}
.loading-fill img{position:absolute;bottom:0;left:0;width:var(--logo);height:var(--logo);object-fit:contain}
.loading-title{font-size:var(--fs-h3);color:var(--text-1);font-weight:600;margin-bottom:var(--s-2)}
.loading-pct{font-size:var(--fs-small);color:var(--text-3)}

/* ---------- responsive: ≤768 (matches isMobile() threshold) ---------- */
@media (max-width:48em){
  :root{--topbar-h:52px;--fs-h1:20px;--fs-kpi:24px;--fs-h2:15px;--h-chart:240px;--h-chart-tall:260px;--h-kpi:0px;--h-hero:260px;--h-table:440px}
  .rail{display:none}
  .main{margin-left:0}
  .topbar{justify-content:space-between;padding:0 var(--s-4)}
  .topbar-brand{display:flex}
  .page{padding:var(--s-4)}
  .months{width:100%;gap:var(--s-2)}
  .mbtn{padding:var(--s-2) var(--s-3);font-size:var(--fs-small);flex:1;text-align:center;min-width:0}
  .fg{min-width:calc((100% - var(--s-3)) / 2)}
  .fg select{height:var(--h-touch);font-size:var(--fs-body)}
  .resetbtn{width:100%;text-align:center;height:var(--h-touch)}
  .kpis{grid-template-columns:1fr 1fr;gap:var(--s-3)}
  .kpi{padding:var(--s-4)}
  .kpi .val{margin-top:var(--s-2)}
  .g2,.g3{grid-template-columns:1fr}
  .card.span2{grid-column:span 1}
  .card{padding:var(--s-4)}
  .t3cards{grid-template-columns:1fr}
  .tablebar{flex-direction:column;align-items:stretch}
  .tablebar input{min-width:100%;height:var(--h-touch)}
  tbody td{font-size:var(--fs-small);padding:var(--s-2) var(--s-2)}
  .heatmap{overflow-x:auto;-webkit-overflow-scrolling:touch}
}

/* ---------- responsive: ≤480 ---------- */
@media (max-width:30em){
  :root{--fs-h1:18px;--fs-kpi:22px;--h-chart:230px;--h-chart-tall:250px;--h-hero:250px}
  .page{padding:var(--s-3)}
  .fg{min-width:100%}
  .kpis{grid-template-columns:1fr}
  .mp-grid{gap:var(--s-1)}
}

/* ==========================================================================
   LIQUID GLASS RESKIN — v2 (overrides cascade above in one block).
   Floating glass rail + toolbar, glass cards, dual theme. Data logic untouched.
   See restyle-log.md §Glass + prototype: brainstorm/content/prototype-v2.html
   ========================================================================== */
.rail{left:var(--edge);top:var(--edge);bottom:var(--edge);width:var(--rail-w);background:var(--glass);backdrop-filter:blur(var(--blur)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur)) saturate(180%);border:var(--bw) solid var(--glass-brd-2);border-right:var(--bw) solid var(--glass-brd-2);border-radius:var(--r-lg);box-shadow:var(--shadow-card)}
.rail-brand{border-bottom:var(--bw) solid var(--glass-brd-2)}
.rl:hover{background:var(--glass-2)}
.rl.active{background:var(--primary-50);box-shadow:var(--ring-inset);color:var(--primary-600)}
.rl.active svg{color:var(--primary-600)}
.rail-foot{border-top:var(--bw) solid var(--glass-brd-2)}
@media (min-width:48em){
  .main{margin-left:calc(var(--rail-w) + var(--s-8));padding:0 var(--edge)}
  .topbar{position:sticky;top:var(--edge);margin:0 var(--edge) 0 var(--edge);padding:var(--s-2) var(--s-4);background:var(--glass);backdrop-filter:blur(var(--blur)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur)) saturate(180%);border:var(--bw) solid var(--glass-brd-2);border-radius:var(--r-md);box-shadow:var(--shadow-card);justify-content:space-between}
  .topbar-end{flex:1;display:flex;justify-content:flex-start;align-items:center;gap:var(--s-3)}
  .topbar-end .hdr-search{margin-left:auto}
  [id^="sec-"]{scroll-margin-top:calc(var(--topbar-h) + var(--s-8))}
  .pagehead{padding-top:var(--s-5)}
}
@media (max-width:48em){
  .topbar{margin:0 var(--s-2);background:var(--glass);backdrop-filter:blur(var(--blur)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur)) saturate(180%);border:var(--bw) solid var(--glass-brd-2);border-radius:var(--r-md);box-shadow:var(--shadow-card)}
  .topbar-end{gap:var(--s-2)}
  .tbl-btn{width:var(--h-touch);height:var(--h-touch)}
}
.filters{background:var(--glass);backdrop-filter:blur(var(--blur)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur)) saturate(180%);border:var(--bw) solid var(--glass-brd);box-shadow:var(--shadow-card)}
.tablebar input{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}
.fg select{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}
.fg select option{background:var(--bg-surface);color:var(--text-1)}
.resetbtn{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}
.resetbtn:hover{background:var(--glass)}
.kpi,.card{background:var(--sheen);backdrop-filter:blur(var(--blur)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur)) saturate(180%);border:var(--bw) solid var(--glass-brd);box-shadow:var(--shadow-card)}
.kpi:hover,.card:hover{transform:translateY(var(--n-lift));border-color:var(--glass-brd-2)}

.t3card{background:var(--glass);border-color:var(--glass-brd)}
thead th{background:var(--glass);backdrop-filter:blur(var(--blur-sm)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur-sm)) saturate(180%)}
tbody tr:nth-child(even) td{background:var(--row-tint)}
tbody tr:hover td{background:var(--row-tint)}
.pager button{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}
.pager button:hover{background:var(--glass)}
.pager-jump{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}
.mbtn,.cal-btn{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}
.hdr-search{background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2)}


.loading{background:#fff}
.kpis .kpi:nth-child(1) .kpi-icon{color:var(--k1)}
.kpis .kpi:nth-child(2) .kpi-icon{color:var(--k2)}
.kpis .kpi:nth-child(3) .kpi-icon{color:var(--k3)}
.kpis .kpi:nth-child(4) .kpi-icon{color:var(--k4)}
/* theme toggle — sun/moon pill */
.tbl-btn{flex:none;width:var(--s-10);height:var(--h-btn-sm);display:flex;align-items:center;justify-content:center;border:var(--bw) solid var(--glass-brd-2);background:var(--glass-2);border-radius:var(--r-pill);color:var(--text-2);cursor:pointer;transition:background .2s,border-color .2s;padding:0}
.tbl-btn:hover{border-color:var(--primary);color:var(--text-1)}
.tbl-btn svg{width:var(--s-4);height:var(--s-4);stroke:currentColor;fill:none;stroke-width:var(--bw-2);stroke-linecap:round;stroke-linejoin:round}
/* motion + accessibility gates */
@media (prefers-reduced-motion:reduce){
  *{transition:none!important;animation:none!important}
  html{scroll-behavior:auto}
}
@media (prefers-reduced-transparency:reduce){
  .rail,.topbar,.filters,.kpi,.card,.t3card,.month-pop,thead th{backdrop-filter:none;-webkit-backdrop-filter:none}
  .rail,.topbar{background:var(--bg-surface);border-color:var(--border)}
  .filters,.month-pop{background:var(--bg-surface)}
}
@media (prefers-contrast:more){
  .rail,.topbar,.filters,.kpi,.card,.t3card,.month-pop,thead th{backdrop-filter:none;-webkit-backdrop-filter:none}
  .rail,.topbar,.kpi,.card,.filters,.month-pop{background:var(--bg-surface);border:var(--bw) solid var(--border-strong)}
}
/* PROTOTYPE MATCH ROUND 2 — Overview head order, big KPI cards, pill toolbar
   ========================================================================== */
/* KPI cards — prototype v2 scale */
.kpi{padding:var(--s-4) var(--s-4) var(--s-3)}
.kpi .kpi-top{align-items:flex-start}
.kpi .label{font-size:var(--fs-kpi-label);font-weight:600;color:var(--text-2)}
.kpi .kpi-icon{width:var(--icon-badge);height:var(--icon-badge);box-sizing:border-box;padding:var(--icon-pad);border-radius:var(--icon-r);background:color-mix(in srgb,currentColor 15%,transparent);color:var(--k,var(--primary))}
.kpi .val{margin:var(--s-2) 0 var(--s-1);font-weight:800;letter-spacing:-.032em}
.kpi .sub{display:flex;align-items:center;gap:var(--s-2);margin-top:var(--s-1);min-height:0;font-size:var(--fs-kpi-sub)}
.kpi .sub .note{flex:1;margin-top:0;font-size:var(--fs-kpi-sub);color:var(--text-3)}
.kpi .sub .chip{margin-top:0;height:auto;padding:var(--pad-tiny) var(--chip-px);border-radius:var(--chip-r);font-weight:700}
/* layout rhythm — prototype v2: 16px frame, 12px block gaps (desktop) */
@media (min-width:48em){
  .main{margin:var(--edge);margin-left:calc(var(--rail-w) + var(--s-8));padding:0}
  .page{padding:0 0 var(--edge)}
  .pagehead{padding:var(--s-1) var(--s-2) var(--s-3);margin-bottom:0}
  .topbar{margin-bottom:var(--s-3)}
  .kpis{grid-template-columns:repeat(4,1fr);gap:var(--s-3);margin-bottom:var(--s-3)}
}
.section-title{margin:var(--s-3) 0 var(--s-2)}
.grid{gap:var(--s-3);margin-bottom:var(--s-3)}
/* nav rows — prototype v2: compact rows, bolted-square markers */
.rl{height:auto;padding:var(--nav-py) var(--nav-px);border-radius:var(--nav-r);font-size:var(--fs-nav);font-weight:500;color:var(--text-2)}
.rl-ic{width:var(--nav-ic);height:var(--nav-ic);flex:none;color:var(--text-3)}
.rl.active{background:color-mix(in srgb,var(--primary) 16%,transparent);box-shadow:inset 0 0 0 var(--bw) color-mix(in srgb,var(--primary) 28%,transparent);color:var(--primary);font-weight:600}
.rl:hover:not(.active){background:rgba(0,0,0,.04);color:var(--text-1)}
.rl.active .rl-ic{color:var(--primary)}
.rail-logo{width:var(--logo-s);height:var(--logo-s);flex:none;object-fit:contain;border-radius:var(--r-md)}
.rail-brand{height:auto;border-bottom:0;padding:var(--s-1) var(--s-3) var(--s-4)}
.rail-name{font-size:var(--fs-brand);font-weight:700}
.rail-label{padding:var(--s-3) var(--s-3) var(--s-2)}
.rail-foot-k{font-size:var(--fs-foot)}
.rail-foot-v{font-size:var(--fs-small);color:var(--text-2)}
/* toolbar pills — prototype v2 */
.cal-btn{display:inline-flex;align-items:center;gap:var(--s-2);width:auto;padding:var(--tool-py) var(--tool-px);font-size:var(--tool-fs);font-weight:600;color:var(--text-1)}
.cal-btn svg{width:var(--s-4);height:var(--s-4);color:var(--text-2);flex:none}
.cal-btn .rng{white-space:nowrap}
.cal-btn .mo-chip{padding:var(--mchip-py) var(--mchip-px);border-radius:var(--r-sm);background:var(--primary-50);color:var(--primary);font-size:var(--fs-micro);font-weight:600;white-space:nowrap;box-shadow:inset 0 0 0 var(--bw) color-mix(in srgb,var(--primary) 26%,transparent)}
/* search lives inside the month popover now (prototype v2: clean toolbar) */
.month-pop .hdr-search,.month-pop .hdr-search.open{width:100%}
.month-pop .hdr-search{margin-bottom:var(--s-2)}
.fchip{display:inline-flex;align-items:center;gap:var(--s-2);padding:var(--tool-py) var(--tool-px);border-radius:var(--r-md);background:var(--glass-2);border:var(--bw) solid var(--glass-brd-2);color:var(--text-2);font-size:var(--tool-fs);font-weight:600;cursor:pointer;white-space:nowrap;transition:background .2s,border-color .2s}
.fchip:hover{border-color:var(--primary);color:var(--text-1)}
.fchip svg{width:var(--s-4);height:var(--s-4);flex:none;fill:currentColor;stroke:none}
.fchip b{background:var(--success-50);color:var(--success);padding:var(--mchip-py) var(--mchip-px);border-radius:var(--r-sm);font-weight:600;font-size:var(--fs-micro)}
.fchip.zero b{background:var(--bg-muted);color:var(--text-3)}
.tbl-btn{width:auto;height:auto}
.tbl-btn.wide{padding:var(--tool-py) var(--tool-px);color:var(--text-1);font-weight:600;font-size:var(--tool-fs)}
.tbl-btn.knobbtn{width:var(--knob-w);height:var(--knob-h);border-radius:var(--knob-r);display:block;position:relative;padding:0;flex:none}
.knobbtn .knob{position:absolute;top:var(--knob-oy);left:var(--knob-ox);width:var(--knob-d);height:var(--knob-d);border-radius:50%;background:var(--knob);box-shadow:var(--knob-shadow);transition:transform .4s cubic-bezier(.34,1.4,.64,1),background .4s}
/* note band removed in prototype v2 match */
/* filters: on-demand floating panel (prototype v2) */
.filters{position:fixed;display:none;top:calc(var(--edge) + var(--topbar-h) + var(--s-3));right:var(--edge);left:auto;width:min(var(--fpanel-w),calc(100vw - var(--rail-w) - var(--s-8)));max-height:calc(100vh - var(--fpanel-vacant));overflow:auto;z-index:45;margin-bottom:0}
.filters.show{display:flex}
@media(max-width:48em){
  .filters{left:var(--edge);right:var(--edge);width:auto}
}
@media (max-width:48em){
  .kpi{padding:var(--s-4);min-height:0}
  .kpi .kpi-icon{width:var(--icon-badge-m);height:var(--icon-badge-m);padding:var(--icon-pad-m)}
  .fchip span{display:none}
  .cal-btn .rng{max-width:34vw;overflow:hidden;text-overflow:ellipsis}
  .topbar-end .tbl-btn.wide{display:none}
  .knobbtn{margin-left:auto}
  .topbar-end{flex-wrap:wrap;gap:var(--s-2)}
}
/* ---------- ask the data: orb + panel ---------- */
/* Orb: .ask-x travels, .ask-y hops, .ask-slosh tilts the liquid, waves and currents flow inside .ask-ball.
   The button itself never moves. Everything animated is a transform or opacity. Wave colours sit around --primary. */
:root{--ask-d:56px;--ask-hop:14px;--ask-lap:18s}
.ask-orb{display:flex;flex-direction:column;align-items:center;gap:var(--s-3);margin:auto var(--s-3) var(--s-1);padding:var(--s-2) 0;background:none;border:0;border-radius:var(--r-lg);color:var(--text-2);font-size:var(--fs-nav);font-weight:600;cursor:pointer;-webkit-tap-highlight-color:transparent}
.ask-orb:hover{color:var(--primary)}
.ask-x{display:block;position:relative;flex:none;width:var(--ask-d);height:var(--ask-d);pointer-events:none}
.ask-orb .ask-x{margin-top:var(--ask-hop)}
.ask-y{display:block;position:absolute;inset:0;transform-origin:50% 100%}
.ask-shadow{position:absolute;left:8px;right:8px;bottom:-6px;height:10px;border-radius:50%;background:radial-gradient(closest-side,rgba(20,45,130,.42),rgba(20,45,130,.16) 55%,transparent)}
.ask-ball{display:block;position:absolute;inset:0;overflow:hidden;isolation:isolate;border-radius:50%;background:radial-gradient(circle at 50% 30%,#f6fcff 0,#d3ecff 48%,#8dbdff 100%);box-shadow:0 0 0 1px color-mix(in srgb,var(--primary) 26%,transparent),0 0 18px color-mix(in srgb,var(--primary) 38%,transparent)}
.ask-slosh{position:absolute;inset:0;transform-origin:50% 45%}
.ask-wave{position:absolute;height:72px;background-size:100% 100%}
.ask-w1{top:14px;left:-84px;width:336px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 336 72' preserveAspectRatio='none'%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop stop-color='%23a9efff'/%3E%3Cstop offset='.62' stop-color='%234aa8ff'/%3E%3C/linearGradient%3E%3Cpath d='M0 5 Q21 -4 42 5 T84 5 T126 5 T168 5 T210 5 T252 5 T294 5 T336 5V72H0Z' fill='url(%23g)' fill-opacity='0.8'/%3E%3C/svg%3E")}
.ask-w2{top:18px;left:-56px;width:224px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 224 72' preserveAspectRatio='none'%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop stop-color='%2346c8ff'/%3E%3Cstop offset='.62' stop-color='%232861ff'/%3E%3C/linearGradient%3E%3Cpath d='M0 4 Q14 -3 28 4 T56 4 T84 4 T112 4 T140 4 T168 4 T196 4 T224 4V72H0Z' fill='url(%23g)' fill-opacity='0.8'/%3E%3Cpath d='M0 4 Q14 -3 28 4 T56 4 T84 4 T112 4 T140 4 T168 4 T196 4 T224 4' fill='none' stroke='white' stroke-opacity='0.5' stroke-width='1.2'/%3E%3C/svg%3E")}
.ask-w3{top:24px;left:-70px;width:280px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 280 72' preserveAspectRatio='none'%3E%3ClinearGradient id='g' x2='0' y2='1'%3E%3Cstop stop-color='%233f8dff'/%3E%3Cstop offset='.62' stop-color='%231a3fd0'/%3E%3C/linearGradient%3E%3Cpath d='M0 3.5 Q17.5 -2.5 35 3.5 T70 3.5 T105 3.5 T140 3.5 T175 3.5 T210 3.5 T245 3.5 T280 3.5V72H0Z' fill='url(%23g)' fill-opacity='0.82'/%3E%3Cpath d='M0 3.5 Q17.5 -2.5 35 3.5 T70 3.5 T105 3.5 T140 3.5 T175 3.5 T210 3.5 T245 3.5 T280 3.5' fill='none' stroke='white' stroke-opacity='0.7' stroke-width='1.2'/%3E%3C/svg%3E")}
.ask-cur{position:absolute;left:6px;top:17px;width:44px;height:44px;transform:scaleY(.62);background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 44 44' fill='none' stroke-linecap='round'%3E%3Cpath d='M6 24C7 11 21 5 31 12s6 20-5 20-13-11-5-13' stroke='%23a8f0ff' stroke-opacity='.75' stroke-width='2.4'/%3E%3Cpath d='M38 21c0 12-13 19-24 13' stroke='%237fd8ff' stroke-opacity='.6' stroke-width='3.4'/%3E%3Cpath d='M13 9c5-4 12-5 18-2' stroke='white' stroke-opacity='.45' stroke-width='1.4'/%3E%3C/svg%3E")}
.ask-glow{position:absolute;left:10px;top:24px;width:36px;height:36px;transform:scaleY(.7);border-radius:50%;background:radial-gradient(circle at 26% 40%,rgba(120,240,255,.8),transparent 42%),radial-gradient(circle at 76% 62%,rgba(150,170,255,.65),transparent 40%)}
.ask-bub{position:absolute;left:21px;top:46px;width:3px;height:3px;border-radius:50%;background:rgba(255,255,255,.85);opacity:0}
.ask-bub+.ask-bub{left:34px;width:2px;height:2px}
.ask-glass{position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 50% 42%,transparent 56%,rgba(9,28,120,.34) 100%),radial-gradient(ellipse at 66% 92%,rgba(150,235,255,.7),transparent 34%);box-shadow:inset 0 0 0 1px rgba(255,255,255,.6),inset 0 2px 5px rgba(255,255,255,.85),inset 0 -5px 9px rgba(9,28,120,.3)}
.ask-glass::before{content:"";position:absolute;left:9px;top:5px;width:23px;height:13px;border-radius:50%;transform:rotate(-28deg);background:linear-gradient(rgba(255,255,255,.95),rgba(255,255,255,.12))}
.ask-glass::after{content:"";position:absolute;right:9px;bottom:12px;width:4px;height:7px;border-radius:50%;transform:rotate(36deg);background:rgba(255,255,255,.6)}
.ask-orb .ask-x{animation:ask-travel var(--ask-lap) infinite}
.ask-orb .ask-slosh{animation:ask-slosh var(--ask-lap) ease-in-out infinite}
.ask-orb .ask-y{animation:ask-hop calc(var(--ask-lap) / 2) infinite}
.ask-orb .ask-shadow{animation:ask-shadow calc(var(--ask-lap) / 2) infinite}
.ask-orb .ask-w1{animation:ask-flow 11s linear infinite reverse}
.ask-orb .ask-w2{animation:ask-flow 6.5s linear infinite}
.ask-orb .ask-w3{animation:ask-flow 8.5s linear infinite reverse}
.ask-orb .ask-cur{animation:ask-flow-cur 13s linear infinite}
.ask-orb .ask-glow{animation:ask-flow-glow 9s linear infinite reverse}
.ask-orb .ask-bub{animation:ask-flow-bub 5s ease-in infinite}
.ask-orb .ask-bub+.ask-bub{animation-duration:7s;animation-delay:2.2s}
.ask-orb:is(:hover,:focus-visible,[aria-expanded=true]) :is(.ask-x,.ask-y,.ask-shadow,.ask-slosh){animation-play-state:paused}
@keyframes ask-travel{
  0%,4%{transform:translateX(-56px);animation-timing-function:cubic-bezier(.4,.1,.5,1)}
  26%,54%{transform:translateX(56px);animation-timing-function:cubic-bezier(.4,.1,.5,1)}
  76%,100%{transform:translateX(-56px)}
}
/* one crossing: three hops, each lower than the last, then a long rest. Rise and fall follow gravity curves */
@keyframes ask-hop{
  0%,5%{transform:none}
  7%{transform:translateY(0) scale(1.05,.95)}
  8.5%{transform:translateY(0) scale(1);animation-timing-function:cubic-bezier(.33,.67,.67,1)}
  16%{transform:translateY(calc(var(--ask-hop) * -1)) scale(.985,1.015);animation-timing-function:cubic-bezier(.33,0,.67,.33)}
  24%{transform:translateY(0) scale(1)}
  25.4%{transform:translateY(0) scale(1.08,.92)}
  27%{transform:translateY(0) scale(1);animation-timing-function:cubic-bezier(.33,.67,.67,1)}
  33%{transform:translateY(calc(var(--ask-hop) * -.57)) scale(.99,1.01);animation-timing-function:cubic-bezier(.33,0,.67,.33)}
  39%{transform:translateY(0) scale(1)}
  40.2%{transform:translateY(0) scale(1.05,.95)}
  41.5%{transform:translateY(0) scale(1);animation-timing-function:cubic-bezier(.33,.67,.67,1)}
  45.5%{transform:translateY(calc(var(--ask-hop) * -.21)) scale(1);animation-timing-function:cubic-bezier(.33,0,.67,.33)}
  49.5%{transform:translateY(0) scale(1)}
  50.6%{transform:translateY(0) scale(1.025,.975)}
  52.5%,100%{transform:none}
}
@keyframes ask-shadow{
  0%,8.5%,24%,27%,39%,41.5%,49.5%,100%{transform:none;opacity:1}
  16%{transform:scale(.66);opacity:.42}
  33%{transform:scale(.79);opacity:.62}
  45.5%{transform:scale(.92);opacity:.86}
}
/* liquid piles up behind the ball as it sets off, then swings forward and settles after it stops */
@keyframes ask-slosh{
  0%,4%{transform:none}
  9%{transform:translateX(-2px) rotate(11deg)}
  14%{transform:translateX(-1px) rotate(5deg)}
  19%{transform:translateX(-1px) rotate(7deg)}
  26%{transform:translateX(2px) rotate(-9deg)}
  30.5%{transform:translateX(-1px) rotate(5.5deg)}
  35%{transform:rotate(-3deg)}
  39%{transform:rotate(1.2deg)}
  43%,54%{transform:none}
  59%{transform:translateX(2px) rotate(-11deg)}
  64%{transform:translateX(1px) rotate(-5deg)}
  69%{transform:translateX(1px) rotate(-7deg)}
  76%{transform:translateX(-2px) rotate(9deg)}
  80.5%{transform:translateX(1px) rotate(-5.5deg)}
  85%{transform:rotate(3deg)}
  89%{transform:rotate(-1.2deg)}
  93%,100%{transform:none}
}
/* names starting ask-flow are sped up from ask.js while an answer is on its way */
@keyframes ask-flow{to{transform:translateX(-25%)}}
@keyframes ask-flow-cur{from{transform:scaleY(.62) rotate(0)}to{transform:scaleY(.62) rotate(360deg)}}
@keyframes ask-flow-glow{from{transform:scaleY(.7) rotate(0)}to{transform:scaleY(.7) rotate(360deg)}}
@keyframes ask-flow-bub{0%{transform:none;opacity:0}20%{opacity:.9}75%{opacity:.7}100%{transform:translate(3px,-24px);opacity:0}}
@keyframes ask-bob{50%{transform:translateY(-3px)}}
@keyframes ask-sway{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}
@media (max-height:600px){.ask-orb{--ask-hop:0px;gap:var(--s-2);padding:3px 0 0}}
.ask-fab{display:none}

.ask-panel{position:fixed;z-index:60;left:calc(var(--edge) + var(--rail-w) + var(--s-3));bottom:var(--edge);width:384px;max-height:min(620px,calc(100vh - var(--s-8)));display:flex;flex-direction:column;overflow:hidden;background:color-mix(in srgb,var(--bg-surface) 90%,transparent);backdrop-filter:blur(var(--blur-lg)) saturate(180%);-webkit-backdrop-filter:blur(var(--blur-lg)) saturate(180%);color:var(--text-1);border:var(--bw) solid var(--border-strong);border-radius:var(--r-xl);box-shadow:var(--shadow-3);transform-origin:0 100%;transition:opacity .2s ease-out,transform .24s cubic-bezier(.2,.8,.3,1),display .24s allow-discrete}
@starting-style{.ask-panel{opacity:0;transform:translateY(10px) scale(.97)}}
.ask-panel[hidden]{display:none;opacity:0;transform:translateY(6px) scale(.98);pointer-events:none;transition-duration:.14s}
.ask-head{display:flex;align-items:center;gap:var(--s-3);flex:none;padding:var(--s-3) var(--s-3) var(--s-3) var(--s-4);border-bottom:var(--bw) solid var(--border)}
.ask-mini{flex:none;width:calc(var(--ask-d) / 2);height:calc(var(--ask-d) / 2)}
.ask-mini .ask-x{transform:scale(.5);transform-origin:0 0}
.ask-mini .ask-shadow{display:none}
.ask-head h2{flex:1;font-size:var(--fs-h2);font-weight:600;letter-spacing:-.01em}
.ask-head button{display:grid;place-items:center;flex:none;width:36px;height:36px;border:0;background:none;color:var(--text-2);border-radius:50%;cursor:pointer;transition:background .15s,color .15s}
.ask-head button:hover{background:var(--chip-bg);color:var(--text-1)}
#ask-out{position:relative;flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:var(--s-4);scrollbar-width:thin}
#ask-out:focus-visible{box-shadow:inset var(--focus-ring)}
.ask-hint{margin-bottom:var(--s-3);color:var(--text-2)}
.ask-ex{display:block;width:fit-content;max-width:100%;min-height:36px;margin-top:var(--s-2);padding:var(--s-2) var(--s-4);text-align:left;background:var(--primary-50);color:var(--primary-600);border:var(--bw) solid var(--primary-100);border-radius:18px;font-size:13px;font-weight:500;cursor:pointer;transition:background .15s,border-color .15s}
.ask-ex:hover{background:var(--primary-100);border-color:var(--primary)}
.ask-turn{display:flex;flex-direction:column;gap:var(--s-2);animation:ask-in .22s ease-out}
.ask-turn+.ask-turn{margin-top:var(--s-5)}
@keyframes ask-in{from{opacity:0;transform:translateY(6px)}}
.ask-q,.ask-a{padding:10px 14px;overflow-wrap:anywhere}
.ask-q{align-self:flex-end;max-width:85%;background:var(--primary);color:#fff;border-radius:18px 18px 5px 18px}
.ask-a{align-self:flex-start;max-width:94%;background:var(--primary-50);border:var(--bw) solid var(--primary-100);border-radius:18px 18px 18px 5px}
.ask-a:has(.ask-list,.ask-pairs){width:94%}
.ask-dots{display:flex;gap:5px;padding:6px 2px}
.ask-dots i{width:7px;height:7px;border-radius:50%;background:var(--primary);opacity:.45;animation:ask-dot 1.2s ease-in-out infinite}
.ask-dots i:nth-child(2){animation-delay:.15s}
.ask-dots i:nth-child(3){animation-delay:.3s}
@keyframes ask-dot{0%,60%,100%{transform:none;opacity:.35}30%{transform:translateY(-4px);opacity:1}}
.ask-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.ask-big{overflow-wrap:anywhere}
.ask-big+.ask-lbl{margin-left:.3em}
.ask-big,.ask-big+.ask-lbl{display:inline;font-size:var(--fs-body);font-weight:400;color:var(--text-1)}
.ask-lbl,.ask-cap,.ask-note{font-size:var(--fs-small);color:var(--text-2)}
.ask-cap{margin-top:var(--s-2)}
.ask-list{list-style:none}
.ask-list li,.ask-pairs div{display:flex;flex-wrap:wrap;justify-content:space-between;gap:var(--s-1) var(--s-3);padding:var(--s-2) 0;border-bottom:var(--bw) solid var(--primary-100)}
.ask-list li span,.ask-pairs dt{flex:1 1 40%;min-width:40%}
.ask-list b,.ask-pairs dd{max-width:100%;font-weight:400;font-variant-numeric:tabular-nums}
.ask-list small{font-weight:400;color:var(--text-2)}
.ask-form{display:flex;align-items:center;flex:none;margin:var(--s-1) var(--s-3) 0;padding:3px;background:var(--bg-surface);border:var(--bw) solid var(--border-strong);border-radius:var(--r-pill);transition:border-color .15s,box-shadow .15s}
.ask-form:has(input:focus){border-color:var(--primary);box-shadow:var(--focus-ring)}
.ask-form input{flex:1;min-width:0;height:40px;padding:0 var(--s-2) 0 14px;background:none;color:var(--text-1);border:0;outline:0;box-shadow:none;font-size:var(--fs-body)}
.ask-form button{display:grid;place-items:center;flex:none;width:40px;height:40px;border:0;border-radius:50%;background:var(--primary);color:#fff;cursor:pointer;transition:background .15s,color .15s,transform .15s}
.ask-form button svg{margin-left:2px}
.ask-form button:hover{background:var(--primary-600)}
.ask-form button:active{transform:scale(.93)}
.ask-form button:disabled{background:var(--primary-100);color:var(--primary-bar);cursor:default;transform:none}
.ask-note{flex:none;padding:var(--s-2) var(--s-4) var(--s-3);text-align:center}
@media (max-width:48em){
  .ask-fab{display:block;position:fixed;z-index:59;right:var(--edge);bottom:var(--edge);margin:0;padding:0;border-radius:50%}
  .ask-fab .ask-x{margin:0;animation:none}
  .ask-fab .ask-shadow{animation:none}
  .ask-fab .ask-y{animation:ask-bob 5s ease-in-out infinite}
  .ask-fab .ask-slosh{animation:ask-sway 7s ease-in-out infinite}
  .ask-panel{left:var(--edge);right:var(--edge);bottom:calc(var(--edge) + var(--ask-d) + var(--s-4));width:auto;max-height:min(70vh,calc(100vh - var(--ask-d) - 48px));transform-origin:100% 100%}
  .ask-head button,.ask-form button{width:var(--h-touch);height:var(--h-touch)}
  .ask-form input{font-size:16px;height:var(--h-touch)}
  .ask-ex{min-height:var(--h-touch);border-radius:22px}
}
@media (prefers-reduced-transparency:reduce){.ask-panel{background:var(--bg-surface);backdrop-filter:none;-webkit-backdrop-filter:none}}
@media (prefers-contrast:more){
  .ask-panel{background:var(--bg-surface);backdrop-filter:none;-webkit-backdrop-filter:none}
  .ask-panel,.ask-form,.ask-a,.ask-ex{border-color:var(--text-2)}
  .ask-ball{box-shadow:0 0 0 2px var(--primary-600)}
  .ask-form button:disabled{color:var(--primary-600)}
}
@media print{.ask-orb,.ask-panel{display:none}}
</style>
</head>
<body>
<aside class="rail" aria-label="Section navigation">
  <div class="rail-brand">
    <img class="rail-logo" src="data:image/png;base64,__FAVICON__" alt="">
    <span class="rail-name">Premier Energies</span>
  </div>
  <div class="rail-label">Menu</div>
  <nav class="rail-nav">
    <a class="rl active" href="#sec-top3"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>Top 3 Problems</a>
    <a class="rl" href="#sec-defects"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/></svg>Defect Breakdown</a>
    <a class="rl" href="#sec-segments"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 2 8.5 4.75L12 11.5 3.5 6.75 12 2z"/><path d="m3.5 11.25 8.5 4.75 8.5-4.75"/><path d="m3.5 15.75 8.5 4.75 8.5-4.75"/></svg>Segments</a>
    <a class="rl" href="#sec-geo"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="3"/></svg>Geography &amp; TAT</a>
    <a class="rl" href="#sec-production"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4H4a2 2 0 0 0-2 2Z"/><path d="M17 18h1"/><path d="M12 18h1"/><path d="M7 18h1"/></svg>Production</a>
    <a class="rl" href="#sec-trend"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/></svg>Volume &amp; Trend</a>
    <a class="rl" href="#sec-records"><svg class="rl-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18"/><path d="M9 20V10"/></svg>Records</a>
  </nav>
  <button type="button" class="ask-orb" aria-expanded="false" aria-controls="ask-panel">__ORB__Ask data</button>
  <div class="rail-foot">
    <div class="rail-foot-k">Data through</div>
    <div class="rail-foot-v" id="data-through">Sep 2026</div>
  </div>
</aside>
<button type="button" class="ask-orb ask-fab" aria-label="Ask data" aria-expanded="false" aria-controls="ask-panel">__ORB__</button>
<section class="ask-panel" id="ask-panel" role="dialog" aria-label="Ask the data" hidden>
  <div class="ask-head"><span class="ask-mini">__ORB__</span><h2>Ask the data</h2><button type="button" id="ask-close" aria-label="Close"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>
  <div id="ask-out" role="log" aria-live="polite" aria-label="Questions and answers" tabindex="0">
    <div id="ask-empty">
      <p class="ask-hint">Type a question, or try one of these:</p>
      <button type="button" class="ask-ex">How many modules closed in May?</button>
      <button type="button" class="ask-ex">Which plant has the most cold soldering?</button>
      <button type="button" class="ask-ex">What is the average TAT?</button>
    </div>
  </div>
  <form class="ask-form" id="ask-form">
    <input id="ask-in" type="text" maxlength="300" autocomplete="off" placeholder="Ask a question..." aria-label="Your question">
    <button type="submit" id="ask-send" aria-label="Send" disabled><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M2.01 21 23 12 2.01 3 2 10l15 2-15 2z"/></svg></button>
  </form>
  <p class="ask-note">Searches all data, ignores filters</p>
</section>
<div class="main">
  <header class="pagehead" id="sec-overview">
    <h1>After Sales Dashboard</h1>
    <div class="sub" id="pagehead-sub">Field service &amp; module defect tracking · Dec 2024–Sep 2026</div>
  </header>
  <div class="topbar">
    <div class="topbar-brand"><img src="data:image/png;base64,__FAVICON__" alt="Premier Energies"></div>
    <div class="topbar-end"><div class="months" id="months"></div><button id="f-on" class="fchip" type="button" title="Show filters"><svg viewBox="0 0 24 24"><path d="M22 3H2l10 10v8l2-2v-6z"/></svg></button><button id="rst-top" class="tbl-btn wide" type="button">Reset</button></div>
  </div>
  <main class="page">
    <div class="kpis">
      <div class="kpi"><div class="kpi-top"><div class="label" id="k-closed-label">Modules Serviced</div><svg class="kpi-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg></div><div class="val" id="k-closed">0</div><div class="sub"><div class="note" id="k-closed-note"></div><div class="chip" id="k-closed-chip"></div></div></div>
      <div class="kpi"><div class="kpi-top"><div class="label">Closure Rate</div><svg class="kpi-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" x2="5" y1="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg></div><div class="val" id="k-closure">0%</div><div class="sub"><div class="note" id="k-closure-note"></div><div class="chip" id="k-closure-chip"></div></div></div>
      <div class="kpi"><div class="kpi-top"><div class="label">Avg TAT (days)</div><svg class="kpi-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/></svg></div><div class="val" id="k-tat">0</div><div class="sub"><div class="note" id="k-tat-note"></div><div class="chip" id="k-tat-chip"></div></div></div>
      <div class="kpi"><div class="kpi-top"><div class="label">Open (WIP)</div><svg class="kpi-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg></div><div class="val" id="k-wip">0</div><div class="sub"><div class="note" id="k-wip-note">awaiting resolution</div><div class="chip" id="k-wip-chip"></div></div></div>
    </div>

    <div class="filters">
      <div class="fg"><label>Customer Type</label><select id="f-customer"></select></div>
      <div class="fg"><label>Customer Name</label><select id="f-custname"></select></div>
      <div class="fg"><label>Defect Category</label><select id="f-category"></select></div>
      <div class="fg"><label>Sub-category</label><select id="f-subcat"></select></div>
      <div class="fg"><label>State</label><select id="f-state"></select></div>
      <div class="fg"><label>Status</label><select id="f-status"></select></div>
      <div class="fg"><label>Manufacturing Plant</label><select id="f-plant"></select></div>
      <div class="fg"><label>Resolution Type</label><select id="f-resolution"></select></div>
      <button class="resetbtn" id="reset">Reset filters</button>
    </div>

    <div class="card toptrend" id="sec-top3">
      <h3>Top 3 Problems</h3>
      <div class="hint">The 3 largest defect types for the selected months and filters. Click a card to focus it; the other two keep their own lanes and scale.</div>
      <div class="t3cards" id="top3cards"></div>
      <div class="t3insight" id="top3insight"></div>
      <div class="chartbox tall"><canvas id="chTop3"></canvas></div>
      <div id="top3lanes"></div>
    </div>

    <div class="section-title" id="sec-defects">Defect Breakdown</div>
    <div class="grid g2">
      <div class="card"><h3>Defects by Category</h3><div class="hint">Excludes "No Issue". Where to focus process-improvement effort.</div><div class="chartbox"><canvas id="chCat"></canvas></div></div>
      <div class="card"><h3>Top Defect Sub-categories (Pareto)</h3><div class="hint">80/20 view — the few defect types driving most of the volume.</div><div class="chartbox"><canvas id="chPareto"></canvas></div></div>
    </div>

    <div class="section-title" id="sec-segments">Segments</div>
    <div class="grid g3">
      <div class="card"><h3>By Customer Type</h3><div class="hint">Which segments generate defect load.</div><div class="chartbox"><canvas id="chCust"></canvas></div></div>
      <div class="card"><h3>By Manufacturing Plant</h3><div class="hint">Defect attribution by plant.</div><div class="chartbox"><canvas id="chPlant"></canvas></div></div>
      <div class="card"><h3>Status (Closed vs WIP)</h3><div class="hint">Resolution progress.</div><div class="chartbox"><canvas id="chStatus"></canvas></div></div>
    </div>

    <div class="section-title" id="sec-geo">Geography &amp; TAT</div>
    <div class="grid g2">
      <div class="card"><h3>Top States by Defects</h3><div class="hint">Geographic concentration — where to position field teams.</div><div class="chartbox tall"><canvas id="chState"></canvas></div></div>
      <div class="card"><h3>Defect Resolution Timeline</h3><div class="hint">Average TAT (days) per month — is resolution speed improving?</div><div class="chartbox tall"><canvas id="chTATtrend"></canvas></div></div>
    </div>

    <div class="section-title" id="sec-production">Production &amp; Customer Analysis</div>
    <div class="grid g2">
      <div class="card"><h3>Top Defects by Production Batch</h3><div class="hint">Defect category mix per manufacturing plant — which defect dominates each batch.</div><div class="chartbox tall"><canvas id="chBatch"></canvas></div></div>
      <div class="card"><h3>Customer × Defect Heatmap</h3><div class="hint">Defect concentration by customer type. Darker = more defects.</div><div id="heatmap" class="heatmap"></div></div>
    </div>

    <div class="section-title" id="sec-trend">Volume &amp; Trend</div>
    <div class="grid g2">
      <div class="card"><h3>Monthly Closed vs WIP</h3><div class="hint">Resolution progress per month — closed and open modules.</div><div class="chartbox"><canvas id="chMonthly"></canvas></div></div>
      <div class="card"><h3>Defect Category Trend</h3><div class="hint">How each category moves month to month.</div><div class="chartbox"><canvas id="chCatTrend"></canvas></div></div>
    </div>

    <div class="section-title" id="sec-records">Module-level Records</div>
    <div class="card">
      <div class="tablebar">
        <div class="hint" id="tcount" style="margin:0"></div>
        <input id="search" placeholder="Search serial, complaint no…">
      </div>
      <div class="tableScroll">
        <table id="tbl">
          <thead><tr>
            <th data-k="month">Month</th><th data-k="serial">Serial</th>
            <th data-k="customer_type">Customer</th><th data-k="state">State</th>
            <th data-k="category">Category</th><th data-k="subcategory">Sub-category</th>
            <th data-k="plant">Plant</th><th data-k="status">Status</th>
            <th data-k="complaint_no">Complaint No.</th>
          </tr></thead>
          <tbody id="tbody"></tbody>
        </table>
      </div>
      <div class="pager"><span id="pginfo"></span>
        <input type="number" id="pgjump" class="pager-jump" min="1" placeholder="#">
        <button id="pgjumpbtn">Go</button>
        <button id="prev">Prev</button><button id="next">Next</button></div>
    </div>

  </main>
</div>

<div class="loading" id="loading">
  <div class="loading-logo">
    <img src="data:image/png;base64,__FAVICON__" class="loading-dim" alt="">
    <div class="loading-fill" id="logo-fill"><img src="data:image/png;base64,__FAVICON__" alt=""></div>
  </div>
  <div class="loading-title">Loading dashboard…</div>
  <div class="loading-pct" id="load-pct">0%</div>
</div>
<script src="ask.js"></script>
<script>
let DB=null;
const MONTHS = ["2024-12","2025-01","2025-02","2025-03","2025-04","2025-05","2025-06","2025-07","2025-08","2025-09","2025-10","2025-11","2025-12","2026-01","2026-02","2026-03","2026-04","2026-05","2026-06","2026-07","2026-08","2026-09","2026-10","2026-11"];
const MLABEL = {"2024-12":"Dec-24","2025-01":"Jan-25","2025-02":"Feb-25","2025-03":"Mar-25","2025-04":"Apr-25","2025-05":"May-25","2025-06":"Jun-25","2025-07":"Jul-25","2025-08":"Aug-25","2025-09":"Sep-25","2025-10":"Oct-25","2025-11":"Nov-25","2025-12":"Dec-25","2026-01":"Jan-26","2026-02":"Feb-26","2026-03":"Mar-26","2026-04":"Apr-26","2026-05":"May-26","2026-06":"Jun-26","2026-07":"Jul-26","2026-08":"Aug-26","2026-09":"Sep-26","2026-10":"Oct-26","2026-11":"Nov-26"};
// "Data through" + header range derive from MONTHS so they never go stale
const M2FULL=m=>MLABEL[m].replace('-',' 20');
document.getElementById('data-through').textContent=M2FULL(MONTHS[MONTHS.length-1]);
document.getElementById('pagehead-sub').textContent='Field service & module defect tracking · '+M2FULL(MONTHS[0])+'–'+M2FULL(MONTHS[MONTHS.length-1]);
const CAT_ORDER = ["Junction Box Defects","Ribbon Soldering Issue","Cell and Module Defects","Physical and External Damage","Transit Damage","Aesthetic","No Issue","Inspection"];
const ROOT=getComputedStyle(document.documentElement);
const V=n=>ROOT.getPropertyValue(n).trim();
// custom properties are not pre-converted; resolve via a probe element (cached)
const rgbCache={};let rgbProbe=null;
function rgb(n){
  if(rgbCache[n])return rgbCache[n];
  if(!rgbProbe){rgbProbe=document.createElement('i');
    rgbProbe.style.cssText='position:absolute;left:-9999px;width:0;height:0';
    document.body.appendChild(rgbProbe);}
  rgbProbe.style.color='var('+n+')';
  const m=getComputedStyle(rgbProbe).color.match(/\d+/g);
  return rgbCache[n]=m?m.slice(0,3).join(','):'40,97,255';
}
const A=(n,a)=>'rgba('+rgb(n)+','+a+')';
let COLORS=['--c0','--c1','--c2','--c3','--c4','--c5','--c6','--c7'].map(V);
Chart.defaults.color=V('--text-3');Chart.defaults.borderColor=V('--grid');Chart.defaults.font.family=V('--font');Chart.defaults.animation=false;
const isMobile=()=>window.innerWidth<=768;

// ---------- state ----------
let selMonths = new Set(MONTHS);
const state={customer:'All',custname:'All',category:'All',subcat:'All',stateF:'All',status:'All',plant:'All',resolution:'All'};
let sortK='month',sortDir=1,search='',page=0;
const PAGE=50;
let totalTableRows=0;
const charts={};

// ---------- SQL helpers ----------
const DEFECT_COND="category != 'No Issue' AND NOT (category = 'Inspection' AND subcategory != 'Issue Found')";
const HIDE_NA=v=>!/^(n\/?a|na)$/i.test(v);

function query(sql){const stmt=DB.prepare(sql);const rows=[];while(stmt.step())rows.push(stmt.getAsObject());stmt.free();return rows;}
function esc(s){return String(s).replace(/'/g,"''");}
function h(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function monthList(){return MONTHS.filter(m=>selMonths.has(m)).map(m=>"'"+m+"'").join(',');}
function buildWhere(opts){
  if(!opts)opts={};
  const c=['1=1'];
  if(opts.months!==false) c.push('month IN ('+monthList()+')');
  if(state.customer!=='All') c.push("customer_type='"+esc(state.customer)+"'");
  if(state.custname!=='All') c.push("complaint_by='"+esc(state.custname)+"'");
  if(state.category!=='All') c.push("category='"+esc(state.category)+"'");
  if(state.subcat!=='All') c.push("subcategory='"+esc(state.subcat)+"'");
  if(state.stateF!=='All') c.push("state='"+esc(state.stateF)+"'");
  if(state.status!=='All') c.push("status='"+esc(state.status)+"'");
  if(state.plant!=='All') c.push("plant='"+esc(state.plant)+"'");
  if(state.resolution!=='All') c.push("resolution='"+esc(state.resolution)+"'");
  if(opts.defects) c.push(DEFECT_COND);
  return ' WHERE '+c.join(' AND ');
}

// ---------- maps built after data loads ----------
const SUBMAP={};
const CUST_TYPE_TO_NAME={};
const CUST_NAME_TO_TYPE={};

// ---------- month picker + search ----------
const monthsEl=document.getElementById('months');
const CAL_SVG='<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"></rect><line x1="3" y1="9" x2="21" y2="9"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="16" y1="2" x2="16" y2="6"></line></svg>';
const SEARCH_SVG='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>';
let calOpen=false, hdrSearchOpen=false;let calAnchorEl;
let hdrSearchWrap,hdrSearchBtn,hdrSearchInput,calBtnEl,monthPopEl,popAllEl,mpShowEl;
const monthChipEls={};

function summaryLabel(){
  const sel=MONTHS.filter(m=>selMonths.has(m));
  if(sel.length===MONTHS.length) return 'All months';
  if(sel.length===1) return MLABEL[sel[0]];
  return MLABEL[sel[0]].slice(0,3)+'–'+MLABEL[sel[sel.length-1]].slice(0,3)+' 26';
}

function setSearch(v){
  search=v;page=0;
  if(hdrSearchInput && hdrSearchInput.value!==v) hdrSearchInput.value=v;
  const low=document.getElementById('search'); if(low && low.value!==v) low.value=v;
  refresh();
}

function syncHeaderUI(){
  const allSel=selMonths.size===MONTHS.length;
  hdrSearchWrap.className='hdr-search'+(hdrSearchOpen?' open':'');
  hdrSearchBtn.classList.toggle('on',hdrSearchOpen);
  calBtnEl.className='cal-btn'+((calOpen||!allSel)?' active':'');
  calBtnEl.querySelector('.rng').textContent=allSel?'All months':summaryLabel();
  const cnt=calBtnEl.querySelector('.mo-chip');
  cnt.textContent=allSel?'':selMonths.size+' mo'; cnt.hidden=allSel;
  monthPopEl.classList.toggle('open',calOpen);
  popAllEl.classList.toggle('active',allSel);
  MONTHS.forEach(m=>monthChipEls[m]&&monthChipEls[m].classList.toggle('sel',!allSel&&selMonths.has(m)));
  const fN=[...document.querySelectorAll('.filters select')].filter(s=>s.value!=='All').length;
  const fEl=document.getElementById('f-on-n'); if(fEl)fEl.textContent=fN;
  const fc=document.getElementById('f-on'); if(fc)fc.classList.toggle('zero',!fN);
  mpShowEl.textContent=summaryLabel();
  if(hdrSearchInput && document.activeElement!==hdrSearchInput && hdrSearchInput.value!==search) hdrSearchInput.value=search;
}

function buildHeaderTools(){
  monthsEl.innerHTML='';
  monthsEl.style.position='relative';

  calBtnEl=document.createElement('button'); calBtnEl.type='button'; calBtnEl.className='cal-btn'; calBtnEl.title='Select month'; calBtnEl.innerHTML=CAL_SVG+'<span class="rng"></span><span class="mo-chip"></span>';
  calBtnEl.onclick=e=>{e.stopPropagation();calOpen=!calOpen;syncHeaderUI();};
  calAnchorEl=document.createElement('span'); calAnchorEl.className='cal-anchor'; calAnchorEl.style.cssText='position:relative';
  calAnchorEl.appendChild(calBtnEl); monthsEl.appendChild(calAnchorEl);

  hdrSearchWrap=document.createElement('div'); hdrSearchWrap.className='hdr-search';
  hdrSearchBtn=document.createElement('button'); hdrSearchBtn.type='button'; hdrSearchBtn.className='hdr-search-btn'; hdrSearchBtn.innerHTML=SEARCH_SVG;
  hdrSearchInput=document.createElement('input'); hdrSearchInput.className='hdr-search-input'; hdrSearchInput.placeholder='Search serial, complaint no…';
  hdrSearchBtn.onclick=e=>{e.stopPropagation();hdrSearchOpen=!hdrSearchOpen;syncHeaderUI();if(hdrSearchOpen)setTimeout(()=>hdrSearchInput.focus(),60);};
  hdrSearchInput.oninput=e=>setSearch(e.target.value);
  hdrSearchWrap.appendChild(hdrSearchBtn); hdrSearchWrap.appendChild(hdrSearchInput);

  monthPopEl=document.createElement('div'); monthPopEl.className='month-pop';
  monthPopEl.onclick=e=>e.stopPropagation();
  const head=document.createElement('div'); head.className='mp-head';
  const ttl=document.createElement('span'); ttl.className='mp-title'; ttl.textContent='Select month'; head.appendChild(ttl);
  popAllEl=document.createElement('button'); popAllEl.type='button'; popAllEl.className='mp-all'; popAllEl.textContent='All';
  popAllEl.onclick=()=>{selMonths=new Set(MONTHS);refresh();};
  head.appendChild(popAllEl); monthPopEl.appendChild(head);
  const hint=document.createElement('div'); hint.className='mp-hint'; hint.innerHTML='Click a month · hold ⇧ Shift to compare several';
  const rstBtn=document.getElementById('rst-top'); rstBtn.parentNode.insertBefore(hdrSearchWrap, rstBtn);
  monthPopEl.appendChild(hint);
  const SHORTM=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const years=[...new Set(MONTHS.map(m=>m.slice(0,4)))];
  years.forEach(yr=>{
    const grp=document.createElement('div'); grp.className='mp-year';
    const lbl=document.createElement('div'); lbl.className='mp-year-lbl'; lbl.textContent=yr; grp.appendChild(lbl);
    const grid=document.createElement('div'); grid.className='mp-grid';
    MONTHS.filter(m=>m.slice(0,4)===yr).forEach(m=>{
      const c=document.createElement('button'); c.type='button'; c.className='mp-chip'; c.textContent=SHORTM[parseInt(m.slice(5,7),10)-1];
      c.onclick=e=>{
        if(e.shiftKey){
          if(selMonths.has(m)){selMonths.delete(m); if(selMonths.size===0)selMonths.add(m);}
          else selMonths.add(m);
        } else selMonths=new Set([m]);
        refresh();
      };
      grid.appendChild(c); monthChipEls[m]=c;
    });
    grp.appendChild(grid); monthPopEl.appendChild(grp);
  });
  const foot=document.createElement('div'); foot.className='mp-foot'; foot.innerHTML='Showing: <span id="mp-showing"></span>'; monthPopEl.appendChild(foot);
  calAnchorEl.appendChild(monthPopEl);
  mpShowEl=foot.querySelector('#mp-showing');

  document.addEventListener('mousedown',e=>{
    if(fdList&&fdList.contains(e.target))return; // dropdown rows live on <body> — not "outside"
    if(calOpen && !monthPopEl.contains(e.target) && !calBtnEl.contains(e.target)){calOpen=false;syncHeaderUI();}
    if(hdrSearchOpen && !hdrSearchWrap.contains(e.target)){hdrSearchOpen=false;syncHeaderUI();}
    const fB=document.getElementById('f-on'),fP=document.querySelector('.filters');
    if(fP.classList.contains('show') && !fP.contains(e.target) && !fB.contains(e.target)){fP.classList.remove('show');fB.classList.remove('open');fB.setAttribute('aria-expanded','false');}
  },true);
}

// ---------- filter population ----------
function fill(id,vals,cur){
  const s=document.getElementById(id);
  s.innerHTML='';
  ['All',...vals].forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;if(v===cur)o.selected=true;s.appendChild(o);});
}
function uniq(col,filter){
  const vals=query("SELECT DISTINCT "+col+" FROM complaints WHERE "+col+" IS NOT NULL AND "+col+" != '' ORDER BY "+col).map(r=>r[col]);
  return filter?vals.filter(filter):vals;
}
function populateFilters(){
  populateCustCascade();
  const cats=query("SELECT DISTINCT category FROM complaints").map(r=>r.category);
  fill('f-category',CAT_ORDER.filter(c=>c!=='No Issue'&&cats.includes(c)),state.category);
  populateSub();
  fill('f-state',uniq('state',HIDE_NA),state.stateF);
  fill('f-status',uniq('status'),state.status);
  fill('f-plant',uniq('plant',HIDE_NA),state.plant);
  fill('f-resolution',uniq('resolution',v=>HIDE_NA(v)&&v!=='WIP'),state.resolution);
}
function populateSub(){
  let subs=[];
  if(state.category!=='All'&&SUBMAP[state.category]) subs=[...SUBMAP[state.category]].sort();
  else { const s=new Set(); Object.values(SUBMAP).forEach(set=>set.forEach(v=>s.add(v))); subs=[...s].sort(); }
  fill('f-subcat',subs,state.subcat);
}
function populateCustCascade(){
  let types, names;
  if(state.custname!=='All'&&CUST_NAME_TO_TYPE[state.custname]){
    types=[...CUST_NAME_TO_TYPE[state.custname]].sort();
  } else {
    types=uniq('customer_type');
  }
  if(state.customer!=='All'&&CUST_TYPE_TO_NAME[state.customer]){
    names=[...CUST_TYPE_TO_NAME[state.customer]].sort();
  } else {
    names=uniq('complaint_by');
  }
  fill('f-customer',types,state.customer);
  fill('f-custname',names,state.custname);
}

// prior period for KPI chips: the contiguous run of the same number of months
// immediately before the selection (hidden when selection spans gaps or hits the start)
function prevMonths(){
  const selM=MONTHS.filter(m=>selMonths.has(m));
  if(!selM.length)return null;
  const idx=selM.map(m=>MONTHS.indexOf(m));
  for(let i=1;i<idx.length;i++)if(idx[i]!==idx[i-1]+1)return null;
  const i0=idx[0];
  if(i0<idx.length)return null;
  const pidx=MONTHS.slice(i0-idx.length,i0);
  return {set:new Set(pidx),label:pidx.length===1?MLABEL[pidx[0]]:MLABEL[pidx[0]]+'–'+MLABEL[pidx[pidx.length-1]]};
}
// KPI trend chip: ▲/▼ % vs prior period, colored by whether the move is good
function chip(id,goodUp,cur,prev){
  const el=document.getElementById(id);
  if(prev==null||prev===0||!isFinite((cur-prev)/prev)){el.className='chip';el.textContent='';return;}
  const d=(cur-prev)/prev*100,up=d>=0,good=up===goodUp;
  el.className='chip on '+(good?'good':'bad');
  el.textContent=(up?'▲ ':'▼ ')+Math.abs(d).toFixed(1)+'%';
}
// ----------
/* vertical (or horizontal for indexAxis:y) token-tinted ramps for bars & area fills */
function grads(sctx,n,t1,t0){
  const c=(sctx&&sctx.chart&&sctx.chart.ctx)?sctx.chart.ctx:(sctx&&sctx.canvas?sctx.ctx:null);
  if(!c)return'rgba('+rgb(n)+','+t1+')';
  const horiz=sctx.chart&&sctx.chart.options&&sctx.chart.options.indexAxis==='y';
  const g=horiz?c.createLinearGradient(0,0,c.canvas.width,0):c.createLinearGradient(0,0,0,c.canvas.height);
  const r=rgb(n);
  g.addColorStop(0,'rgba('+r+','+t1+')');
  g.addColorStop(1,'rgba('+r+','+t0+')');
  return g;
}
// draws the running total in the doughnut hole + a small caption
const centerTxt={id:'ctr',afterDraw(c){
  const o=(c.config.options.plugins&&c.config.options.plugins.ctr)||{};
  const total=o.total||0;
  if(!total)return;
  const a=c.chartArea,x=(a.left+a.right)/2,y=(a.top+a.bottom)/2,ctx=c.ctx;
  ctx.save();
  ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.font='700 20px system-ui, sans-serif';ctx.fillStyle=V('--text-1');
  ctx.fillText(total.toLocaleString(),x,y-7);
  ctx.font='600 10px system-ui, sans-serif';ctx.fillStyle=V('--text-3');
  ctx.fillText(o.label||'',x,y+13);
  ctx.restore();
}};
// ---------- chart factory ----------
function mkBar(id,labels,data,opts={}){
  if(charts[id])charts[id].destroy();
  charts[id]=new Chart(document.getElementById(id),{type:opts.horizontal?'bar':'bar',
    data:{labels,datasets:[{data,backgroundColor:opts.colors||COLORS[0],borderRadius:6,maxBarThickness:40}]},
    options:{indexAxis:opts.horizontal?'y':'x',responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>' '+c.parsed[opts.horizontal?'x':'y'].toLocaleString()}}},
      scales:{x:{grid:{display:!opts.horizontal},ticks:{autoSkip:false}},y:{beginAtZero:true,ticks:{precision:0}}}}});
}
function mkDonut(id,labels,data,cols,ctr){
  if(charts[id])charts[id].destroy();
  const mob=isMobile();
  charts[id]=new Chart(document.getElementById(id),{type:'doughnut',plugins:[centerTxt],
    data:{labels,datasets:[{data,backgroundColor:cols||COLORS,borderWidth:0}]},
    options:{responsive:true,maintainAspectRatio:false,cutout:'62%',
      plugins:{ctr:{total:ctr?data.reduce((a,b)=>a+b,0):0,label:ctr?ctr.label:''},
      legend:{position:mob?'bottom':'right',labels:{boxWidth:mob?10:12,padding:mob?6:8,font:{size:mob?10:11}}},
      tooltip:{callbacks:{label:c=>' '+c.label+': '+c.parsed.toLocaleString()}}}}});
}
function mkStacked(id,labels,datasets){
  if(charts[id])charts[id].destroy();
  const mob=isMobile();
  charts[id]=new Chart(document.getElementById(id),{type:'bar',
    data:{labels,datasets:datasets.map(d=>Object.assign({},d,{maxBarThickness:38}))},
    options:{responsive:true,maintainAspectRatio:false,
      plugins:{legend:{position:'top',labels:{boxWidth:mob?10:12,padding:mob?6:8,font:{size:mob?10:11}}}},
      scales:{x:{stacked:true,ticks:{font:{size:mob?10:12}}},y:{stacked:true,beginAtZero:true,ticks:{precision:0,font:{size:mob?10:12}}}}}});
}
function mkLines(id,labels,datasets){
  if(charts[id])charts[id].destroy();
  const mob=isMobile();
  charts[id]=new Chart(document.getElementById(id),{type:'line',
    data:{labels,datasets:datasets.map((d,i)=>Object.assign({
      fill:d.fill!==undefined?d.fill:'origin',
      backgroundColor:d.backgroundColor||(c=>grads(c,COLORS[i%COLORS.length],.18,.01))},d))},
    options:{responsive:true,maintainAspectRatio:false,
      plugins:{legend:{position:'top',labels:{usePointStyle:true,pointStyle:'circle',padding:mob?6:8,font:{size:mob?10:12}}}},
      scales:{x:{grid:{display:false},ticks:{font:{size:mob?10:12}}},y:{grid:{display:false},beginAtZero:true,ticks:{precision:0,font:{size:mob?10:12}}}},
      elements:{line:{tension:.3,borderWidth:mob?2:3},point:{radius:0,hitRadius:14,hoverRadius:mob?4:5.5,hoverBorderWidth:0,pointBackgroundColor:c=>c.dataset.borderColor||COLORS[0]}}}});
}

// ---------- Top 3 problems: focus view ----------
let t3Focus=0;
function drawTop3(selM,wd){
  const top3rows=query("SELECT subcategory,SUM(weight) as total FROM complaints"+wd+" GROUP BY subcategory ORDER BY total DESC LIMIT 3");
  if(t3Focus>=top3rows.length)t3Focus=0;
  const L=selM.map(m=>MLABEL[m]),n=selM.length,tm={};
  if(top3rows.length){
    const inList=top3rows.map(r=>"'"+esc(r.subcategory)+"'").join(',');
    query("SELECT month,subcategory,SUM(weight) as total FROM complaints"+buildWhere({defects:true,months:false})+
      " AND subcategory IN ("+inList+") AND month IN ("+monthList()+") GROUP BY month,subcategory")
      .forEach(r=>{(tm[r.subcategory]=tm[r.subcategory]||{})[r.month]=r.total;});
  }
  const ser=top3rows.map((r,i)=>({n:r.subcategory,t:r.total,i,c:COLORS[i],v:selM.map(m=>(tm[r.subcategory]||{})[m]||0)}));
  const TT=ser.reduce((a,x)=>a+x.t,0);
  const pct=x=>n>1&&x.v[n-2]?Math.round((x.v[n-1]-x.v[n-2])/x.v[n-2]*1000)/10:null;
  const chS=ch=>ch===null?'':(ch>0?'+':'')+ch+'%';
  const spark=v=>{const mx=Math.max(...v)||1;return v.map((y,j)=>(v.length>1?j/(v.length-1)*120:60).toFixed(1)+','+(30-y/mx*28).toFixed(1)).join(' ');};
  const cards=document.getElementById('top3cards');
  cards.innerHTML=ser.map(x=>{const ch=pct(x),sh=TT?x.t/TT*100:0;
    return `<button type="button" class="t3card" aria-pressed="${x.i===t3Focus}" data-i="${x.i}" style="--sc:${x.c}">`+
      `<span class="t3top"><span class="t3l"><span class="t3n"><i></i>${h(x.n)}</span><span class="t3v">${x.t.toLocaleString()}</span>`+
      `<span class="t3s">modules · ${Math.round(sh)}% of top 3</span></span>`+
      `<span class="t3r">${ch===null?'':`<span class="t3ch ${ch>0?'up':'dn'}">${chS(ch)}</span>`}`+
      `<svg width="120" height="32" viewBox="0 0 120 32" aria-hidden="true"><polyline points="${spark(x.v)}"/></svg></span></span>`+
      `<span class="t3bar"><span style="width:${sh.toFixed(1)}%"></span></span></button>`;}).join('');
  cards.onclick=e=>{const b=e.target.closest('.t3card');if(b){t3Focus=+b.dataset.i;drawTop3(selM,wd);}};
  const f=ser[t3Focus],ins=document.getElementById('top3insight'),lanes=document.getElementById('top3lanes');
  ins.textContent='';lanes.innerHTML='';
  if(!f){mkLines('chTop3',L,[{label:'No defects',data:L.map(()=>0),borderColor:COLORS[0]}]);return;}
  if(n===1){mkBar('chTop3',ser.map(x=>x.n),ser.map(x=>x.v[0]),{colors:c=>grads(c,'--c'+c.dataIndex,.95,.5)});return;}
  const so=[...f.v].sort((a,b)=>a-b),q=p=>so[Math.round(p*(n-1))],z=f.v[n-1],ch=pct(f);
  ins.innerHTML=`<b>${h(f.n)}</b> · ${L[n-1]}: ${z.toLocaleString()}`+(ch===null?'':`, ${ch>0?'up':'down'} ${Math.abs(ch)}% on ${L[n-2]}`)+
    `, ${z>q(.75)?'above':z<q(.25)?'below':'within'} its usual ${q(.25).toLocaleString()}–${q(.75).toLocaleString()} a month`;
  const others=ser.filter(x=>x.i!==t3Focus);
  lanes.innerHTML=others.map((x,k)=>`<div class="t3lane"><div class="t3lh"><span><i style="background:${x.c}"></i><b>${h(x.n)}</b>own scale, top ${Math.max(...x.v).toLocaleString()}</span>`+
    `<span><b>${L[n-1]}: ${x.v[n-1].toLocaleString()}</b>${chS(pct(x))}</span></div><div class="chartbox lane"><canvas id="chTop3l${k}"></canvas></div></div>`).join('');
  const avg=f.v.reduce((a,b)=>a+b,0)/n;
  // ponytail: y-axis width pinned to 52px so the lanes line up with the main chart month by month
  const bars=(id,x,big)=>{if(charts[id])charts[id].destroy();
    charts[id]=new Chart(document.getElementById(id),{type:'bar',
      data:{labels:L,datasets:[{label:x.n,data:x.v,borderRadius:4,maxBarThickness:28,
        backgroundColor:x.v.map((_,j)=>j===n-1?x.c:A('--c'+x.i,.8))}].concat(big?[{type:'line',label:'Avg',data:L.map(()=>avg),
        borderColor:V('--text-3'),borderDash:[4,4],borderWidth:1,pointRadius:0}]:[])},
      options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
        plugins:{legend:{display:false},tooltip:big?{filter:c=>c.datasetIndex===0,callbacks:{
          label:c=>ser.map(s=>' '+s.n+': '+s.v[c.dataIndex].toLocaleString()),
          footer:c=>'Top 3 total: '+ser.reduce((a,s)=>a+s.v[c[0].dataIndex],0).toLocaleString()+'  ·  avg '+Math.round(avg).toLocaleString()+' / month'}}:{}},
        scales:{x:{display:big,grid:{display:false},ticks:{maxRotation:0,autoSkip:true,maxTicksLimit:isMobile()?6:12}},
          y:{beginAtZero:true,afterFit:a=>{a.width=52},border:{display:false},grid:{display:big,color:V('--grid')},ticks:{display:big,precision:0,maxTicksLimit:4}}}}});};
  bars('chTop3',f,true);others.forEach((x,k)=>bars('chTop3l'+k,x,false));
}

// ---------- main refresh ----------
function refresh(){
  syncHeaderUI();
  populateSub();
  const selM=MONTHS.filter(m=>selMonths.has(m));
  const w=buildWhere();
  const wd=buildWhere({defects:true});

  // KPIs
  const kpi=query("SELECT SUM(weight) as total,"+
    "SUM(CASE WHEN LOWER(status) LIKE '%closed%' THEN weight ELSE 0 END) as closed,"+
    "SUM(CASE WHEN LOWER(status) LIKE '%wip%' THEN weight ELSE 0 END) as wip,"+
    "ROUND(SUM(CASE WHEN settle_days>=0 THEN settle_days*weight ELSE 0 END)*1.0/"+
    "NULLIF(SUM(CASE WHEN settle_days>=0 THEN weight ELSE 0 END),0),1) as avg_tat"+
    " FROM complaints"+w)[0]||{};
  const total=kpi.total||0,closed=kpi.closed||0,wip=kpi.wip||0,avgTAT=kpi.avg_tat||0;
  const closureRate=total?Math.round(closed/total*1000)/10:0;

  // prior-period KPIs for the trend chips
  const pm=prevMonths();
  let pPrev=null;
  if(pm){
    const pIn=[...pm.set].map(m=>"'"+m+"'").join(',');
    const pv=query("SELECT SUM(weight) as t,"+
      "SUM(CASE WHEN LOWER(status) LIKE '%closed%' THEN weight ELSE 0 END) as c,"+
      "SUM(CASE WHEN LOWER(status) LIKE '%wip%' THEN weight ELSE 0 END) as w,"+
      "ROUND(SUM(CASE WHEN settle_days>=0 THEN settle_days*weight ELSE 0 END)*1.0/"+
      "NULLIF(SUM(CASE WHEN settle_days>=0 THEN weight ELSE 0 END),0),1) as avg_tat"+
      " FROM complaints"+buildWhere({months:false})+" AND month IN ("+pIn+")")[0]||{};
    pPrev={kVal:state.status==='All'?(pv.c||0):(pv.t||0),
      rate:(pv.t||0)?Math.round((pv.c||0)/(pv.t||0)*1000)/10:0,
      tat:pv.avg_tat||0, wip:pv.w||0, label:pm.label};
  }

  const kLabel=state.status==='All'?'Modules Serviced (Closed)':('Modules Serviced ('+state.status+')');
  document.getElementById('k-closed-label').textContent=kLabel;
  const kVal=state.status==='All'?closed:total;
  document.getElementById('k-closed').textContent=kVal.toLocaleString();
  document.getElementById('k-closed-note').textContent=pPrev
    ?('vs. '+pPrev.kVal.toLocaleString()+' · '+pPrev.label)
    :(selMonths.size===1?MLABEL[[...selMonths][0]]:'');
  chip('k-closed-chip',true,kVal,pPrev?pPrev.kVal:null);
  document.getElementById('k-closure').textContent=closureRate+'%';
  const closureNote=document.getElementById('k-closure-note');
  closureNote.textContent=closed.toLocaleString()+' closed of '+total.toLocaleString();
  closureNote.style.color=closureRate>=90?'var(--success)':closureRate>=70?'var(--warn-text)':'var(--danger)';
  chip('k-closure-chip',true,closureRate,pPrev?pPrev.rate:null);
  document.getElementById('k-tat').textContent=avgTAT;
  const tatNote=document.getElementById('k-tat-note');
  tatNote.textContent=avgTAT<=30?'Within 30-day SOP':'Exceeds 30-day SOP';
  tatNote.style.color=avgTAT<=30?'var(--success)':'var(--danger)';
  chip('k-tat-chip',false,avgTAT,pPrev?pPrev.tat:null);
  document.getElementById('k-wip').textContent=wip.toLocaleString();
  const wipNote=document.getElementById('k-wip-note');
  wipNote.textContent=wip>0?wip.toLocaleString()+' modules still open':'All resolved';
  wipNote.style.color=wip===0?'var(--success)':wip>100?'var(--danger)':'var(--warn-text)';
  chip('k-wip-chip',false,wip,pPrev?pPrev.wip:null);

  drawTop3(selM,wd);
  // ---- Defects by category ----
  const catRows=query("SELECT category,SUM(weight) as total FROM complaints"+wd+" GROUP BY category");
  const catMap={};catRows.forEach(r=>catMap[r.category]=r.total);
  const catLabels=CAT_ORDER.filter(c=>c!=='No Issue'&&catMap[c]);
  mkBar('chCat',catLabels,catLabels.map(c=>catMap[c]),{colors:s=>grads(s,'--c'+(s.dataIndex%COLORS.length),.95,.5)});
  // ---- Pareto ----
  const ps=query("SELECT subcategory,SUM(weight) as total FROM complaints"+wd+" GROUP BY subcategory ORDER BY total DESC LIMIT 12");
  mkBar('chPareto',ps.map(r=>r.subcategory),ps.map(r=>r.total),{horizontal:true,colors:s=>grads(s,'--c1',.95,.55)});

  // ---- Monthly closed vs WIP ----
  const monthlyRows=query("SELECT month,"+
    "SUM(CASE WHEN LOWER(status) LIKE '%closed%' THEN weight ELSE 0 END) as closed,"+
    "SUM(CASE WHEN LOWER(status) LIKE '%wip%' THEN weight ELSE 0 END) as wip"+
    " FROM complaints"+w+" GROUP BY month ORDER BY month");
  const mm={};monthlyRows.forEach(r=>mm[r.month]={closed:r.closed,wip:r.wip});
  mkStacked('chMonthly',selM.map(m=>MLABEL[m]),[
    {label:'Closed',data:selM.map(m=>(mm[m]&&mm[m].closed)||0),backgroundColor:V('--success'),borderRadius:4},
    {label:'WIP',data:selM.map(m=>(mm[m]&&mm[m].wip)||0),backgroundColor:V('--warning'),borderRadius:4}]);

  // ---- Category trend ----
  const ctRows=query("SELECT month,category,SUM(weight) as total FROM complaints"+wd+" GROUP BY month,category");
  const ctm={};ctRows.forEach(r=>{if(!ctm[r.category])ctm[r.category]={};ctm[r.category][r.month]=r.total;});
  const ctDatasets=catLabels.map((c,i)=>({label:c,backgroundColor:COLORS[i%COLORS.length],borderRadius:3,
    data:selM.map(m=>(ctm[c]&&ctm[c][m])||0)}));
  mkStacked('chCatTrend',selM.map(m=>MLABEL[m]),ctDatasets);

  // ---- Customer type ----
  const custRows=query("SELECT customer_type,SUM(weight) as total FROM complaints"+wd+" GROUP BY customer_type ORDER BY total DESC");
  mkBar('chCust',custRows.map(r=>r.customer_type),custRows.map(r=>r.total),{colors:s=>grads(s,'--c4',.95,.5)});
  // ---- Plant ----
  const plantRows=query("SELECT plant,SUM(weight) as total FROM complaints"+wd+
    " AND plant IS NOT NULL AND plant!='' AND LOWER(plant) NOT IN ('n/a','na') GROUP BY plant ORDER BY total DESC");
  mkDonut('chPlant',plantRows.map(r=>r.plant),plantRows.map(r=>r.total),null,{label:'MODULES'});
  // ---- Status ----
  const stRows=query("SELECT status,SUM(weight) as total FROM complaints"+wd+" GROUP BY status");
  mkDonut('chStatus',stRows.map(r=>r.status),stRows.map(r=>r.total),stRows.map(r=>/closed/i.test(r.status)?V('--success'):V('--warning')),{label:'DEFECTS'});
  // ---- States ----
  const stateRows=query("SELECT state,SUM(weight) as total FROM complaints"+wd+" GROUP BY state ORDER BY total DESC LIMIT 10");
  mkBar('chState',stateRows.map(r=>r.state),stateRows.map(r=>r.total),{horizontal:true,colors:s=>grads(s,'--c5',.95,.55)});
  // ---- TAT trend ----
  const tatRows=query("SELECT month,ROUND(SUM(CASE WHEN settle_days>=0 THEN settle_days*weight ELSE 0 END)*1.0/"+
    "NULLIF(SUM(CASE WHEN settle_days>=0 THEN weight ELSE 0 END),0),1) as avg_tat"+
    " FROM complaints"+w+" GROUP BY month ORDER BY month");
  const tatM={};tatRows.forEach(r=>tatM[r.month]=r.avg_tat||0);
  mkLines('chTATtrend',selM.map(m=>MLABEL[m]),[
    {label:'Avg TAT (days)',borderColor:COLORS[0],backgroundColor:s=>grads(s,'--c0',.3,.02),data:selM.map(m=>tatM[m]||0),fill:'origin'},
    {label:'30-day SOP',borderColor:V('--danger'),borderDash:[6,4],data:selM.map(()=>30),pointRadius:0,fill:false}]);
  // ---- Plant × category batch ----
  const batchRows=query("SELECT plant,category,SUM(weight) as total FROM complaints"+wd+
    " AND plant IS NOT NULL AND plant!='' AND LOWER(plant) NOT IN ('n/a','na') GROUP BY plant,category");
  const bpt={};batchRows.forEach(r=>bpt[r.plant]=(bpt[r.plant]||0)+r.total);
  const batchPlants=Object.entries(bpt).sort((a,b)=>b[1]-a[1]).map(x=>x[0]);
  const bm={};batchRows.forEach(r=>{if(!bm[r.category])bm[r.category]={};bm[r.category][r.plant]=r.total;});
  const batchDS=catLabels.map((c,i)=>({label:c,backgroundColor:COLORS[i%COLORS.length],borderRadius:3,
    data:batchPlants.map(p=>(bm[c]&&bm[c][p])||0)}));
  mkStacked('chBatch',batchPlants,batchDS.length?batchDS:[{label:'No defects',data:batchPlants.map(()=>0),backgroundColor:COLORS[0]}]);
  // ---- Customer × defect heatmap ----
  const heatRows=query("SELECT customer_type,category,SUM(weight) as total FROM complaints"+wd+" GROUP BY customer_type,category");
  const hct={};heatRows.forEach(r=>hct[r.customer_type]=(hct[r.customer_type]||0)+r.total);
  const custs=Object.entries(hct).sort((a,b)=>b[1]-a[1]).map(x=>x[0]);
  const hm={};let maxV=0;
  heatRows.forEach(r=>{if(!hm[r.customer_type])hm[r.customer_type]={};hm[r.customer_type][r.category]=r.total;if(r.total>maxV)maxV=r.total;});
  const hel=document.getElementById('heatmap');
  if(!custs.length||!catLabels.length){hel.innerHTML='<div class="hint">No data for current selection.</div>';}
  else{
    let html='<table><thead><tr><th></th>';
    catLabels.forEach(c=>{html+=`<th>${h(c)}</th>`;});
    html+='</tr></thead><tbody>';
    custs.forEach(cu=>{
      html+=`<tr><th class="rowlbl">${h(cu)}</th>`;
      catLabels.forEach(c=>{
        const v=(hm[cu]&&hm[cu][c])||0;
        const t=maxV?v/maxV:0;
        const bg=v?A('--c0',(0.12+t*0.85)):'var(--bg-app)';
        const fg=t>0.55?'var(--bg-surface)':'var(--text-1)';
        html+=`<td><div class="cell" style="background:${bg};color:${fg}" title="${h(cu)} · ${h(c)}: ${v.toLocaleString()}">${v?v.toLocaleString():''}</div></td>`;
      });
      html+='</tr>';
    });
    html+='</tbody></table>';
    hel.innerHTML=html;
  }

  renderTable();
}

// ---------- table ----------
function renderTable(){
  const SORT_COLS={month:1,serial:1,customer_type:1,state:1,category:1,subcategory:1,plant:1,status:1,complaint_no:1};
  const sortCol=SORT_COLS[sortK]?sortK:'month';
  const dir=sortDir===1?'ASC':'DESC';
  let searchCond='';
  if(search){const q=esc(search);searchCond=" AND (serial LIKE '%"+q+"%' OR project LIKE '%"+q+"%' OR complaint_no LIKE '%"+q+"%' OR subcategory LIKE '%"+q+"%')";}
  const base=" FROM complaints"+buildWhere()+" AND is_aggregate=0"+searchCond;
  totalTableRows=(query("SELECT COUNT(*) as cnt"+base)[0]||{}).cnt||0;
  const pages=Math.max(1,Math.ceil(totalTableRows/PAGE));
  if(page>=pages) page=Math.max(0,pages-1);
  const rows=query("SELECT month,serial,customer_type,state,category,subcategory,plant,status,complaint_no"+base+" ORDER BY "+sortCol+" "+dir+" LIMIT "+PAGE+" OFFSET "+(page*PAGE));
  const tb=document.getElementById('tbody');tb.innerHTML='';
  if(!rows.length){tb.innerHTML='<tr><td colspan="9" class="empty">No records match these filters</td></tr>';}
  rows.forEach(r=>{
    const tr=document.createElement('tr');
    const stcls=/wip/i.test(r.status)?'wip':'closed';
    tr.innerHTML=`<td>${h(MLABEL[r.month]||r.month)}</td><td>${h(r.serial||'—')}</td>
      <td>${h(r.customer_type)}</td><td>${h(r.state)}</td><td>${h(r.category)}</td><td>${h(r.subcategory)}</td>
      <td>${h(r.plant)}</td><td><span class="pill ${stcls}">${h(r.status)}</span></td><td>${h(r.complaint_no||'—')}</td>`;
    tb.appendChild(tr);
  });
  document.querySelector('.tableScroll').scrollTop=0;
  document.getElementById('tcount').textContent=totalTableRows.toLocaleString()+' complaint records';
  document.getElementById('pginfo').textContent=`Page ${page+1} of ${pages}`;
  document.getElementById('prev').disabled=page===0;
  document.getElementById('next').disabled=page>=pages-1;
  document.getElementById('pgjump').max=pages;
}

// ---------- rail scroll-spy ----------
const NAV_LINKS=[...document.querySelectorAll('.rail .rl')];
function setActiveNav(href){NAV_LINKS.forEach(l=>{const on=l.getAttribute('href')===href;l.classList.toggle('active',on);l.toggleAttribute('aria-current',on);});}
// sections are sparse banners with content gaps — deterministic rule: last section
// whose top has crossed the 35% viewport line wins, so the highlight never sticks stale
function spyPick(){
  const line=innerHeight*.35;let cur=NAV_LINKS[0].getAttribute('href');
  NAV_LINKS.forEach(l=>{const el=document.getElementById(l.getAttribute('href').slice(1));
    if(el&&el.getBoundingClientRect().top<=line)cur=l.getAttribute('href');});
  setActiveNav(cur);
}
let spyRaf=0;
const spyScroll=()=>{if(!spyRaf)spyRaf=requestAnimationFrame(()=>{spyRaf=0;spyPick();});};
window.addEventListener('scroll',spyScroll,{passive:true});
window.addEventListener('resize',spyScroll,{passive:true});
NAV_LINKS.forEach(l=>l.addEventListener('click',()=>setActiveNav(l.getAttribute('href'))));
spyPick();

// ---------- custom filter dropdowns ----------
// native <select> stays as source of truth; clicks/keys are re-routed to a styled list so
// the OS popup (blue highlight, sharp border) never appears. Cascades/reset untouched.
let fdSel=null,fdList=null,fdHit=0;
function fdClose(){if(fdSel){fdList.remove();fdList=null;fdSel.setAttribute('aria-expanded','false');fdSel=null;}}
function fdPaint(){[...fdList.children].forEach((r,i)=>{const on=i===fdHit;r.classList.toggle('hit',on&&!r.classList.contains('sel'));r.setAttribute('aria-selected',fdSel.options[i].selected);if(on)r.scrollIntoView({block:'nearest'});});fdList.id=fdSel.id+'-fd';fdSel.setAttribute('aria-activedescendant',fdSel.id+'-opt'+fdHit);}
function fdOpen(s){
  fdClose();fdSel=s;s.setAttribute('aria-expanded','true');
  fdList=document.createElement('div');fdList.className='fd-list';fdList.setAttribute('role','listbox');
  [...s.options].forEach((o,i)=>{const r=document.createElement('div');r.id=s.id+'-opt'+i;r.className='fd-row'+(o.selected?' sel':'');r.setAttribute('role','option');r.textContent=o.textContent;
    r.onmousedown=e=>e.preventDefault();
    r.onclick=()=>{if(s.value!==o.value){s.value=o.value;s.dispatchEvent(new Event('change',{bubbles:true}));}fdHit=i;fdClose();s.focus();};
    fdList.appendChild(r);});
  document.body.appendChild(fdList);
  fdHit=Math.max(0,[...s.options].findIndex(o=>o.selected));
  const b=s.getBoundingClientRect(),h=fdList.offsetHeight;
  fdList.style.left=b.left+'px';fdList.style.width=Math.max(b.width,120)+'px';
  fdList.style.top=(b.bottom+h>window.innerHeight-8?b.top-h-4:b.bottom+4)+'px';
  fdPaint();
}
function fdCommit(){const o=fdSel.options[fdHit];if(fdSel.value!==o.value){fdSel.value=o.value;fdSel.dispatchEvent(new Event('change',{bubbles:true}));}fdClose();fdSel.focus();}
function fdMove(d){const n=fdList.children.length;fdHit=(fdHit+d+n)%n;fdPaint();}
function fdTypeahead(k){const t=k.toLowerCase(),opts=[...fdSel.options];for(let i=1;i<=opts.length;i++){const j=(fdHit+i)%opts.length;if(opts[j].textContent.toLowerCase().startsWith(t)){fdHit=j;fdPaint();return;}}}
document.querySelectorAll('.fg select').forEach(s=>{
  s.setAttribute('aria-haspopup','listbox');s.setAttribute('aria-expanded','false');
  s.addEventListener('mousedown',e=>{e.preventDefault();s.focus();fdList&&fdSel===s?fdClose():fdOpen(s);});
  s.addEventListener('blur',()=>fdClose());
  s.addEventListener('keydown',e=>{
    if(fdSel===s){
      if(e.key==='ArrowDown'){e.preventDefault();fdMove(1);}
      else if(e.key==='ArrowUp'){e.preventDefault();fdMove(-1);}
      else if(e.key==='Home'){fdHit=0;fdPaint();}
      else if(e.key==='End'){fdHit=fdList.children.length-1;fdPaint();}
      else if(e.key==='Enter'){e.preventDefault();fdCommit();}
      else if(e.key===' '){e.preventDefault();fdCommit();}
      else if(e.key==='Escape'||e.key==='Tab'){fdClose();}
      else if(e.key.length===1&&e.key!==' '){e.preventDefault();fdTypeahead(e.key);}
    }else if(e.key==='Enter'||e.key===' '||e.key==='ArrowDown'){e.preventDefault();s.focus();fdOpen(s);}
  });
});
window.addEventListener('scroll',e=>{if(fdList&&!fdList.contains(e.target))fdClose();},{capture:true,passive:true});

// ---------- events ----------
document.getElementById('f-customer').onchange=e=>{state.customer=e.target.value;state.custname='All';page=0;populateCustCascade();refresh();};
document.getElementById('f-custname').onchange=e=>{state.custname=e.target.value;state.customer='All';page=0;populateCustCascade();refresh();};
document.getElementById('f-category').onchange=e=>{state.category=e.target.value;state.subcat='All';page=0;populateSub();refresh();};
document.getElementById('f-subcat').onchange=e=>{state.subcat=e.target.value;page=0;refresh();};
document.getElementById('f-state').onchange=e=>{state.stateF=e.target.value;page=0;refresh();};
document.getElementById('f-status').onchange=e=>{state.status=e.target.value;page=0;refresh();};
document.getElementById('f-plant').onchange=e=>{state.plant=e.target.value;page=0;refresh();};
document.getElementById('f-resolution').onchange=e=>{state.resolution=e.target.value;page=0;refresh();};
document.getElementById('reset').onclick=()=>{Object.assign(state,{customer:'All',custname:'All',category:'All',subcat:'All',stateF:'All',status:'All',plant:'All',resolution:'All'});selMonths=new Set(MONTHS);calOpen=false;hdrSearchOpen=false;search='';document.getElementById('search').value='';page=0;populateFilters();refresh();};
document.getElementById('rst-top').onclick=document.getElementById('reset').onclick;
document.getElementById('f-on').onclick=()=>{document.querySelector('.filters').scrollIntoView({behavior:'smooth',block:'center'});};
document.getElementById('search').oninput=e=>setSearch(e.target.value);
document.querySelectorAll('#tbl thead th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;if(sortK===k)sortDir*=-1;else{sortK=k;sortDir=1;}renderTable();});
document.getElementById('prev').onclick=()=>{if(page>0){page--;renderTable();}};
document.getElementById('next').onclick=()=>{if((page+1)*PAGE<totalTableRows){page++;renderTable();}};
function jumpToPage(){const v=parseInt(document.getElementById('pgjump').value,10);if(!v||v<1)return;const pages=Math.ceil(totalTableRows/PAGE);page=Math.min(Math.max(v,1),pages)-1;document.getElementById('pgjump').value='';renderTable();}
document.getElementById('pgjumpbtn').onclick=jumpToPage;
document.getElementById('pgjump').onkeydown=e=>{if(e.key==='Enter')jumpToPage();};

// ---------- init ----------
(async()=>{
  try{
    const SQL=await initSqlJs({locateFile:f=>'https://cdn.jsdelivr.net/npm/sql.js@1.10.3/dist/'+f});
    const resp=await fetch('data.db');
    const total=+resp.headers.get('content-length')||0;
    const reader=resp.body.getReader();
    const chunks=[];let loaded=0;
    const logoFill=document.getElementById('logo-fill');
    const pct=document.getElementById('load-pct');
    while(true){
      const{done,value}=await reader.read();
      if(done)break;
      chunks.push(value);loaded+=value.length;
      if(total){const p=Math.round(loaded/total*100);logoFill.style.height=p+'%';pct.textContent=p+'%';}
    }
    logoFill.style.height='100%';pct.textContent='Building charts…';
    const buf=new Uint8Array(await new Blob(chunks).arrayBuffer());
    DB=new SQL.Database(buf);
    initAsk({SQL,defectCond:DEFECT_COND,mlabel:MLABEL,h});
    query("SELECT DISTINCT category,subcategory FROM complaints WHERE category!='No Issue'")
      .forEach(r=>(SUBMAP[r.category]=SUBMAP[r.category]||new Set()).add(r.subcategory));
    query("SELECT DISTINCT customer_type,complaint_by FROM complaints WHERE customer_type IS NOT NULL AND complaint_by IS NOT NULL AND customer_type!='' AND complaint_by!=''")
      .forEach(r=>{
        (CUST_TYPE_TO_NAME[r.customer_type]=CUST_TYPE_TO_NAME[r.customer_type]||new Set()).add(r.complaint_by);
        (CUST_NAME_TO_TYPE[r.complaint_by]=CUST_NAME_TO_TYPE[r.complaint_by]||new Set()).add(r.customer_type);
      });
    const ld=document.getElementById('loading');
    populateFilters();
    buildHeaderTools();
    refresh();
    ld.classList.add('done');setTimeout(()=>ld.style.display='none',400);
  }catch(err){
    document.getElementById('loading').innerHTML='<div style="color:var(--danger)">Failed to load data: '+h(err.message)+'</div>';
  }
})();

// --- Filters: on-demand floating panel (prototype v2) ---
const ftBtn=document.getElementById('f-on');
const ftPanel=document.querySelector('.filters');
ftBtn.onclick=()=>{ftBtn.classList.toggle('open');ftPanel.classList.toggle('show');ftBtn.setAttribute('aria-expanded',ftPanel.classList.contains('show'));};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&ftPanel.classList.contains('show')){ftPanel.classList.remove('show');ftBtn.classList.remove('open');ftBtn.setAttribute('aria-expanded','false');}});

// --- Re-render charts on resize (legend repositioning) ---
let resizeTimer;
window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>refresh(),250);});
</script>
</body>
</html>"""

out = HTML.replace("__ORB__", ORB).replace("__FAVICON__", favicon_b64).replace("__HEADER_LOGO__", header_b64).replace("__HERO_BG__", hero_b64)
with open(os.path.join(FRONTEND_DIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(out)
print("Dashboard written: ../frontend/index.html (fetches data.db at runtime)")
