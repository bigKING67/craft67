import { InputError } from "./input.js";
import type { PairResult } from "./pair.js";
import {
  escapeHtml,
  OFFLINE_CSP,
  safeJsonForHtml,
  SHARED_BASE_CSS,
} from "./render-html-shared.js";

const PAIR_CSS = `${SHARED_BASE_CSS}
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.pillars-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.p-box {
  background: var(--card-strong);
  border: 0.5px solid var(--hairline);
  border-radius: 10px;
  padding: 9px 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.p-gz { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
.fly-row-btn {
  width: 100%;
  text-align: left;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  background: var(--card-strong);
  color: var(--text);
  border: 0.5px solid var(--hairline);
  border-radius: 9px;
  padding: 7px 10px;
  font-size: 12.5px;
  cursor: pointer;
  transition: border-color 160ms ease, background 160ms ease, transform 120ms ease;
}
.fly-row-btn:hover { border-color: var(--accent); background: var(--accent-soft); }
.fly-row-btn:active { transform: scale(0.985); }
.fly-row-btn.is-active {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-ring);
  background: var(--accent-soft);
}
.palace-ring {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 5px;
  margin-bottom: 10px;
}
.ring-pill {
  font-size: 11.5px;
  padding: 4px 6px;
  border-radius: 7px;
  border: 0.5px solid var(--hairline);
  background: var(--card-strong);
  color: var(--text-secondary);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 4px;
}
.ring-pill.is-hit {
  border-color: var(--accent);
  background: var(--accent-soft);
  color: var(--text);
  font-weight: 650;
}
.data-table tbody tr.is-hit-row {
  background: var(--accent-soft) !important;
  box-shadow: inset 3px 0 0 var(--accent);
}
.zw-head-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
}
@media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
@media (max-width: 680px) {
  .traffic-lights { display: none; }
  .pillars-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .palace-ring { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media print {
  .grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8pt !important; }
  .pillars-4 { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; gap: 5pt !important; }
  .p-box {
    border: 0.5pt solid #d6d0c6 !important;
    border-top: 1.4pt solid #1c1917 !important;
    border-radius: 2.5pt !important;
    padding: 5.5pt 6.5pt !important;
    background: #fcfbf8 !important;
    break-inside: avoid;
  }
  .p-gz { font-family: var(--font-serif) !important; font-size: 17pt !important; letter-spacing: 0.03em !important; }
  .fly-row-btn {
    border: 0.45pt solid #ddd7cd !important;
    border-radius: 2.5pt !important;
    padding: 3.5pt 6.5pt !important;
    font-size: 7.9pt !important;
    background: #fcfbf8 !important;
    break-inside: avoid;
  }
  .palace-ring { display: none !important; }
  .zw-head-bar { display: none !important; }
  .pair-card-block { break-inside: avoid; }
  .pair-relations-card .tag { font-size: 7.2pt !important; padding: 1pt 4pt !important; }
  .pair-relations-card .chip-row { gap: 3.5pt !important; }
  .pair-table-tight th, .pair-table-tight td { padding: 3.5pt 5pt !important; font-size: 7.8pt !important; }
}
`;

