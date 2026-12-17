import { InputError } from "./input.js";
import type { PairResult } from "./pair.js";
import { escapeHtml, safeJsonForHtml } from "./render-html.js";

const PAIR_CSS = `
:root {
  color-scheme: light dark;
  --desktop-bg: radial-gradient(circle at 18% 12%, #dfe9f7 0%, #eef2f7 45%, #e6eaf2 100%);
  --window-bg: rgba(255, 255, 255, 0.8);
  --sidebar-bg: rgba(244, 246, 250, 0.68);
  --card-bg: rgba(255, 255, 255, 0.64);
  --card-strong: rgba(255, 255, 255, 0.88);
  --seg-bg: rgba(118, 118, 128, 0.12);
  --seg-active: #ffffff;
  --hairline: rgba(0, 0, 0, 0.08);
  --top-highlight: rgba(255, 255, 255, 0.55);
  --text: #1d1d1f;
  --text-secondary: #515154;
  --text-muted: #6e6e73;
  --accent: #007aff;
  --accent-soft: rgba(0, 122, 255, 0.12);
  --accent-ring: rgba(0, 122, 255, 0.28);
  --warn-bg: rgba(255, 159, 10, 0.14);
  --warn-border: rgba(178, 80, 0, 0.28);
  --warn-text: #8a3d00;
  --shadow-window: 0 0 0 0.5px rgba(0,0,0,0.12), 0 18px 46px -12px rgba(0,0,0,0.18);
  --shadow-card: 0 0 0 0.5px rgba(0,0,0,0.07), 0 4px 14px -4px rgba(0,0,0,0.07);
  --el-木: #1f7a37; --el-火: #c4141f; --el-土: #9a4700; --el-金: #48484a; --el-水: #005bb5;
  --mut-禄: #1f7a37; --mut-权: #7d2ae8; --mut-科: #0066cc; --mut-忌: #c4141f;
}
html[data-theme="dark"] {
  --desktop-bg: radial-gradient(circle at 18% 12%, #1b2434 0%, #14171f 48%, #0f1117 100%);
  --window-bg: rgba(40, 40, 44, 0.74);
  --sidebar-bg: rgba(30, 30, 34, 0.66);
  --card-bg: rgba(36, 36, 40, 0.6);
  --card-strong: rgba(46, 46, 52, 0.84);
  --seg-bg: rgba(255, 255, 255, 0.1);
  --seg-active: rgba(108, 108, 116, 0.72);
  --hairline: rgba(255, 255, 255, 0.11);
  --top-highlight: rgba(255, 255, 255, 0.16);
  --text: #f5f5f7;
  --text-secondary: #d1d1d6;
  --text-muted: #98989f;
  --accent: #0a84ff;
  --accent-soft: rgba(10, 132, 255, 0.2);
  --accent-ring: rgba(10, 132, 255, 0.4);
  --warn-bg: rgba(255, 159, 10, 0.16);
  --warn-border: rgba(255, 159, 10, 0.36);
  --warn-text: #ffd08a;
  --shadow-window: 0 0 0 0.5px rgba(255,255,255,0.14), 0 24px 54px -10px rgba(0,0,0,0.58);
  --shadow-card: 0 0 0 0.5px rgba(255,255,255,0.1), 0 8px 22px -6px rgba(0,0,0,0.38);
  --el-木: #32d74b; --el-火: #ff6961; --el-土: #ffb340; --el-金: #d1d1d6; --el-水: #5ac8fa;
  --mut-禄: #32d74b; --mut-权: #bf5af2; --mut-科: #64d2ff; --mut-忌: #ff6961;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  min-height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "PingFang SC", "Hiragino Sans GB", sans-serif;
  -webkit-font-smoothing: antialiased;
  color: var(--text);
  background: var(--desktop-bg);
  line-height: 1.5;
}
.viewport { max-width: 1320px; margin: 0 auto; padding: 20px 16px 36px; }
.window {
  position: relative;
  border-radius: 18px;
  background: var(--window-bg);
  backdrop-filter: blur(36px) saturate(165%);
  -webkit-backdrop-filter: blur(36px) saturate(165%);
  box-shadow: var(--shadow-window), inset 0 1px 0 0 var(--top-highlight);
  border: 0.5px solid var(--hairline);
  overflow: hidden;
}
.titlebar {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
  padding: 12px 18px; background: var(--sidebar-bg); border-bottom: 0.5px solid var(--hairline);
}
.titlebar-left { display: flex; align-items: center; gap: 14px; }
.traffic-lights { display: flex; gap: 8px; }
.tl { width: 12px; height: 12px; border-radius: 50%; display: inline-block; box-shadow: inset 0 0 0 0.5px rgba(0,0,0,0.18); }
.tl-red { background: #ff5f57; } .tl-yellow { background: #febc2e; } .tl-green { background: #28c840; }
.titlebar h1 { margin: 0; font-size: 16px; font-weight: 650; letter-spacing: -0.02em; }
.subtle { font-size: 12px; color: var(--text-muted); }
.segmented { display: inline-flex; background: var(--seg-bg); border-radius: 9px; padding: 2px; gap: 2px; }
.seg-btn {
  border: 0; background: transparent; color: var(--text-secondary); font-size: 12.5px; font-weight: 550;
  padding: 5px 11px; border-radius: 7px; cursor: pointer; transition: all 160ms ease;
}
.seg-btn[aria-selected="true"] { background: var(--seg-active); color: var(--text); box-shadow: 0 1px 3px rgba(0,0,0,0.12); }
.content { padding: 18px; display: flex; flex-direction: column; gap: 16px; }
.banner-note {
  background: var(--warn-bg); border: 0.5px solid var(--warn-border); color: var(--warn-text);
  border-radius: 12px; padding: 11px 14px; font-size: 12.5px;
}
.card {
  background: var(--card-bg); border-radius: 14px; border: 0.5px solid var(--hairline);
  box-shadow: var(--shadow-card), inset 0 1px 0 var(--top-highlight); padding: 15px 16px;
}
.card-title { margin: 0 0 10px; font-size: 14px; font-weight: 650; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.pillars-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.p-box {
  background: var(--card-strong); border: 0.5px solid var(--hairline); border-radius: 10px; padding: 9px 10px;
  display: flex; flex-direction: column; gap: 4px;
}
.p-gz { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
.tag {
  display: inline-flex; align-items: center; gap: 4px; padding: 2px 7px; border-radius: 6px;
  font-size: 11.5px; font-weight: 550; border: 0.5px solid var(--hairline); background: var(--seg-bg); color: var(--text-secondary);
}
.tag-accent { background: var(--accent-soft); color: var(--accent); border-color: transparent; }
.tag-warn { background: var(--warn-bg); color: var(--warn-text); border-color: var(--warn-border); }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.mut-badge { display: inline-block; font-size: 10.5px; font-weight: 700; padding: 1px 6px; border-radius: 5px; color: #fff; }
.mut-禄 { background: var(--mut-禄); } .mut-权 { background: var(--mut-权); }
.mut-科 { background: var(--mut-科); } .mut-忌 { background: var(--mut-忌); }
.fly-row {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  background: var(--card-strong); border: 0.5px solid var(--hairline); border-radius: 9px; padding: 7px 10px; font-size: 12.5px;
}
.data-table { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }
.data-table th, .data-table td { text-align: left; padding: 7px 8px; border-bottom: 0.5px solid var(--hairline); vertical-align: top; }
.data-table th { color: var(--text-muted); font-weight: 600; font-size: 11.5px; }
.data-table tbody tr:nth-child(even) { background: rgba(128,128,128,0.035); }
.el-木 { color: var(--el-木); } .el-火 { color: var(--el-火); } .el-土 { color: var(--el-土); } .el-金 { color: var(--el-金); } .el-水 { color: var(--el-水); }
.footer {
  padding: 12px 18px; border-top: 0.5px solid var(--hairline); background: var(--sidebar-bg);
  font-size: 11.5px; color: var(--text-muted); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
}
@media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
@media (max-width: 620px) { .traffic-lights { display: none; } .pillars-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
`;

