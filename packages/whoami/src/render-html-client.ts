/** 单盘检视器客户端交互脚本（零依赖、零外部请求、严格 CSP 兼容）。 */
export const SINGLE_CHART_CLIENT_JS = `
(function () {
  var rawEl = document.getElementById("whoami-data");
  if (!rawEl) return;
  var DATA = JSON.parse(rawEl.textContent || "{}");
  var STEM_EL = { "甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水" };
  var BRANCH_EL = { "子":"水","丑":"土","寅":"木","卯":"木","辰":"土","巳":"火","午":"火","未":"土","申":"金","酉":"金","戌":"土","亥":"水" };
  var POS_LABEL = { year:"年柱", month:"月柱", day:"日柱", hour:"时柱" };
  var BRANCH_GRID = {
    "巳":[1,1],"午":[2,1],"未":[3,1],"申":[4,1],
    "辰":[1,2],"酉":[4,2],
    "卯":[1,3],"戌":[4,3],
    "寅":[1,4],"丑":[2,4],"子":[3,4],"亥":[4,4]
  };
  var MUTAGENS = ["禄","权","科","忌"];
  var STATUS_LABEL = { conditional: "条件性判断", unresolved: "未决", "not-applicable": "常规说明" };
  var CONF_LABEL = { low: "较低", medium: "中等", high: "较高" };
  var REL_LABEL = { supports: "同向支持", complements: "互补", conflicts: "存在分歧", insufficient: "证据不足" };
  var DIR_LABEL = { forward: "顺行", backward: "逆行" };
  var TIME_MODE_LABEL = { "true-solar": "真太阳时", civil: "法定时间" };
  var DECADE_STATUS_LABEL = {
    single: "单一大运",
    "pre-start": "起运前",
    transition: "年内换运",
    "switches-within-year": "年内换运",
    "post-last": "末步大运之后",
    "uncertain-transition": "起运范围跨年界（多分支）",
    "uncertain-pre-or-first": "起运边界不确定",
    "uncertain-boundary": "大运边界不确定"
  };
  var WEALTH_STATUS_LABEL = { "candidate-only": "仅满足候选入口（未定成格）", "outside-scope": "本模块入口未满足" };
  var EXT_STATUS_LABEL = { "entry-observed": "已见入口（未定成格）", blocked: "已见排除阻断", "not-observed": "未观察到" };

  function fmtPosToken(tok) {
    if (POS_LABEL[tok]) return POS_LABEL[tok];
    if (tok === "yearly") return "流年";
    if (tok.indexOf("decade-") === 0) return "第" + tok.slice(7) + "运";
    return tok;
  }

  function fmtUncertaintyRange(earliest, latest) {
    var e = String(earliest || "");
    var l = String(latest || "");
    if (e.slice(0, 10) && e.slice(0, 10) === l.slice(0, 10)) {
      return e.slice(0, 16).replace("T", " ") + " 至 " + l.slice(0, 16).replace("T", " ");
    }
    return e.slice(0, 10) + " 至 " + l.slice(0, 10);
  }

  function defaultDecadeIndexFor(cand) {
    if (!cand || !cand.bazi || !cand.bazi.cycles) return 0;
    var decades = cand.bazi.cycles.decades || [];
    var years = cand.bazi.cycles.yearly || [];
    if (years.length && years[0].decades && years[0].decades.length) {
      var targetIdx = years[0].decades[0].index;
      var found = decades.findIndex(function (d) { return d.index === targetIdx; });
      if (found >= 0) return found;
    }
    return 0;
  }

  var state = {
    theme: window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light",
    candidateIdx: 0,
    view: DATA.report ? "report" : (DATA.meta.mode === "bazi" ? "bazi" : DATA.meta.mode === "ziwei" ? "ziwei" : "overview"),
    baziYearIdx: 0,
    baziDecadeIdx: defaultDecadeIndexFor((DATA.candidates || [])[0]),
    ziweiLayer: "origin",
    ziweiSchool: (DATA.meta && DATA.meta.defaultZiweiSchool) || "iztro",
    showFlyLines: true,
    selectedPalaceIdx: null
  };

  var SVG_NS = ["http", "://www.w3.org/2000/svg"].join("");
  var MUT_COLOR = { "禄": "var(--mut-lu)", "权": "var(--mut-quan)", "科": "var(--mut-ke)", "忌": "var(--mut-ji)" };
  function svgEl(tagName, attrs) {
    var node = document.createElementNS(SVG_NS, tagName);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== undefined && attrs[k] !== null) {
          node.setAttribute(k, String(attrs[k]));
        }
      }
    }
    return node;
  }
  function schoolObj(id) {
    var list = (DATA.meta && DATA.meta.ziweiSchools) || [];
    return list.find(function (s) { return s.id === id; }) || list[0] || null;
  }
  function schoolMutagens(schoolId, stem) {
    var s = schoolObj(schoolId);
    return (s && s.table && s.table[stem]) || null;
  }
  function locateStarInZiwei(z, starName) {
    for (var i = 0; i < z.palaces.length; i++) {
      var p = z.palaces[i];
      var all = (p.majorStars || []).concat(p.minorStars || [], p.adjectiveStars || []);
      if (all.some(function (st) { return st.name === starName; })) return p;
    }
    return null;
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
  }
  applyTheme();

  function el(tagName, attrs, children) {
    var node = document.createElement(tagName);
    if (attrs) {
      for (var k in attrs) {
        if (!Object.prototype.hasOwnProperty.call(attrs, k)) continue;
        var v = attrs[k];
        if (v === undefined || v === null || v === false) continue;
        if (k === "class") node.className = v;
        else if (k === "style" && typeof v === "object") {
          for (var sk in v) node.style[sk] = v[sk];
        } else if (k.slice(0, 2) === "on" && typeof v === "function") {
          node.addEventListener(k.slice(2).toLowerCase(), v);
        } else {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (children !== undefined && children !== null) {
      var list = Array.isArray(children) ? children : [children];
      for (var i = 0; i < list.length; i++) {
        var c = list[i];
        if (c === undefined || c === null || c === false) continue;
        if (typeof c === "string" || typeof c === "number") node.appendChild(document.createTextNode(String(c)));
        else node.appendChild(c);
      }
    }
    return node;
  }

  function tag(text, cls) {
    return el("span", { class: "tag" + (cls ? " " + cls : "") }, text);
  }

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

  function summarizeRelCounts(rels) {
    var counts = { clash: 0, combine: 0, harm: 0, mirror: 0 };
    (rels || []).forEach(function (r) {
      var k = String(r.kind || "");
      if (k.indexOf("冲") >= 0) counts.clash += 1;
      else if (k.indexOf("合") >= 0 || k.indexOf("会") >= 0) counts.combine += 1;
      else if (k.indexOf("伏") >= 0 || k.indexOf("反") >= 0) counts.mirror += 1;
      else if (k.indexOf("刑") >= 0 || k.indexOf("害") >= 0 || k.indexOf("破") >= 0) counts.harm += 1;
    });
    return counts;
  }

  function buildBaziPanel(cand) {
    var b = cand.bazi;
    if (!b) return el("div", { class: "card" }, "当前模式不包含八字命盘。");
    var frag = el("div", { style: { display: "flex", flexDirection: "column", gap: "14px" } });

    // 四柱 Bento
    var pillarGrid = el("div", { class: "bento-4" }, b.pillars.map(function (p) {
      var s = p.value.charAt(0), br = p.value.charAt(1);
      var sEl = STEM_EL[s] || "", bEl = BRANCH_EL[br] || "";
      var hiddenRow = el("div", { class: "chip-row" }, (p.hiddenStems || []).map(function (h) {
        return tag(h.stem + "·" + h.tenGod, "bg-" + (STEM_EL[h.stem] || ""));
      }));
      var badges = [
        p.nayin ? tag(p.nayin) : null,
        p.dayMasterStage ? tag("日主" + p.dayMasterStage) : null,
        p.selfSitStage ? tag("自坐" + p.selfSitStage) : null,
        p.inDayXunKong ? tag("日空", "tag-warn") : null,
        p.inYearXunKong ? tag("年空", "tag-warn") : null
      ];
      return el("div", { class: "pillar-card" }, [
        el("div", { class: "pillar-head" }, [
          el("span", {}, POS_LABEL[p.position] || p.position),
          tag(p.tenGod || "日主", p.position === "day" ? "tag-accent" : "")
        ]),
        el("div", { class: "pillar-gz" }, [
          el("span", { class: "el-" + sEl }, s),
          el("span", { class: "el-" + bEl }, br)
        ]),
        hiddenRow,
        el("div", { class: "chip-row" }, badges)
      ]);
    }));
    frag.appendChild(el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "四柱干支与纳音长生"),
        el("span", { class: "subtle" }, "日主 " + b.dayMaster + "（" + (STEM_EL[b.dayMaster] || "") + "） · " + (b.xunkong ? "日空 " + b.xunkong.dayBranches.join("") + " / 年空 " + b.xunkong.yearBranches.join("") : ""))
      ]),
      pillarGrid
    ]));

    // 季节、通根、干支关系与格局调候
    var leftCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "月令季节、通根与干支关系"),
        el("span", { class: "subtle" }, "仅展示确定性事实")
      ]),
      b.seasonContext ? el("div", { style: { marginBottom: "10px" } }, [
        el("div", { style: { fontSize: "13px", marginBottom: "6px" } },
          b.seasonContext.monthBranch + "月（" + b.seasonContext.season + "）：" + b.seasonContext.climateAxis + " · 日主" + b.seasonContext.dayMasterSeasonState
        ),
        el("div", { class: "chip-row" }, Object.keys(b.seasonContext.elementSeasonStates || {}).map(function (k) {
          return tag(k + "：" + b.seasonContext.elementSeasonStates[k], "bg-" + k);
        }))
      ]) : null,
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "日主通根"),
        el("div", { class: "kv-v" }, (b.roots && b.roots.length)
          ? b.roots.map(function (r) {
              var cl = r.clashSources && r.clashSources.length ? "（受冲：" + r.clashSources.map(function (x) { return (POS_LABEL[x.position] || x.position) + x.branch; }).join("/") + "）" : "";
              return (POS_LABEL[r.position] || r.position) + r.branch + "藏" + r.hiddenStem + "(" + r.tenGod + ")" + cl;
            }).join("；")
          : "四柱藏干未见同五行显根"),
        el("div", { class: "kv-k" }, "天干关系"),
        el("div", { class: "kv-v" }, (b.stemRelations && b.stemRelations.length)
          ? b.stemRelations.map(function (r) {
              return r.kind + "：" + r.stems + "（" + r.positions.map(function (p) { return POS_LABEL[p] || p; }).join("-") + (r.adjacent ? "·相邻" : "·隔位") + (r.transformElement ? "·合化候选" + r.transformElement : "") + "）";
            }).join("；")
          : "无显式天干五合/四冲"),
        el("div", { class: "kv-k" }, "地支关系"),
        el("div", { class: "kv-v" }, (b.natalRelations && b.natalRelations.length)
          ? b.natalRelations.map(function (r) {
              return r.kind + "(" + r.branches + "@" + r.positions.map(function (p) { return POS_LABEL[p] || p; }).join("-") + ")";
            }).join("；")
          : "无显式地支合冲刑害"),
        el("div", { class: "kv-k" }, "经典神煞"),
        el("div", { class: "kv-v" }, el("div", { class: "chip-row" }, (b.classicalStars && b.classicalStars.length)
          ? b.classicalStars.map(function (s) {
              return tag(s.name + "[" + s.basis + "]：" + s.hitPositions.map(function (h) { return (POS_LABEL[h.position] || h.position) + h.branch; }).join("/"));
            })
          : [el("span", { class: "subtle" }, "无命中")]))
      ])
    ]);

    var rightCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "格局、论财与调候索引"),
        el("span", { class: "subtle" }, "仅列候选，不自动裁定成立")
      ]),
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "论财入口"),
        el("div", { class: "kv-v" }, b.wealthReview ? ((WEALTH_STATUS_LABEL[b.wealthReview.status] || b.wealthReview.status) + (b.wealthReview.sealPlacement ? " · " + b.wealthReview.sealPlacement.conclusion : "")) : "未提供"),
        el("div", { class: "kv-k" }, "正格候选"),
        el("div", { class: "kv-v" }, (b.activePatterns && b.activePatterns.length)
          ? b.activePatterns.map(function (p) { return p.label + "（待审：" + (p.observedChecks ? p.observedChecks.length : 0) + "项）"; }).join("；")
          : "无命中候选"),
        el("div", { class: "kv-k" }, "外格前置"),
        el("div", { class: "kv-v" }, b.activeExternalPatterns
          ? (b.activeExternalPatterns.candidates && b.activeExternalPatterns.candidates.length
              ? b.activeExternalPatterns.candidates.map(function (k) { return k.label + "（" + (EXT_STATUS_LABEL[k.status] || k.status) + (k.blockers && k.blockers.length ? "；阻断：" + k.blockers.join("/") : "") + "）"; }).join("；")
              : "未观察到外格候选")
          : "未提供"),
        b.climateIndex ? el("div", { class: "kv-k" }, "调候索引") : null,
        b.climateIndex ? el("div", { class: "kv-v" }, [
          el("div", { style: { marginBottom: "5px" } }, [
            tag(b.climateIndex.scanVerified ? "1926扫描本核验" : "传统共识·未逐页核验", b.climateIndex.scanVerified ? "tag-accent" : ""),
            el("span", { style: { marginLeft: "6px" } }, b.climateIndex.seasonalFocus)
          ]),
          el("div", { class: "chip-row" }, (b.climateIndex.primaryCandidates || []).map(function (c) {
            var st = c.status === "visible" ? "透干" : c.status === "hidden-only" ? "仅藏" : "未见";
            return tag("主候 " + c.stem + "·" + c.tenGod + "(" + st + ")", c.status === "visible" ? "bg-" + c.element : "");
          }).concat((b.climateIndex.counterChecks || []).map(function (c) {
            var st = c.status === "visible" ? "透干" : c.status === "hidden-only" ? "仅藏" : "未见";
            return tag("反核 " + c.stem + "(" + st + ")", "tag-warn");
          })))
        ]) : null
      ])
    ]);
    frag.appendChild(el("div", { class: "bento-2" }, [leftCard, rightCard]));

    // 大运与运程结构联动时间轴
    var decades = b.cycles.decades || [];
    var years = b.cycles.yearly || [];
    if (state.baziDecadeIdx >= decades.length) state.baziDecadeIdx = defaultDecadeIndexFor(cand);
    if (state.baziYearIdx >= years.length) state.baziYearIdx = 0;
    var activeDecade = decades[state.baziDecadeIdx];
    var activeYear = years[state.baziYearIdx];
    var requestedDecadeSet = new Set();
    years.forEach(function (y) {
      (y.decades || []).forEach(function (d) { requestedDecadeSet.add(d.index); });
    });

    var zwYearsByYear = {};
    if (cand.ziwei && cand.ziwei.yearly) {
      cand.ziwei.yearly.forEach(function (zy, idx) {
        zwYearsByYear[zy.year] = { idx: idx, data: zy };
      });
    }

    var cycleCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "大运排布与运程结构时间轴"),
        el("span", { class: "subtle" }, "大运" + (DIR_LABEL[b.cycles.direction] || b.cycles.direction) + " · 起运：" + (b.cycles.startCivil || "").slice(0, 10) + "（立春年界 · 仅结构联动，不打分）")
      ]),
      (b.cycles.uncertainty && b.cycles.uncertainty.status === "range" && b.cycles.uncertainty.startCivil)
        ? el("div", { class: "banner-warn", style: { marginBottom: "10px", fontSize: "12px", padding: "8px 10px" } },
            "起运时间范围提示：考虑出生时间与真太阳时不确定度后，首运起点落在 " +
            fmtUncertaintyRange(b.cycles.uncertainty.startCivil.earliest, b.cycles.uncertainty.startCivil.latest) +
            " 之间，不可将起运写成单一精确日。"
          )
        : null,
      el("div", { class: "print-hide", style: { fontSize: "12px", color: "var(--text-muted)", marginBottom: "6px" } }, "点击大运查看干支十神与长生（蓝框为覆盖所请求流年的当期大运）："),
      el("div", { class: "timeline-strip" }, decades.map(function (d, i) {
        var inReq = requestedDecadeSet.has(d.index);
        return el("button", {
          type: "button",
          class: "pill-btn" + (inReq ? " is-active-range" : ""),
          "aria-selected": String(i === state.baziDecadeIdx),
          onClick: function () { state.baziDecadeIdx = i; renderApp(); }
        }, [
          el("span", { style: { fontWeight: "650" } }, "第" + d.index + "运 " + d.pillar + (d.stemTenGod ? "·" + d.stemTenGod : "")),
          el("span", { class: "pill-sub" }, (d.startCivil || "").slice(0, 4) + "–" + (d.endExclusiveCivil || "").slice(0, 4) + (inReq ? " · 当期" : ""))
        ]);
      })),
      activeDecade ? el("div", { class: "claim-item print-hide", style: { marginBottom: "12px" } }, [
        el("div", { style: { fontWeight: "650", marginBottom: "4px" } },
          "第" + activeDecade.index + "运 " + activeDecade.pillar + "（" + (activeDecade.startCivil || "").slice(0, 10) + " 至 " + (activeDecade.endExclusiveCivil || "").slice(0, 10) + "，不含终点）"
        ),
        el("div", { class: "chip-row" }, [
          tag("天干十神：" + activeDecade.stemTenGod, "tag-accent"),
          activeDecade.dayMasterStage ? tag("日主长生：" + activeDecade.dayMasterStage) : null,
          activeDecade.inDayXunKong ? tag("落日柱旬空", "tag-warn") : null
        ].concat((activeDecade.hiddenStems || []).map(function (h) {
          return tag("藏" + h.stem + "·" + h.tenGod, "bg-" + (STEM_EL[h.stem] || ""));
        })))
      ]) : null,
      years.length ? el("div", { class: "print-hide" }, [
        el("div", { style: { fontSize: "12px", color: "var(--text-muted)", marginBottom: "6px" } }, "点击年份节点可同步切换八字当期大运/流年详表与紫微对应流年层："),
        el("div", { class: "year-timeline-track" }, years.map(function (y, i) {
          var s = y.pillar.charAt(0), br = y.pillar.charAt(1);
          var rc = summarizeRelCounts(y.relations);
          var isTrans = y.decadeStatus === "transition" || (y.decades && y.decades.length > 1);
          var decLabel = (y.decades && y.decades.length)
            ? y.decades.map(function (d) { return "第" + d.index + "运" + d.pillar; }).join("/")
            : (DECADE_STATUS_LABEL[y.decadeStatus] || "");
          var zwMatch = zwYearsByYear[y.year];
          var zwMuts = zwMatch && zwMatch.data ? schoolMutagens(state.ziweiSchool, zwMatch.data.stem) : null;
          var relPills = [];
          if (isTrans) relPills.push(el("span", { class: "rel-pill is-warn" }, "换运"));
          if (rc.combine) relPills.push(el("span", { class: "rel-pill is-accent" }, "合×" + rc.combine));
          if (rc.clash) relPills.push(el("span", { class: "rel-pill is-warn" }, "冲×" + rc.clash));
          if (rc.harm) relPills.push(el("span", { class: "rel-pill" }, "刑害破×" + rc.harm));
          if (rc.mirror) relPills.push(el("span", { class: "rel-pill" }, "伏反×" + rc.mirror));
          return el("button", {
            type: "button",
            class: "year-node" + (isTrans ? " is-transition" : ""),
            "aria-selected": String(i === state.baziYearIdx),
            onClick: function () {
              state.baziYearIdx = i;
              if (y.decades && y.decades.length) {
                var targetDec = y.decades[0].index;
                var dFound = decades.findIndex(function (d) { return d.index === targetDec; });
                if (dFound >= 0) state.baziDecadeIdx = dFound;
              }
              if (zwMatch) state.ziweiLayer = "year:" + zwMatch.idx;
              renderApp();
            }
          }, [
            el("div", { class: "year-node-top" }, [
              el("span", { class: "year-node-yr" }, String(y.year)),
              el("span", { class: "year-node-gz" }, [
                el("span", { class: "el-" + (STEM_EL[s] || "") }, s),
                el("span", { class: "el-" + (BRANCH_EL[br] || "") }, br)
              ])
            ]),
            el("div", { class: "year-node-meta" }, [
              el("span", {}, y.stemTenGod || ""),
              y.dayMasterStage ? el("span", {}, "·" + y.dayMasterStage) : null,
              decLabel ? el("span", { class: "subtle", style: { fontSize: "10.5px" } }, decLabel) : null
            ]),
            relPills.length ? el("div", { class: "year-node-dots" }, relPills) : null,
            zwMuts ? el("div", { class: "year-node-dots", title: "紫微流年四化（" + state.ziweiSchool + "）：" + MUTAGENS.map(function (m, mi) { return m + ":" + zwMuts[mi]; }).join(" ") },
              MUTAGENS.map(function (m, mi) {
                return el("span", { class: "mut-badge mut-" + m, style: { marginLeft: "0", fontSize: "9px", padding: "0 3.5px" } }, m + zwMuts[mi].slice(0, 1));
              })
            ) : null
          ]);
        })),
        activeYear ? el("div", { class: "claim-item" }, [
          el("div", { style: { fontWeight: "650", marginBottom: "6px" } },
            activeYear.year + "年（" + activeYear.pillar + "，立春年界） · " + (DECADE_STATUS_LABEL[activeYear.decadeStatus] || activeYear.decadeStatus || "正常") +
            (activeYear.decades && activeYear.decades.length ? "（" + activeYear.decades.map(function (d) { return "第" + d.index + "运" + d.pillar; }).join(" / ") + "）" : "")
          ),
          el("div", { class: "chip-row", style: { marginBottom: "8px" } }, [
            activeYear.stemTenGod ? tag("天干：" + activeYear.stemTenGod, "tag-accent") : null,
            activeYear.dayMasterStage ? tag("日主长生：" + activeYear.dayMasterStage) : null,
            activeYear.inDayXunKong ? tag("日空", "tag-warn") : null
          ].concat((activeYear.hiddenStems || []).map(function (h) {
            return tag("藏" + h.stem + "·" + h.tenGod, "bg-" + (STEM_EL[h.stem] || ""));
          }))),
          el("div", { style: { fontSize: "12.5px", color: "var(--text-secondary)" } },
            (activeYear.relations && activeYear.relations.length)
              ? activeYear.relations.map(function (r) {
                  return r.layer + " " + r.kind + "（" + r.value + " · " + r.positions.map(fmtPosToken).join("—") + "）";
                }).join("；")
              : "本年无显式岁运合冲刑害伏反。"
          )
        ]) : null
      ]) : null,

      // 打印/PDF 专用全量大运摘要 + 全请求年份总览表（避免只打印当前点选的一年）
      el("div", { class: "print-only" }, [
        el("div", { style: { marginBottom: "6pt", fontSize: "8.1pt", color: "#44403c" } }, [
          el("strong", {}, "大运序列："),
          decades.map(function (d) {
            return "第" + d.index + "运 " + d.pillar + "(" + d.stemTenGod + "·" + (d.startCivil || "").slice(0, 4) + "–" + (d.endExclusiveCivil || "").slice(0, 4) + ")";
          }).join(" ｜ ")
        ]),
        years.length ? el("table", { class: "data-table print-yearly-table" }, [
          el("thead", {}, el("tr", {}, [
            el("th", {}, "流年"),
            el("th", {}, "当期大运"),
            el("th", {}, "十神 · 长生"),
            el("th", {}, "岁运合冲刑害伏反线索（立春年界）")
          ])),
          el("tbody", {}, years.map(function (y) {
            var decText = (y.decades && y.decades.length)
              ? y.decades.map(function (d) { return "第" + d.index + "运" + d.pillar; }).join(" / ")
              : (DECADE_STATUS_LABEL[y.decadeStatus] || "—");
            var relText = (y.relations && y.relations.length)
              ? y.relations.map(function (r) { return r.kind + "(" + r.value + "@" + r.positions.map(fmtPosToken).join("-") + ")"; }).join("；")
              : "无显式岁运关系";
            return el("tr", {}, [
              el("td", { style: { fontWeight: "650", whiteSpace: "nowrap" } }, y.year + " " + y.pillar),
              el("td", { style: { whiteSpace: "nowrap" } }, decText),
              el("td", { style: { whiteSpace: "nowrap" } }, (y.stemTenGod || "—") + (y.dayMasterStage ? " · " + y.dayMasterStage : "") + (y.inDayXunKong ? " · 日空" : "")),
              el("td", {}, relText)
            ]);
          }))
        ]) : null
      ])
    ]);
    frag.appendChild(cycleCard);

    if (b.cycles.monthly && b.cycles.monthly.length) {
      var mRows = [];
      b.cycles.monthly.forEach(function (yr) {
        (yr.months || []).forEach(function (m) {
          mRows.push(el("tr", {}, [
            el("td", {}, yr.year + " · " + m.label),
            el("td", {}, m.pillar + (m.stemTenGod ? "（" + m.stemTenGod + "）" : "")),
            el("td", {}, m.startJie + " " + (m.startCivil || "").slice(0, 10) + " → " + (m.endExclusiveCivil || "").slice(0, 10)),
            el("td", {}, m.dayMasterStage || "")
          ]));
        });
      });
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "节气流月表"), el("span", { class: "subtle" }, "按节气交接精确切分")]),
        el("table", { class: "data-table" }, [
          el("thead", {}, el("tr", {}, [el("th", {}, "流月"), el("th", {}, "月柱与十神"), el("th", {}, "节气区间"), el("th", {}, "长生")])),
          el("tbody", {}, mRows)
        ])
      ]));
    }
    return frag;
  }

  function buildZiweiPanel(cand) {
    var z = cand.ziwei;
    if (!z) return el("div", { class: "card" }, "当前模式不包含紫微斗数盘。");

    var layerItems = [{ value: "origin", label: "本命" }];
    (z.decadalScopes || []).forEach(function (d, idx) {
      layerItems.push({ value: "decadal:" + idx, label: "大限 " + d.ageRange[0] + "–" + d.ageRange[1] + "岁" });
    });
    (z.yearly || []).forEach(function (y, idx) {
      layerItems.push({ value: "year:" + idx, label: y.year + " 流年" });
    });
    if (!layerItems.some(function (it) { return it.value === state.ziweiLayer; })) state.ziweiLayer = "origin";

    var activeSchoolMeta = schoolObj(state.ziweiSchool);
    var activeScopeNames = null;
    var activeScopeLabel = "本命";
    var activeLayerMutagens = {};
    var originByStar = {};
    var birthStem = z.base && z.base.birthStem;
    var originSchoolStars = birthStem ? schoolMutagens(state.ziweiSchool, birthStem) : null;
    var originRows = originSchoolStars
      ? MUTAGENS.map(function (mut, i) {
          var st = originSchoolStars[i];
          var hit = locateStarInZiwei(z, st);
          originByStar[st] = mut;
          return {
            mutagen: mut,
            stars: [st],
            targets: hit ? [{ star: st, palaceIndex: hit.index, natalPalace: hit.name, branch: hit.branch }] : [],
            status: hit ? "located" : "missing-star"
          };
        })
      : (Array.isArray(z.originTransforms) ? z.originTransforms : []);
    if (!originSchoolStars) {
      originRows.forEach(function (it) {
        (it.stars || []).forEach(function (sn) { originByStar[sn] = it.mutagen; });
      });
    }
    var activeLayerRows = originRows.map(function (it) {
      var hit = it.targets && it.targets[0];
      return {
        mutagen: it.mutagen,
        star: (it.stars && it.stars[0]) || "缺",
        natalPalace: hit ? hit.natalPalace : it.status,
        palaceIndex: hit ? hit.palaceIndex : null,
        scopePalace: null
      };
    });

    if (state.ziweiLayer.indexOf("decadal:") === 0) {
      var di = Number(state.ziweiLayer.split(":")[1]);
      var ds = z.decadalScopes[di];
      if (ds) {
        activeScopeNames = ds.palaceNames;
        activeScopeLabel = "大限(" + ds.stem + ds.branch + " " + ds.ageRange[0] + "–" + ds.ageRange[1] + "岁)";
        var dSchoolStars = schoolMutagens(state.ziweiSchool, ds.stem);
        if (dSchoolStars) {
          activeLayerRows = MUTAGENS.map(function (mut, i) {
            var st = dSchoolStars[i];
            activeLayerMutagens[st] = mut;
            var hit = locateStarInZiwei(z, st);
            return {
              mutagen: mut,
              star: st,
              natalPalace: hit ? hit.name : "missing-star",
              palaceIndex: hit ? hit.index : null,
              scopePalace: hit && ds.palaceNames ? ds.palaceNames[hit.index] : null
            };
          });
        } else {
          var dTrans = ds.transformations || [];
          dTrans.forEach(function (t) { if (t.star) activeLayerMutagens[t.star] = t.mutagen; });
          activeLayerRows = dTrans.map(function (t) {
            var hit = t.targets && t.targets[0];
            return {
              mutagen: t.mutagen,
              star: t.star || "缺",
              natalPalace: hit ? hit.natalPalace : t.status,
              palaceIndex: hit ? hit.palaceIndex : null,
              scopePalace: hit ? hit.scopePalace : null
            };
          });
        }
      }
    } else if (state.ziweiLayer.indexOf("year:") === 0) {
      var yi = Number(state.ziweiLayer.split(":")[1]);
      var yr = z.yearly[yi];
      if (yr) {
        activeScopeNames = yr.palaceNames;
        activeScopeLabel = yr.year + "流年(" + yr.stem + yr.branch + "·农历年界)";
        var ySchoolStars = schoolMutagens(state.ziweiSchool, yr.stem);
        if (ySchoolStars) {
          activeLayerRows = MUTAGENS.map(function (mut, i) {
            var st = ySchoolStars[i];
            activeLayerMutagens[st] = mut;
            var hit = locateStarInZiwei(z, st);
            return {
              mutagen: mut,
              star: st,
              natalPalace: hit ? hit.name : "missing-star",
              palaceIndex: hit ? hit.index : null,
              scopePalace: hit && yr.palaceNames ? yr.palaceNames[hit.index] : null
            };
          });
        }
      }
    }

    var lifePalace = z.palaces.find(function (p) { return p.name === "命宫"; }) || z.palaces[0];
    if (state.selectedPalaceIdx === null || !z.palaces.some(function (p) { return p.index === state.selectedPalaceIdx; })) {
      state.selectedPalaceIdx = lifePalace ? lifePalace.index : 0;
    }
    var selectedPalace = z.palaces.find(function (p) { return p.index === state.selectedPalaceIdx; }) || z.palaces[0];
    var oppIdx = selectedPalace ? (selectedPalace.index + 6) % 12 : -1;
    var trineSet = new Set(selectedPalace ? [
      (selectedPalace.index + 4) % 12,
      (selectedPalace.index + 8) % 12
    ] : []);

    var grid = el("div", { class: "zw-grid" });
    z.palaces.forEach(function (p) {
      var pos = BRANCH_GRID[p.branch] || [1, 1];
      var cls = "palace-cell";
      if (p.index === state.selectedPalaceIdx) cls += " is-selected";
      else if (p.index === oppIdx) cls += " is-opposite";
      else if (trineSet.has(p.index)) cls += " is-trine";

      var majorNodes = p.majorStars.length
        ? p.majorStars.map(function (s) {
            var line = el("div", { class: "star-major" }, s.name + (s.brightness ? " " + s.brightness : ""));
            var om = originByStar[s.name] || (!originSchoolStars ? s.mutagen : "");
            if (om) line.appendChild(el("span", { class: "mut-badge mut-" + om, title: "生年" + om }, om));
            var lm = activeLayerMutagens[s.name];
            if (lm) line.appendChild(el("span", { class: "mut-badge mut-" + lm, title: activeScopeLabel + lm }, "层" + lm));
            return line;
          })
        : [el("div", { class: "star-empty" }, "空宫（借对宫）")];

      var minorText = p.minorStars.map(function (s) {
        var om = originByStar[s.name] || (!originSchoolStars ? s.mutagen : "");
        var lm = activeLayerMutagens[s.name];
        return s.name + (om ? "[" + om + "]" : "") + (lm ? "[层" + lm + "]" : "");
      }).join(" ");

      var scopeRole = activeScopeNames && activeScopeNames[p.index] ? activeScopeNames[p.index] : "";
      var cell = el("button", {
        type: "button",
        class: cls,
        style: { gridColumn: String(pos[0]), gridRow: String(pos[1]) },
        onClick: function () { state.selectedPalaceIdx = p.index; renderApp(); }
      }, [
        el("div", { class: "palace-top" }, [
          el("div", { class: "palace-stars" }, majorNodes.concat(minorText ? [el("div", { class: "star-minor" }, minorText)] : [])),
          p.decadalRange ? el("span", { class: "subtle", style: { fontSize: "10px" } }, p.decadalRange[0] + "–" + p.decadalRange[1]) : null
        ]),
        el("div", { class: "palace-foot" }, [
          el("span", {}, [
            el("span", { class: "palace-name" }, p.name + (p.isBodyPalace ? "·身" : "")),
            scopeRole ? el("span", { class: "palace-scope-role", style: { marginLeft: "4px" } }, scopeRole) : null
          ]),
          el("span", { class: "palace-gz" }, p.stem + p.branch)
        ])
      ]);
      grid.appendChild(cell);
    });

    var originSummary = originRows.length
      ? originRows.map(function (t) {
          var hit = t.targets && t.targets[0] ? t.targets[0].natalPalace : t.status;
          var sn = (t.stars && t.stars[0]) || "缺";
          return t.mutagen + ":" + sn + "→" + hit;
        }).join("；")
      : "未提供";
    var layerSummary = state.ziweiLayer !== "origin" && activeLayerRows.length
      ? activeLayerRows.map(function (t) {
          return t.mutagen + ":" + t.star + "→" + t.natalPalace + (t.scopePalace ? "/" + t.scopePalace : "");
        }).join("；")
      : null;

    var centerBox = el("div", { class: "zw-center" }, [
      el("div", {}, [
        el("h3", {}, "紫微斗数十二宫方盘 · " + z.base.fiveElementsClass),
        el("div", { class: "subtle", style: { marginTop: "3px" } }, "农历：" + z.base.lunarDate + " · 命宫" + z.base.soulPalace + " / 身宫" + z.base.bodyPalace)
      ]),
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "命主 / 身主"),
        el("div", { class: "kv-v" }, z.base.soul + " / " + z.base.body),
        el("div", { class: "kv-k" }, "四化流派"),
        el("div", { class: "kv-v" }, activeSchoolMeta ? activeSchoolMeta.label : state.ziweiSchool),
        el("div", { class: "kv-k" }, "当前时间层"),
        el("div", { class: "kv-v" }, activeScopeLabel),
        el("div", { class: "kv-k" }, "生年四化"),
        el("div", { class: "kv-v" }, originSummary),
        layerSummary ? el("div", { class: "kv-k" }, "当层四化") : null,
        layerSummary ? el("div", { class: "kv-v" }, layerSummary) : null
      ]),
      el("div", { class: "legend-row" }, [
        el("span", {}, [el("span", { class: "legend-dot", style: { background: "var(--accent)" } }), "当前选中"]),
        el("span", {}, [el("span", { class: "legend-dot", style: { background: "var(--opp-ring)" } }), "对宫"]),
        el("span", {}, [el("span", { class: "legend-dot", style: { background: "var(--trine-ring)" } }), "三合两宫"])
      ])
    ]);
    grid.appendChild(centerBox);

    // 4×4 宫干飞化 SVG 轨迹层
    var selectedFlyStars = schoolMutagens(state.ziweiSchool, selectedPalace.stem) || [];
    var selectedFlights = MUTAGENS.map(function (mut, i) {
      var st = selectedFlyStars[i] || "";
      var targetPalace = st ? locateStarInZiwei(z, st) : null;
      return { mutagen: mut, star: st, target: targetPalace };
    });

    var gridWrap = el("div", { class: "zw-grid-wrap" }, [grid]);
    if (state.showFlyLines && typeof document.createElementNS === "function") {
      var svg = svgEl("svg", { class: "zw-fly-svg", viewBox: "0 0 400 400", preserveAspectRatio: "none", "aria-hidden": "true" });
      var defs = svgEl("defs");
      MUTAGENS.forEach(function (mut, mi) {
        var marker = svgEl("marker", {
          id: "arr-" + mi,
          viewBox: "0 0 10 10",
          refX: "8",
          refY: "5",
          markerWidth: "5",
          markerHeight: "5",
          orient: "auto-start-reverse"
        });
        marker.appendChild(svgEl("path", { d: "M 0 1.5 L 10 5 L 0 8.5 z", fill: MUT_COLOR[mut] }));
        defs.appendChild(marker);
      });
      svg.appendChild(defs);
      var sPos = BRANCH_GRID[selectedPalace.branch] || [1, 1];
      var sx = (sPos[0] - 0.5) * 100;
      var sy = (sPos[1] - 0.5) * 100;
      var pairCount = {};
      selectedFlights.forEach(function (fl, mi) {
        if (!fl.target) return;
        var tPos = BRANCH_GRID[fl.target.branch] || [1, 1];
        var tx = (tPos[0] - 0.5) * 100;
        var ty = (tPos[1] - 0.5) * 100;
        var color = MUT_COLOR[fl.mutagen];
        if (fl.target.index === selectedPalace.index) {
          var rOff = 14 + mi * 4;
          svg.appendChild(svgEl("circle", {
            cx: sx + (sPos[0] <= 2 ? -24 : 24),
            cy: sy + (sPos[1] <= 2 ? -20 : 20),
            r: rOff * 0.45,
            fill: "none",
            stroke: color,
            "stroke-width": "1.6",
            "stroke-dasharray": "3 2",
            opacity: "0.9"
          }));
          return;
        }
        var key = fl.target.index;
        var seq = pairCount[key] || 0;
        pairCount[key] = seq + 1;
        var dx = tx - sx, dy = ty - sy;
        var dist = Math.sqrt(dx * dx + dy * dy) || 1;
        var pad = 31;
        var x1 = sx + (dx / dist) * pad, y1 = sy + (dy / dist) * pad;
        var x2 = tx - (dx / dist) * pad, y2 = ty - (dy / dist) * pad;
        var bend = (seq % 2 === 0 ? 1 : -1) * (18 + Math.floor(seq / 2) * 14 + (mi - 1.5) * 5);
        var cx = (x1 + x2) / 2 - (dy / dist) * bend;
        var cy = (y1 + y2) / 2 + (dx / dist) * bend;
        svg.appendChild(svgEl("path", {
          d: "M " + x1.toFixed(1) + " " + y1.toFixed(1) + " Q " + cx.toFixed(1) + " " + cy.toFixed(1) + " " + x2.toFixed(1) + " " + y2.toFixed(1),
          fill: "none",
          stroke: color,
          "stroke-width": "1.65",
          "stroke-linecap": "round",
          opacity: "0.78",
          "marker-end": "url(#arr-" + mi + ")"
        }));
      });
      gridWrap.appendChild(svg);
    }

    var emptyInfo = (z.emptyPalaces || []).find(function (ep) { return ep.palaceIndex === selectedPalace.index; });
    var outSelf = (z.selfTransforms || []).filter(function (sf) { return sf.palaceIndex === selectedPalace.index; });
    var inSelf = (z.inwardSelfTransforms || []).filter(function (sf) { return sf.fromPalaceIndex === selectedPalace.index; });
    var flanks = (z.flankingClues || []).filter(function (fc) { return fc.palaceIndex === selectedPalace.index; });
    var sanfang = (z.sanfangClues || []).filter(function (sc) { return sc.anchorPalace === selectedPalace.name; });
    var surroundedNames = (selectedPalace.surroundedIndices || []).map(function (idx) {
      var sp = z.palaces.find(function (x) { return x.index === idx; });
      return sp ? sp.name + "(" + sp.branch + ")" : "";
    }).filter(Boolean);

    var inspector = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "宫位检视：" + selectedPalace.name + "（" + selectedPalace.stem + selectedPalace.branch + "）"),
        activeScopeNames && activeScopeNames[selectedPalace.index]
          ? tag("当前层：" + activeScopeNames[selectedPalace.index], "tag-accent")
          : null
      ]),
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "主星"),
        el("div", { class: "kv-v" }, selectedPalace.majorStars.length
          ? selectedPalace.majorStars.map(function (s) { return s.name + (s.brightness ? "(" + s.brightness + ")" : "") + (s.mutagen ? "·生年" + s.mutagen : ""); }).join("、")
          : "本宫无主星"),
        emptyInfo ? el("div", { class: "kv-k" }, "空宫借星") : null,
        emptyInfo ? el("div", { class: "kv-v" }, "借对宫" + emptyInfo.oppositePalace + "(" + emptyInfo.oppositeBranch + ")：" + (emptyInfo.borrowedMajorStars || []).map(function (s) { return s.name + (s.brightness ? "(" + s.brightness + ")" : ""); }).join("、")) : null,
        el("div", { class: "kv-k" }, "辅星"),
        el("div", { class: "kv-v" }, selectedPalace.minorStars.length ? selectedPalace.minorStars.map(function (s) { return s.name; }).join("、") : "无"),
        el("div", { class: "kv-k" }, "杂曜"),
        el("div", { class: "kv-v" }, selectedPalace.adjectiveStars.length ? selectedPalace.adjectiveStars.map(function (s) { return s.name; }).join("、") : "无"),
        el("div", { class: "kv-k" }, "三方四正"),
        el("div", { class: "kv-v" }, surroundedNames.join(" · ")),
        el("div", { class: "kv-k" }, "本宫飞化"),
        el("div", { class: "kv-v" }, selectedFlights.map(function (fl) {
          var mark = fl.target && fl.target.index === selectedPalace.index ? "（自化）" : fl.target && fl.target.index === oppIdx ? "（向心）" : "";
          return "化" + fl.mutagen + ":" + fl.star + "→" + (fl.target ? fl.target.name + mark : "未定位");
        }).join("；")),
        el("div", { class: "kv-k" }, "自化线索"),
        el("div", { class: "kv-v" }, (outSelf.length || inSelf.length)
          ? outSelf.map(function (x) { return "离心自化" + x.mutagen + "(" + x.star + ")"; })
              .concat(inSelf.map(function (x) { return "向心化" + x.mutagen + "(" + x.star + ")→" + x.toPalace; }))
              .join("；")
          : "无离心/向心自化"),
        el("div", { class: "kv-k" }, "夹宫线索"),
        el("div", { class: "kv-v" }, flanks.length ? flanks.map(function (f) { return f.label + "（" + f.left.palace + f.left.star + " / " + f.right.palace + f.right.star + "）"; }).join("；") : "无"),
        el("div", { class: "kv-k" }, "结构线索"),
        el("div", { class: "kv-v" }, sanfang.length ? sanfang.map(function (s) { return s.label + "（" + s.evidence + "）"; }).join("；") : "无（均标未决，不直接断吉凶）")
      ])
    ]);

    var allCluesCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "全盘夹宫与三方四正结构线索"),
        el("span", { class: "subtle" }, "全部标记 judgment=unresolved")
      ]),
      el("div", { class: "chip-row" },
        (z.flankingClues || []).map(function (f) { return tag(f.palace + "：" + f.label); })
          .concat((z.sanfangClues || []).map(function (s) { return tag(s.anchorPalace + "：" + s.label, "tag-accent"); }))
      )
    ]);

    var mutagenJumpCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, [
          el("span", { class: "print-hide" }, (state.ziweiLayer === "origin" ? "生年四化" : "当层四化") + "落宫跳转"),
          el("span", { class: "print-only" }, (state.ziweiLayer === "origin" ? "生年四化" : "当层四化") + "落宫")
        ]),
        el("span", { class: "subtle print-hide" }, "点击定位至对应宫位")
      ]),
      el("div", { style: { display: "flex", flexDirection: "column", gap: "6px" } }, activeLayerRows.map(function (row) {
        return el("button", {
          type: "button",
          class: "mut-jump",
          disabled: row.palaceIndex === null,
          onClick: function () {
            if (row.palaceIndex !== null) {
              state.selectedPalaceIdx = row.palaceIndex;
              renderApp();
            }
          }
        }, [
          el("span", {}, [
            el("span", { class: "mut-badge mut-" + row.mutagen, style: { marginLeft: "0", marginRight: "6px" } }, "化" + row.mutagen),
            el("strong", {}, row.star)
          ]),
          el("span", { class: "subtle" },
            "本命" + row.natalPalace + (row.scopePalace ? " · 当层" + row.scopePalace : "")
          )
        ]);
      }))
    ]);

    var sideCol = el("div", { class: "zw-side" }, [inspector, mutagenJumpCard]);
    var schoolItems = ((DATA.meta && DATA.meta.ziweiSchools) || []).map(function (s) {
      return { value: s.id, label: s.shortLabel };
    });
    var schoolDiffBanner = (z.mutagenSchoolDiff && !z.mutagenSchoolDiff.allActiveLayersIdentical)
      ? el("div", { class: "banner-warn", style: { fontSize: "12px", padding: "8px 11px" } }, [
          el("strong", {}, "四化流派敏感提示（当前：" + (activeSchoolMeta ? activeSchoolMeta.label : state.ziweiSchool) + "）："),
          "本盘在 " + z.mutagenSchoolDiff.divergentLayers.map(function (l) { return l.label; }).join("、") + " 落入分歧天干（戊/庚/壬），不同流派四化星曜与落宫存在差异。"
        ])
      : null;

    return el("div", { style: { display: "flex", flexDirection: "column", gap: "12px" } }, [
      el("div", { class: "zw-toolbar" }, [
        segmented(layerItems, state.ziweiLayer, function (v) { state.ziweiLayer = v; renderApp(); }, "紫微时间层切换"),
        el("div", { class: "zw-toolbar-right" }, [
          schoolItems.length ? segmented(schoolItems, state.ziweiSchool, function (s) { state.ziweiSchool = s; renderApp(); }, "紫微四化流派切换") : null,
          segmented([{ value: true, label: "飞化连线：开" }, { value: false, label: "关" }], state.showFlyLines, function (v) { state.showFlyLines = v; renderApp(); }, "宫干飞化连线开关")
        ])
      ]),
      schoolDiffBanner,
      el("div", { class: "zw-layout" }, [gridWrap, sideCol]),
      ((z.flankingClues && z.flankingClues.length) || (z.sanfangClues && z.sanfangClues.length)) ? allCluesCard : null
    ]);
  }

  function buildReportPanel(rep) {
    if (!rep) return el("div", { class: "card" }, "未附加报告 JSON；可使用 --report <report.json> 一并渲染已校验报告。");
    var frag = el("div", { class: "report-section" });
    frag.appendChild(el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, rep.title),
        tag("已通过 validateReport 校验", "tag-accent")
      ]),
      el("div", { style: { fontSize: "13px", color: "var(--text-secondary)" } }, rep.uncertainty),
      rep.timeReference ? el("div", { class: "subtle", style: { marginTop: "6px" } },
        "时间基准：" + rep.timeReference.asOfDate + "（" + rep.timeReference.timeZone + "）"
      ) : null
    ]));

    rep.sections.forEach(function (sec) {
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, sec.title), el("span", { class: "subtle" }, sec.claims.length + " 条陈述")]),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } }, sec.claims.map(function (c) {
          return el("div", { class: "claim-item" + (c.premiseStatus === "unresolved" ? " is-unresolved" : "") }, [
            el("div", {}, c.text),
            el("div", { class: "claim-boundary" }, [
              tag(STATUS_LABEL[c.premiseStatus] || c.premiseStatus, c.premiseStatus === "unresolved" ? "tag-warn" : "tag-accent"),
              tag("把握度：" + (CONF_LABEL[c.confidence] || c.confidence)),
              el("span", {}, "成立条件：" + c.conditions)
            ]),
            (c.factLabels && c.factLabels.length) ? el("div", { class: "claim-meta" }, c.factLabels.map(function (fl) {
              return tag("依据：" + fl);
            })) : null
          ]);
        }))
      ]));
    });

    if (rep.crossSystem && rep.crossSystem.length) {
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "八字与紫微双体系对照")]),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } }, rep.crossSystem.map(function (x) {
          return el("div", { class: "claim-item" + (x.premiseStatus === "unresolved" ? " is-unresolved" : "") }, [
            el("div", { class: "chip-row", style: { marginBottom: "5px" } }, [
              tag(x.targetTitle || "综合", "tag-accent"),
              tag(REL_LABEL[x.relationship] || x.relationship),
              tag(STATUS_LABEL[x.premiseStatus] || x.premiseStatus, x.premiseStatus === "unresolved" ? "tag-warn" : "")
            ]),
            el("div", {}, x.text)
          ]);
        }))
      ]));
    }

    var candLabelById = {};
    (DATA.candidates || []).forEach(function (c) { candLabelById[c.id] = c.label; });
    var reasoningBlocks = [];
    (rep.baziReasoning || []).forEach(function (a) { reasoningBlocks.push({ sys: "八字", item: a }); });
    (rep.ziweiReasoning || []).forEach(function (a) { reasoningBlocks.push({ sys: "紫微", item: a }); });
    if (reasoningBlocks.length) {
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "结构化论证与反证复核"), el("span", { class: "subtle" }, reasoningBlocks.length + " 项")]),
        el("div", { class: "bento-2 reasoning-grid" }, reasoningBlocks.map(function (b) {
          var a = b.item;
          var cName = candLabelById[a.candidate] || a.candidate;
          return el("div", { class: "claim-item reasoning-card" + (a.status === "unresolved" ? " is-unresolved" : "") }, [
            el("div", { style: { display: "flex", justifyContent: "space-between", marginBottom: "6px", fontWeight: "650" } }, [
              el("span", {}, b.sys + " · " + a.topicTitle + (DATA.candidates.length > 1 ? "（" + cName + "）" : "")),
              tag(STATUS_LABEL[a.status] || a.status, a.status === "unresolved" ? "tag-warn" : "tag-accent")
            ]),
            el("div", { class: "kv-list" }, [
              el("div", { class: "kv-k" }, "判断"), el("div", { class: "kv-v" }, a.conclusion),
              el("div", { class: "kv-k" }, "反证复核"), el("div", { class: "kv-v" }, a.counterReview),
              el("div", { class: "kv-k" }, "成立条件"), el("div", { class: "kv-v" }, a.conditions),
              el("div", { class: "kv-k" }, "替代读法"), el("div", { class: "kv-v" }, a.alternatives)
            ])
          ]);
        }))
      ]));
    }

    if (rep.usedFacts && rep.usedFacts.length) {
      frag.appendChild(el("details", { class: "fold" }, [
        el("summary", {}, "展开报告引用的计算事实附录（" + rep.usedFacts.length + " 条）"),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "8px", marginTop: "10px" } }, rep.usedFacts.map(function (f) {
          return el("details", { class: "fold" }, [
            el("summary", {}, f.label + "（" + f.candidate + " · " + f.id + "）"),
            el("pre", { class: "json-box" }, JSON.stringify(f.value, null, 2))
          ]);
        }))
      ]));
      frag.appendChild(el("div", { class: "print-only card", style: { marginTop: "6pt" } }, [
        el("div", { class: "card-title" }, [el("span", {}, "证据绑定与附录摘要"), el("span", { class: "subtle" }, rep.usedFacts.length + " 条确定性计算事实已绑定")]),
        el("div", { style: { fontSize: "8pt", color: "#57534e" } },
          "已引用事实：" + rep.usedFacts.map(function (f) { return f.label; }).join("、") + "。"
        )
      ]));
    }
    return frag;
  }

  function renderApp() {
    var root = document.getElementById("app");
    if (!root) return;
    root.textContent = "";
    var cand = DATA.candidates[state.candidateIdx] || DATA.candidates[0];
    var activeSchoolMeta = schoolObj(state.ziweiSchool);

    var viewItems = [];
    if (DATA.report) viewItems.push({ value: "report", label: "完整报告" });
    if (DATA.meta.mode === "combined") viewItems.push({ value: "overview", label: "总览" });
    if (DATA.meta.mode !== "ziwei") viewItems.push({ value: "bazi", label: "八字命盘" });
    if (DATA.meta.mode !== "bazi") viewItems.push({ value: "ziwei", label: "紫微斗数" });
    if (!viewItems.some(function (v) { return v.value === state.view; })) state.view = viewItems[0].value;

    var docTitle = DATA.report ? DATA.report.title : ("whoami 命盘检视器" + (DATA.meta.place ? " · " + DATA.meta.place : ""));

    var titlebar = el("header", { class: "titlebar" }, [
      el("div", { class: "titlebar-left" }, [
        el("div", { class: "traffic-lights", "aria-hidden": "true" }, [
          el("span", { class: "tl tl-red" }, "×"),
          el("span", { class: "tl tl-yellow" }, "−"),
          el("span", { class: "tl tl-green" }, "+")
        ]),
        el("div", { class: "title-meta" }, [
          el("h1", {}, docTitle),
          el("div", { class: "title-sub" }, [
            "口径 " + (TIME_MODE_LABEL[DATA.meta.timeMode] || DATA.meta.timeMode) + " · 年份 " + (DATA.meta.years || []).join(",") + " · ",
            el("span", { style: { whiteSpace: "nowrap" } }, "候选 " + DATA.candidates.length + " 个"),
            " · " + DATA.meta.evidenceSchema
          ])
        ])
      ]),
      el("div", { class: "titlebar-controls" }, [
        DATA.candidates.length > 1 ? segmented(DATA.candidates.map(function (c, i) {
          return { value: i, label: c.label };
        }), state.candidateIdx, function (i) {
          state.candidateIdx = i;
          state.baziDecadeIdx = defaultDecadeIndexFor(DATA.candidates[i]);
          state.selectedPalaceIdx = null;
          renderApp();
        }, "候选命盘切换") : null,
        segmented(viewItems, state.view, function (v) { state.view = v; renderApp(); }, "视图切换"),
        segmented([{ value: "light", label: "浅色" }, { value: "dark", label: "深色" }], state.theme, function (t) {
          state.theme = t; applyTheme(); renderApp();
        }, "外观主题"),
        el("button", {
          type: "button",
          class: "action-btn",
          title: "打印或另存为出版级 PDF（自动排版完整档案）",
          onClick: function () { window.print(); }
        }, "导出 PDF")
      ])
    ]);

    var body = el("main", { class: "content" });

    // 出版级 PDF 专属典籍版头（屏幕隐藏，打印呈现）
    var sealChars = DATA.report ? ["命", "理", "档", "案"] : ["命", "盘", "图", "录"];
    body.appendChild(el("section", { class: "print-masthead", "aria-hidden": "false" }, [
      el("div", { class: "print-masthead-inner" }, [
        el("div", {}, [
          el("div", { class: "print-kicker" }, DATA.report ? "WHOAMI VALIDATED DOSSIER · 已校验双体系命理档案" : "WHOAMI ARCHIVAL CHART · 离线确定性命盘图录"),
          el("h1", { class: "print-title" }, docTitle),
          el("div", { class: "print-meta-line" }, [
            (DATA.meta.gender === "male" ? "男命" : "女命"),
            " · ",
            (TIME_MODE_LABEL[DATA.meta.timeMode] || DATA.meta.timeMode),
            DATA.meta.place ? (" · " + DATA.meta.place) : "",
            " · 排盘年份：", (DATA.meta.years || []).join("、"),
            activeSchoolMeta ? (" · 紫微口径：" + activeSchoolMeta.label) : "",
            " · ", cand.label
          ].join(""))
        ]),
        el("div", { class: "print-seal", "aria-hidden": "true" }, sealChars.map(function (ch) { return el("span", {}, ch); }))
      ]),
      el("div", { class: "print-boundary-note" },
        "解释边界声明：本档案所有四柱、岁运、宫位与四化落点均由离线确定性核心复算，分析结论属传统命理框架下的条件性结构参考，不构成现实事件预测保证或决策替代。"
      )
    ]));

    // 多候选不确定性横幅与差异矩阵
    if (DATA.meta.status === "ambiguous" || DATA.candidates.length > 1) {
      var diffLines = [];
      if (DATA.candidateDiff && DATA.candidateDiff.bazi) {
        var bd = DATA.candidateDiff.bazi;
        diffLines.push("八字共同柱：" + (bd.sharedPillars.join("、") || "无") + "；差异柱：" + (bd.differingPillars.map(function (x) { return (POS_LABEL[x.position] || x.position) + "(" + x.values.join(" vs ") + ")"; }).join("；") || "无"));
      }
      if (DATA.candidateDiff && DATA.candidateDiff.ziwei) {
        var zd = DATA.candidateDiff.ziwei;
        diffLines.push("紫微命宫对照：" + zd.lifePalaceSummaries.join(" vs ") + "；五行局：" + zd.fiveElementsClasses.join(" vs "));
      }
      body.appendChild(el("div", { class: "banner-warn" }, [
        el("strong", {}, "多候选边界提示（ambiguous）："),
        "当前出生资料落入时辰/节气/真太阳时边界，存在 " + DATA.candidates.length + " 个候选盘，不可按唯一命盘解读。请切换候选逐一对照。",
        diffLines.length ? el("div", { style: { marginTop: "6px" } }, diffLines.join(" ｜ ")) : null
      ]));
    }

    var chapterIdx = 0;
    var CN_NUM = ["壹", "贰", "叁"];
    function chapterBanner(title, en) {
      var num = CN_NUM[chapterIdx] || String(chapterIdx + 1);
      chapterIdx += 1;
      return el("div", { class: "print-chapter" }, [
        el("h2", {}, num + " · " + title),
        el("span", {}, en)
      ]);
    }

    // 保留全部功能分节于 DOM：屏幕按选中 Tab 展示，打印/PDF 自动呈现完整典籍顺序（八字 → 紫微 4×4 → 完整报告）
    if (cand.bazi) {
      var showBaziScreen = state.view === "overview" || state.view === "bazi";
      body.appendChild(el("section", { class: "view-pane" + (showBaziScreen ? "" : " is-hidden-screen") }, [
        chapterBanner("八字四柱、结构线索与岁运总览", "BAZI NATAL & TIMING"),
        buildBaziPanel(cand)
      ]));
    }
    if (cand.ziwei) {
      var showZiweiScreen = state.view === "overview" || state.view === "ziwei";
      body.appendChild(el("section", { class: "view-pane" + (cand.bazi ? " print-page-break" : "") + (showZiweiScreen ? "" : " is-hidden-screen") }, [
        chapterBanner("紫微斗数十二宫方盘与四化轨迹", "ZIWEI PALACE CHART"),
        buildZiweiPanel(cand)
      ]));
    }
    if (DATA.report) {
      var showRepScreen = state.view === "report";
      body.appendChild(el("section", { class: "view-pane" + ((cand.bazi || cand.ziwei) ? " print-page-break" : "") + (showRepScreen ? "" : " is-hidden-screen") }, [
        chapterBanner("已校验命理分析报告与反证复核", "VALIDATED REPORT & REASONING"),
        buildReportPanel(DATA.report)
      ]));
    }

    var footer = el("footer", { class: "footer" }, [
      el("span", {}, "边界声明：本页为传统命理框架下的离线确定性排盘与条件性结构展示，不构成现实事件预测保证；不连接外部网络。"),
      el("span", { style: { fontVariantNumeric: "tabular-nums" } }, "chartId " + String(DATA.meta.chartId).slice(0, 12) + " · evidenceId " + String(DATA.meta.evidenceId).slice(0, 12) + " · " + DATA.meta.evidenceSchema)
    ]);

    root.appendChild(el("div", { class: "window" }, [titlebar, body, footer]));
  }

  renderApp();
})();
`;