const PAIR_JS = `
(function () {
  var raw = document.getElementById("whoami-pair-data");
  if (!raw) return;
  var D = JSON.parse(raw.textContent || "{}");
  var STEM_EL = { "甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水" };
  var BRANCH_EL = { "子":"水","丑":"土","寅":"木","卯":"木","辰":"土","巳":"火","午":"火","未":"土","申":"金","酉":"金","戌":"土","亥":"水" };
  var POS = { year:"年柱", month:"月柱", day:"日柱", hour:"时柱" };
  var ALL_PALACES = ["命宫","兄弟","夫妻","子女","财帛","疾厄","迁移","仆役","官禄","田宅","福德","父母"];
  var SCHOOLS_ORDER = ["iztro", "zhongzhou", "beipai", "quanshu"];

  var state = {
    theme: window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light",
    school: (D.ziweiSchool && D.ziweiSchool.id) || "iztro",
    highlightedPalace: null,
    highlightedSide: null
  };
  document.documentElement.setAttribute("data-theme", state.theme);

  function el(tagName, attrs, children) {
    var n = document.createElement(tagName);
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
  function segmented(items, activeVal, onChange, ariaLabel) {
    return el("div", { class: "segmented", role: "tablist", "aria-label": ariaLabel || "" }, items.map(function (it) {
      return el("button", {
        type: "button",
        class: "seg-btn",
        role: "tab",
        "aria-selected": String(it.value === activeVal),
        onClick: function () { onChange(it.value); }
      }, it.label);
    }));
  }

  function sidePillarsCard(sideMeta, pillars) {
    return el("div", { class: "card pair-card-block" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, sideMeta.label + "（" + (sideMeta.gender === "male" ? "男" : "女") + " · " + sideMeta.date + "）"),
        el("span", { class: "subtle" }, sideMeta.place || "")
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

  function activeSchoolData() {
    var map = D.ziweiCross && D.ziweiCross.bySchool;
    if (map && map[state.school]) return map[state.school];
    return {
      id: (D.ziweiSchool && D.ziweiSchool.id) || "iztro",
      label: (D.ziweiSchool && D.ziweiSchool.label) || "iztro 默认",
      shortLabel: "当前",
      originCrossFlying: D.ziweiCross.originCrossFlying,
      lifeStemCrossFlying: D.ziweiCross.lifeStemCrossFlying
    };
  }

  function flyListCard(title, rows, toLabel, toSideKey, schoolLabel) {
    return el("div", { class: "card pair-card-block" }, [
      el("div", { class: "card-title" }, [el("span", {}, title), el("span", { class: "subtle" }, schoolLabel)]),
      el("div", { style: { display: "flex", flexDirection: "column", gap: "6px" } }, rows.map(function (r) {
        var isActive = state.highlightedPalace === r.toNatalPalace && state.highlightedSide === toSideKey;
        return el("button", {
          type: "button",
          class: "fly-row-btn" + (isActive ? " is-active" : ""),
          onClick: function () {
            if (isActive) { state.highlightedPalace = null; state.highlightedSide = null; }
            else { state.highlightedPalace = r.toNatalPalace; state.highlightedSide = toSideKey; }
            render();
          }
        }, [
          el("span", {}, [
            el("span", { class: "mut-badge mut-" + r.mutagen, style: { marginLeft: "0", marginRight: "6px" } }, "化" + r.mutagen),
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
    var sa = la.length <= 2 ? la : la.slice(0, 2);
    var sb = lb.length <= 2 ? lb : lb.slice(0, 2);
    if (sa === sb) { sa = "甲"; sb = "乙"; }
    var dm = D.baziCross.dayMasterPair;
    var schoolData = activeSchoolData();
    var schoolMap = (D.ziweiCross && D.ziweiCross.bySchool) || null;
    var schoolItems = schoolMap
      ? SCHOOLS_ORDER.filter(function (id) { return !!schoolMap[id]; }).map(function (id) {
          return { value: id, label: schoolMap[id].shortLabel };
        })
      : [];

    var titlebar = el("header", { class: "titlebar" }, [
      el("div", { class: "titlebar-left" }, [
        el("div", { class: "traffic-lights", "aria-hidden": "true" }, [
          el("span", { class: "tl tl-red" }, "×"),
          el("span", { class: "tl tl-yellow" }, "−"),
          el("span", { class: "tl tl-green" }, "+")
        ]),
        el("div", { class: "title-meta" }, [
          el("h1", {}, "whoami 双人结构对照 · " + la + " × " + lb),
          el("div", { class: "title-sub" }, "紫微流派：" + schoolData.label + " · 同步年份：" + (D.years || []).join(",") + " · 零打分纯结构线索")
        ])
      ]),
      el("div", { class: "titlebar-controls" }, [
        segmented([{ value: "light", label: "浅色" }, { value: "dark", label: "深色" }], state.theme, function (t) {
          state.theme = t;
          document.documentElement.setAttribute("data-theme", t);
          render();
        }, "外观主题"),
        el("button", {
          type: "button",
          class: "action-btn",
          title: "打印或另存为出版级双盘对照 PDF",
          onClick: function () { window.print(); }
        }, "导出 PDF")
      ])
    ]);

    var masthead = el("section", { class: "print-masthead" }, [
      el("div", { class: "print-masthead-inner" }, [
        el("div", {}, [
          el("div", { class: "print-kicker" }, "WHOAMI SYNASTRY STRUCTURAL DOSSIER · 离线双人命盘结构档案"),
          el("h1", { class: "print-title" }, "双人命盘结构对照 · " + la + " × " + lb),
          el("div", { class: "print-meta-line" },
            la + "（" + (D.a.gender === "male" ? "男" : "女") + " · " + D.a.date + "）× " +
            lb + "（" + (D.b.gender === "male" ? "男" : "女") + " · " + D.b.date + "） · 紫微口径：" + schoolData.label + " · 同步年份：" + (D.years || []).join("、")
          )
        ]),
        el("div", { class: "print-seal", "aria-hidden": "true" }, ["双", "盘", "对", "照"].map(function (ch) { return el("span", {}, ch); }))
      ]),
      el("div", { class: "print-boundary-note" },
        "诚实边界声明（judgment=unresolved）：本档案仅呈递确定性双盘干支互动、经典神煞互落、紫微四化交叉飞入与同年运限节点，严禁给出合婚打分、缘分百分比或宿命吉凶裁定。"
      )
    ]);

    // 汇总当前流派下双盘落宫计数，用于十二宫落点条
    var hitMapA = {}, hitMapB = {};
    (schoolData.originCrossFlying.aOriginIntoB || []).concat(schoolData.lifeStemCrossFlying.aLifeIntoB || []).forEach(function (r) {
      if (r.toNatalPalace) {
        hitMapB[r.toNatalPalace] = hitMapB[r.toNatalPalace] || [];
        hitMapB[r.toNatalPalace].push(r.mutagen);
      }
    });
    (schoolData.originCrossFlying.bOriginIntoA || []).concat(schoolData.lifeStemCrossFlying.bLifeIntoA || []).forEach(function (r) {
      if (r.toNatalPalace) {
        hitMapA[r.toNatalPalace] = hitMapA[r.toNatalPalace] || [];
        hitMapA[r.toNatalPalace].push(r.mutagen);
      }
    });

    var content = el("main", { class: "content" }, [
      masthead,
      el("div", { class: "banner-warn print-hide" }, [
        el("strong", {}, "边界提示（judgment=unresolved）："),
        "双人对照仅展示确定性干支互动、神煞互落、紫微四化互飞与同年运限节点，不提供合婚分数、缘分百分比或宿命结论。"
      ]),
      el("div", { class: "print-chapter" }, [el("h2", {}, "壹 · 八字四柱与跨盘结构互动"), el("span", {}, "BAZI CROSS STRUCTURE")]),
      el("div", { class: "grid-2" }, [
        sidePillarsCard(D.a, D.pillars.a),
        sidePillarsCard(D.b, D.pillars.b)
      ]),
      el("div", { class: "card pair-relations-card" }, [
        el("div", { class: "card-title" }, [
          el("span", {}, "八字双盘日主互映与跨柱关系"),
          el("span", { class: "subtle" }, "高亮标出日柱—日柱互动")
        ]),
        el("div", { class: "chip-row", style: { marginBottom: "8px" } }, [
          tag(lb + "看" + la + "(" + dm.stemA + ")：" + dm.aSeenByB, "tag-accent"),
          tag(la + "看" + lb + "(" + dm.stemB + ")：" + dm.bSeenByA, "tag-accent"),
          dm.stemCombineElement ? tag("双日主天干五合·候选化" + dm.stemCombineElement, "tag-warn") : null,
          dm.stemClash ? tag("双日主天干四冲", "tag-warn") : null
        ]),
        el("div", { class: "grid-2" }, [
          el("div", {}, [
            el("div", { class: "subtle", style: { marginBottom: "5px" } }, "跨盘天干五合 / 四冲"),
            el("div", { class: "chip-row" }, D.baziCross.crossStemRelations.length
              ? D.baziCross.crossStemRelations.map(function (r) {
                  return tag(r.kind + " " + r.stems + "（" + sa + (POS[r.posA] || r.posA).slice(0, 1) + "—" + sb + (POS[r.posB] || r.posB).slice(0, 1) + "）", r.isDayDay ? "tag-warn" : "");
                })
              : [el("span", { class: "subtle" }, "无")])
          ]),
          el("div", {}, [
            el("div", { class: "subtle", style: { marginBottom: "5px" } }, "跨盘地支合冲刑害破与伏反"),
            el("div", { class: "chip-row" }, (D.baziCross.crossBranchRelations.length || D.baziCross.crossPillarMirrors.length)
              ? D.baziCross.crossBranchRelations.map(function (r) {
                  return tag(r.kind + " " + r.branches + "（" + sa + (POS[r.posA] || r.posA).slice(0, 1) + "—" + sb + (POS[r.posB] || r.posB).slice(0, 1) + "）", r.isDayDay ? "tag-warn" : "");
                }).concat(D.baziCross.crossPillarMirrors.map(function (m) {
                  return tag(m.kind + " " + m.pillarA + "/" + m.pillarB + "（" + sa + (POS[m.posA] || m.posA).slice(0, 1) + "—" + sb + (POS[m.posB] || m.posB).slice(0, 1) + "）", "tag-accent");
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

      el("div", { class: "print-chapter print-page-break" }, [el("h2", {}, "贰 · 紫微双盘四化互飞与六宫对照"), el("span", {}, "ZIWEI CROSS FLYING & PALACES")]),
      el("div", { class: "zw-head-bar" }, [
        el("div", { class: "subtle" }, "点击任一互飞四化条目，可在下方六宫对照与十二宫落点条中高亮目标宫位："),
        schoolItems.length ? segmented(schoolItems, state.school, function (s) { state.school = s; render(); }, "紫微双盘四化流派切换") : null
      ]),
      (D.ziweiCross.schoolSensitive && D.ziweiCross.divergentStems && D.ziweiCross.divergentStems.length)
        ? el("div", { class: "banner-warn", style: { fontSize: "12px", padding: "8px 11px" } }, [
            el("strong", {}, "双盘四化流派敏感提示（当前：" + schoolData.label + "）："),
            D.ziweiCross.divergentStems.join("、") + " 落入流派分歧天干（戊/庚/壬），不同流派交叉飞化落宫存在差异。"
          ])
        : null,
      el("div", { class: "grid-2" }, [
        flyListCard(la + "生年四化 → 入" + lb + "十二宫", schoolData.originCrossFlying.aOriginIntoB, lb, "b", schoolData.label),
        flyListCard(lb + "生年四化 → 入" + la + "十二宫", schoolData.originCrossFlying.bOriginIntoA, la, "a", schoolData.label),
        flyListCard(la + "命宫干飞化 → 入" + lb + "十二宫", schoolData.lifeStemCrossFlying.aLifeIntoB, lb, "b", schoolData.label),
        flyListCard(lb + "命宫干飞化 → 入" + la + "十二宫", schoolData.lifeStemCrossFlying.bLifeIntoA, la, "a", schoolData.label)
      ]),
      el("div", { class: "card pair-card-block" }, [
        el("div", { class: "card-title" }, [
          el("span", {}, "紫微六大核心主题宫并排对照"),
          el("span", { class: "subtle" }, state.highlightedPalace ? ("已高亮：" + (state.highlightedSide === "a" ? la : lb) + "·" + state.highlightedPalace) : "本命星曜与空宫一目了然")
        ]),
        el("div", { class: "subtle print-hide", style: { marginBottom: "5px" } }, "对方生年+命宫干飞入 " + la + " 十二宫落点分布："),
        el("div", { class: "palace-ring" }, ALL_PALACES.map(function (pName) {
          var hits = hitMapA[pName] || [];
          var isHit = state.highlightedSide === "a" && state.highlightedPalace === pName;
          return el("div", { class: "ring-pill" + (isHit ? " is-hit" : "") }, [
            el("span", {}, pName),
            el("span", {}, hits.map(function (m) { return el("span", { class: "mut-badge mut-" + m, style: { marginLeft: "2px" } }, m); }))
          ]);
        })),
        el("div", { class: "subtle print-hide", style: { marginBottom: "5px" } }, "对方生年+命宫干飞入 " + lb + " 十二宫落点分布："),
        el("div", { class: "palace-ring" }, ALL_PALACES.map(function (pName) {
          var hits = hitMapB[pName] || [];
          var isHit = state.highlightedSide === "b" && state.highlightedPalace === pName;
          return el("div", { class: "ring-pill" + (isHit ? " is-hit" : "") }, [
            el("span", {}, pName),
            el("span", {}, hits.map(function (m) { return el("span", { class: "mut-badge mut-" + m, style: { marginLeft: "2px" } }, m); }))
          ]);
        })),
        el("table", { class: "data-table pair-table-tight" }, [
          el("thead", {}, el("tr", {}, [el("th", {}, "主题宫"), el("th", {}, la), el("th", {}, lb)])),
          el("tbody", {}, D.ziweiCross.palaceComparison.map(function (row) {
            var fmt = function (s) {
              if (!s) return "—";
              return s.stem + s.branch + " · " + (s.majorStars.length ? s.majorStars.join(" / ") : "空宫") + (s.minorStars.length ? "（辅：" + s.minorStars.join("、") + "）" : "");
            };
            var isHitRow = state.highlightedPalace === row.palace;
            return el("tr", { class: isHitRow ? "is-hit-row" : "" }, [
              el("td", { style: { fontWeight: "650" } }, row.palace),
              el("td", {}, fmt(row.a)),
              el("td", {}, fmt(row.b))
            ]);
          }))
        ])
      ]),

      el("div", { class: "print-chapter" }, [el("h2", {}, "叁 · 同流年双人运限同步对照"), el("span", {}, "SHARED YEARLY TIMING")]),
      el("div", { class: "card pair-card-block" }, [
        el("div", { class: "card-title" }, [el("span", {}, "同流年双人运限同步对照"), el("span", { class: "subtle" }, "八字立春年界 · 紫微农历年界")]),
        el("table", { class: "data-table pair-table-tight" }, [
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
              el("td", { style: { fontWeight: "650", whiteSpace: "nowrap" } }, yr.year + " " + yr.pillar),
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
      el("span", { style: { fontVariantNumeric: "tabular-nums" } }, la + " " + String(D.evidenceBinding.aEvidenceId).slice(0, 10) + " · " + lb + " " + String(D.evidenceBinding.bEvidenceId).slice(0, 10) + " · " + D.evidenceBinding.schema)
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
    `<meta http-equiv="Content-Security-Policy" content="${OFFLINE_CSP}">`,
    `<title>${escapeHtml(title)}</title>`,
    `<style>${PAIR_CSS}</style>`,
    "</head>",
    "<body>",
    '<div class="viewport">',
    '<div id="app"></div>',
    "<noscript>",
    `<div class="window"><div class="content"><div class="banner-warn"><strong>${escapeHtml(title)}</strong>：需要启用浏览器 JavaScript 以展示交互式双人结构对照视图。</div></div></div>`,
    "</noscript>",
    "</div>",
    `<script type="application/json" id="whoami-pair-data">${safeJsonForHtml(result)}</script>`,
    `<script>${PAIR_JS}</script>`,
    "</body>",
    "</html>",
    "",
  ].join("\n");
}