const PAIR_JS = `
(function () {
  var raw = document.getElementById("whoami-pair-data");
  if (!raw) return;
  var D = JSON.parse(raw.textContent || "{}");
  var STEM_EL = { "甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水" };
  var BRANCH_EL = { "子":"水","丑":"土","寅":"木","卯":"木","辰":"土","巳":"火","午":"火","未":"土","申":"金","酉":"金","戌":"土","亥":"水" };
  var POS = { year:"年柱", month:"月柱", day:"日柱", hour:"时柱" };
  var state = {
    theme: window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light",
    yearIdx: 0
  };
  document.documentElement.setAttribute("data-theme", state.theme);

  function el(tag, attrs, children) {
    var n = document.createElement(tag);
    if (attrs) {
      for (var k in attrs) {
        if (!Object.prototype.hasOwnProperty.call(attrs, k)) continue;
        var v = attrs[k];
        if (v === undefined || v === null || v === false) continue;
        if (k === "class") n.className = v;
        else if (k === "style" && typeof v === "object") { for (var sk in v) n.style[sk] = v[sk]; }
        else if (k.slice(0, 2) === "on" && typeof v === "function") n.addEventListener(k.slice(2).toLowerCase(), v);
        else n.setAttribute(k, String(v));
      }
    }
    if (children !== undefined && children !== null) {
      var list = Array.isArray(children) ? children : [children];
      for (var i = 0; i < list.length; i++) {
        var c = list[i];
        if (c === undefined || c === null || c === false) continue;
        if (typeof c === "string" || typeof c === "number") n.appendChild(document.createTextNode(String(c)));
        else n.appendChild(c);
      }
    }
    return n;
  }
  function tag(t, cls) { return el("span", { class: "tag" + (cls ? " " + cls : "") }, t); }

  function sidePillarsCard(sideMeta, pillars) {
    return el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, sideMeta.label + "（" + (sideMeta.gender === "male" ? "男" : "女") + " · " + sideMeta.date + "）"),
        el("span", { class: "subtle" }, sideMeta.place)
      ]),
      el("div", { class: "pillars-4" }, pillars.map(function (p) {
        var s = p.value.charAt(0), b = p.value.charAt(1);
        return el("div", { class: "p-box" }, [
          el("div", { style: { display: "flex", justifyContent: "space-between", fontSize: "11px", color: "var(--text-muted)" } }, [
            el("span", {}, POS[p.position] || p.position),
            el("span", {}, p.tenGod)
          ]),
          el("div", { class: "p-gz" }, [
            el("span", { class: "el-" + (STEM_EL[s] || "") }, s),
            el("span", { class: "el-" + (BRANCH_EL[b] || "") }, b)
          ]),
          el("div", { class: "subtle", style: { fontSize: "11px" } }, p.nayin || "")
        ]);
      }))
    ]);
  }

  function flyListCard(title, rows, toLabel) {
    return el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [el("span", {}, title), el("span", { class: "subtle" }, D.ziweiSchool.label)]),
      el("div", { style: { display: "flex", flexDirection: "column", gap: "6px" } }, rows.map(function (r) {
        return el("div", { class: "fly-row" }, [
          el("span", {}, [
            el("span", { class: "mut-badge mut-" + r.mutagen, style: { marginRight: "6px" } }, "化" + r.mutagen),
            el("strong", {}, r.star || "缺")
          ]),
          el("span", { class: "subtle" }, "入" + toLabel + " · " + (r.toNatalPalace || r.status) + (r.toBranch ? "（" + r.toBranch + "）" : ""))
        ]);
      }))
    ]);
  }

  function render() {
    var root = document.getElementById("app");
    if (!root) return;
    root.textContent = "";
    var la = D.a.label, lb = D.b.label;
    var dm = D.baziCross.dayMasterPair;

    var titlebar = el("header", { class: "titlebar" }, [
      el("div", { class: "titlebar-left" }, [
        el("div", { class: "traffic-lights", "aria-hidden": "true" }, [
          el("span", { class: "tl tl-red" }), el("span", { class: "tl tl-yellow" }), el("span", { class: "tl tl-green" })
        ]),
        el("div", {}, [
          el("h1", {}, "whoami 双人结构对照 · " + la + " × " + lb),
          el("div", { class: "subtle" }, "紫微流派：" + D.ziweiSchool.label + " · 同步年份：" + (D.years || []).join(",") + " · 零打分纯结构线索")
        ])
      ]),
      el("div", { class: "segmented", role: "tablist", "aria-label": "外观主题" }, [
        el("button", { type: "button", class: "seg-btn", "aria-selected": String(state.theme === "light"), onClick: function () { state.theme = "light"; document.documentElement.setAttribute("data-theme", "light"); render(); } }, "浅色"),
        el("button", { type: "button", class: "seg-btn", "aria-selected": String(state.theme === "dark"), onClick: function () { state.theme = "dark"; document.documentElement.setAttribute("data-theme", "dark"); render(); } }, "深色")
      ])
    ]);

    var content = el("main", { class: "content" }, [
      el("div", { class: "banner-note" }, [
        el("strong", {}, "边界提示（judgment=unresolved）："),
        "双人对照仅展示确定性干支互动、神煞互落、紫微四化互飞与同年运限节点，不提供合婚分数、缘分百分比或宿命结论。"
      ]),
      el("div", { class: "grid-2" }, [
        sidePillarsCard(D.a, D.pillars.a),
        sidePillarsCard(D.b, D.pillars.b)
      ]),
      el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [
          el("span", {}, "八字双盘日主互映与跨柱关系"),
          el("span", { class: "subtle" }, "高亮标出日柱—日柱互动")
        ]),
        el("div", { class: "chip-row", style: { marginBottom: "10px" } }, [
          tag(lb + "看" + la + "(" + dm.stemA + ")：" + dm.aSeenByB, "tag-accent"),
          tag(la + "看" + lb + "(" + dm.stemB + ")：" + dm.bSeenByA, "tag-accent"),
          dm.stemCombineElement ? tag("双日主天干五合·候选化" + dm.stemCombineElement, "tag-warn") : null,
          dm.stemClash ? tag("双日主天干四冲", "tag-warn") : null
        ]),
        el("div", { class: "grid-2" }, [
          el("div", {}, [
            el("div", { class: "subtle", style: { marginBottom: "6px" } }, "跨盘天干五合 / 四冲"),
            el("div", { class: "chip-row" }, D.baziCross.crossStemRelations.length
              ? D.baziCross.crossStemRelations.map(function (r) {
                  return tag(r.kind + " " + r.stems + "（" + la + (POS[r.posA] || r.posA) + "—" + lb + (POS[r.posB] || r.posB) + "）", r.isDayDay ? "tag-warn" : "");
                })
              : [el("span", { class: "subtle" }, "无")])
          ]),
          el("div", {}, [
            el("div", { class: "subtle", style: { marginBottom: "6px" } }, "跨盘地支合冲刑害破与伏反"),
            el("div", { class: "chip-row" }, (D.baziCross.crossBranchRelations.length || D.baziCross.crossPillarMirrors.length)
              ? D.baziCross.crossBranchRelations.map(function (r) {
                  return tag(r.kind + " " + r.branches + "（" + la + (POS[r.posA] || r.posA) + "—" + lb + (POS[r.posB] || r.posB) + "）", r.isDayDay ? "tag-warn" : "");
                }).concat(D.baziCross.crossPillarMirrors.map(function (m) {
                  return tag(m.kind + " " + m.pillarA + "/" + m.pillarB + "（" + la + (POS[m.posA] || m.posA) + "—" + lb + (POS[m.posB] || m.posB) + "）", "tag-accent");
                }))
              : [el("span", { class: "subtle" }, "无")])
          ])
        ]),
        el("div", { style: { marginTop: "12px" } }, [
          el("div", { class: "subtle", style: { marginBottom: "6px" } }, "经典神煞互落（天乙贵人 / 禄神 / 驿马 / 桃花，仅作辅助背景）"),
          el("div", { class: "chip-row" },
            (D.baziCross.reciprocalStars.aStarsInB || []).map(function (s) {
              return tag(la + s.star + "[" + s.basis + "] → " + lb + s.hits.map(function (h) { return (POS[h.position] || h.position) + h.branch; }).join("/"));
            }).concat((D.baziCross.reciprocalStars.bStarsInA || []).map(function (s) {
              return tag(lb + s.star + "[" + s.basis + "] → " + la + s.hits.map(function (h) { return (POS[h.position] || h.position) + h.branch; }).join("/"), "tag-accent");
            }))
          )
        ])
      ]),
      el("div", { class: "grid-2" }, [
        flyListCard(la + "生年四化 → 入" + lb + "十二宫", D.ziweiCross.originCrossFlying.aOriginIntoB, lb),
        flyListCard(lb + "生年四化 → 入" + la + "十二宫", D.ziweiCross.originCrossFlying.bOriginIntoA, la),
        flyListCard(la + "命宫宫干飞化 → 入" + lb + "十二宫", D.ziweiCross.lifeStemCrossFlying.aLifeIntoB, lb),
        flyListCard(lb + "命宫宫干飞化 → 入" + la + "十二宫", D.ziweiCross.lifeStemCrossFlying.bLifeIntoA, la)
      ]),
      el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "紫微六大核心主题宫并排对照"), el("span", { class: "subtle" }, "本命星曜与空宫一目了然")]),
        el("table", { class: "data-table" }, [
          el("thead", {}, el("tr", {}, [el("th", {}, "主题宫"), el("th", {}, la), el("th", {}, lb)])),
          el("tbody", {}, D.ziweiCross.palaceComparison.map(function (row) {
            var fmt = function (s) {
              if (!s) return "—";
              return s.stem + s.branch + " · " + (s.majorStars.length ? s.majorStars.join(" / ") : "空宫") + (s.minorStars.length ? "（辅：" + s.minorStars.join("、") + "）" : "");
            };
            return el("tr", {}, [el("td", { style: { fontWeight: "650" } }, row.palace), el("td", {}, fmt(row.a)), el("td", {}, fmt(row.b))]);
          }))
        ])
      ]),
      el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "同流年双人运限同步对照"), el("span", { class: "subtle" }, "八字立春年界 · 紫微农历年界")]),
        el("table", { class: "data-table" }, [
          el("thead", {}, el("tr", {}, [
            el("th", {}, "年份"),
            el("th", {}, la + "八字"),
            el("th", {}, lb + "八字"),
            el("th", {}, la + "紫微流年（命/夫/官）"),
            el("th", {}, lb + "紫微流年（命/夫/官）")
          ])),
          el("tbody", {}, D.baziCross.sharedYearly.map(function (yr, idx) {
            var zw = D.ziweiCross.sharedYearly[idx];
            var fmtD = function (ds) { return ds.map(function (d) { return "第" + d.index + "运" + d.pillar; }).join("/") || "—"; };
            var fmtZ = function (s) { return s ? (s.topics["命宫"] || "—") + " / " + (s.topics["夫妻"] || "—") + " / " + (s.topics["官禄"] || "—") : "—"; };
            return el("tr", {}, [
              el("td", { style: { fontWeight: "650" } }, yr.year + " " + yr.pillar),
              el("td", {}, fmtD(yr.a.decades) + " · " + yr.a.stemTenGod + "（" + yr.a.dayMasterStage + "）"),
              el("td", {}, fmtD(yr.b.decades) + " · " + yr.b.stemTenGod + "（" + yr.b.dayMasterStage + "）"),
              el("td", {}, fmtZ(zw && zw.a)),
              el("td", {}, fmtZ(zw && zw.b))
            ]);
          }))
        ])
      ])
    ]);

    var footer = el("footer", { class: "footer" }, [
      el("span", {}, "边界声明：离线确定性双盘结构对照，无合婚打分或宿命保证；零外链请求。"),
      el("span", {}, la + " " + String(D.evidenceBinding.aEvidenceId).slice(0, 10) + " · " + lb + " " + String(D.evidenceBinding.bEvidenceId).slice(0, 10))
    ]);
    root.appendChild(el("div", { class: "window" }, [titlebar, content, footer]));
  }
  render();
})();
`;

export function renderPairHtml(result: PairResult): string {
  if (result.status !== "paired")
    throw new InputError("PAIR_NOT_READY", `双人对照状态为 ${result.status}，无法渲染 HTML`);
  const title = `whoami 双人结构对照 · ${result.a.label} × ${result.b.label}`;
  return [
    "<!DOCTYPE html>",
    '<html lang="zh-CN">',
    "<head>",
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; img-src data:;">',
    `<title>${escapeHtml(title)}</title>`,
    `<style>${PAIR_CSS}</style>`,
    "</head>",
    "<body>",
    '<div class="viewport">',
    '<div id="app"></div>',
    "<noscript>",
    `<div class="window"><div class="content"><div class="banner-note"><strong>${escapeHtml(title)}</strong>：需要启用浏览器 JavaScript 以展示交互式双人结构对照视图。</div></div></div>`,
    "</noscript>",
    "</div>",
    `<script type="application/json" id="whoami-pair-data">${safeJsonForHtml(result)}</script>`,
    `<script>${PAIR_JS}</script>`,
    "</body>",
    "</html>",
    "",
  ].join("\n");
}
