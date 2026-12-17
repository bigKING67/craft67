import { SHARED_BASE_CSS } from "./render-html-shared.js";

/** 单盘命盘与报告检视器专属样式（含十年运程结构时间轴、4×4 紫微方盘与 SOTA 纸面排印覆盖）。 */
export const SINGLE_CHART_CSS = `${SHARED_BASE_CSS}
.bento-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.bento-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.pillar-card {
  background: var(--card-strong);
  border-radius: 13px;
  border: 0.5px solid var(--hairline);
  box-shadow: var(--shadow-card), inset 0 1px 0 var(--top-highlight);
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  transition: transform 200ms cubic-bezier(0.22,1,0.36,1);
}
.pillar-card:hover { transform: translateY(-1px); }
.pillar-head { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--text-muted); }
.pillar-gz {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.15;
}
.timeline-strip { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.pill-btn {
  border: 0.5px solid var(--hairline);
  background: var(--card-strong);
  color: var(--text-secondary);
  border-radius: 9px;
  padding: 6px 10px;
  font-size: 12px;
  cursor: pointer;
  display: inline-flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  font-variant-numeric: tabular-nums;
  transition: all 180ms cubic-bezier(0.22,1,0.36,1);
}
.pill-btn:hover { border-color: var(--accent); color: var(--text); }
.pill-btn[aria-selected="true"] {
  background: var(--accent);
  color: #fff;
  border-color: transparent;
  box-shadow: 0 3px 10px -2px var(--accent-ring);
}
.pill-btn[aria-selected="true"] .pill-sub { color: rgba(255,255,255,0.85); }
.pill-sub { font-size: 10.5px; color: var(--text-muted); }
.pill-btn.is-active-range { border-color: var(--accent-ring); }

/* 运程结构联动时间轴（非吉凶打分：仅展示大运边界、流年干支十神、岁运关系计数与紫微流年四化点） */
.year-timeline-track {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 12px;
}
@media (max-width: 1020px) { .year-timeline-track { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 680px) { .year-timeline-track { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.year-node {
  position: relative;
  text-align: left;
  border: 0.5px solid var(--hairline);
  background: var(--card-strong);
  color: var(--text);
  border-radius: 11px;
  padding: 8px 10px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-variant-numeric: tabular-nums;
  box-shadow: var(--shadow-card), inset 0 1px 0 var(--top-highlight);
  transition: transform 160ms cubic-bezier(0.22,1,0.36,1), border-color 160ms ease, box-shadow 160ms ease;
}
.year-node:hover { transform: translateY(-1px); border-color: var(--accent); }
.year-node[aria-selected="true"] {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-ring), var(--shadow-card);
  background: linear-gradient(180deg, var(--accent-soft) 0%, var(--card-strong) 100%);
}
.year-node.is-transition::before {
  content: "";
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2.5px;
  border-radius: 11px 11px 0 0;
  background: var(--warn-border);
}
.year-node-top { display: flex; justify-content: space-between; align-items: baseline; gap: 4px; }
.year-node-yr { font-size: 12px; font-weight: 700; color: var(--text-muted); }
.year-node-gz { font-size: 16px; font-weight: 700; letter-spacing: -0.02em; }
.year-node-meta { font-size: 11px; color: var(--text-secondary); display: flex; flex-wrap: wrap; gap: 4px; }
.year-node-dots { display: flex; flex-wrap: wrap; gap: 3px; margin-top: 2px; }
.rel-pill {
  font-size: 10px;
  font-weight: 600;
  padding: 0.5px 5px;
  border-radius: 4px;
  background: var(--seg-bg);
  color: var(--text-secondary);
}
.rel-pill.is-warn { background: var(--warn-bg); color: var(--warn-text); }
.rel-pill.is-accent { background: var(--accent-soft); color: var(--accent); }

/* 4x4 紫微传统方盘 */
.zw-layout { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(280px, 0.85fr); gap: 14px; align-items: start; }
.zw-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  grid-template-rows: repeat(4, minmax(126px, auto));
  gap: 7px;
}
.palace-cell {
  position: relative;
  text-align: left;
  background: var(--card-strong);
  border: 0.5px solid var(--hairline);
  border-radius: 11px;
  padding: 8px 9px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 5px;
  cursor: pointer;
  color: var(--text);
  box-shadow: var(--shadow-card), inset 0 1px 0 var(--top-highlight);
  transition: transform 160ms cubic-bezier(0.22,1,0.36,1), box-shadow 180ms ease, border-color 180ms ease;
}
.palace-cell:hover { transform: scale(1.015); border-color: var(--hairline-strong); }
.palace-cell.is-selected {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-ring), var(--shadow-card);
}
.palace-cell.is-opposite {
  border-color: var(--opp-ring);
  box-shadow: 0 0 0 2px var(--opp-ring);
}
.palace-cell.is-trine {
  border-color: var(--trine-ring);
  box-shadow: 0 0 0 1.5px var(--trine-ring);
}
.palace-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 4px; }
.palace-stars { display: flex; flex-direction: column; gap: 2px; min-height: 44px; }
.star-major { font-size: 12.5px; font-weight: 650; line-height: 1.25; }
.star-minor { font-size: 10.5px; color: var(--text-muted); line-height: 1.25; }
.star-empty { font-size: 11px; font-style: italic; color: var(--text-muted); }
.palace-foot {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 4px;
  border-top: 0.5px solid var(--hairline);
  padding-top: 4px;
  font-size: 11px;
}
.palace-name { font-weight: 650; font-size: 12px; }
.palace-scope-role {
  display: inline-block;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 600;
}
.palace-gz { font-variant-numeric: tabular-nums; color: var(--text-muted); font-size: 11px; }
.zw-center {
  position: relative;
  z-index: 5;
  grid-column: 2 / 4;
  grid-row: 2 / 4;
  background: var(--sidebar-bg);
  border: 0.5px solid var(--hairline);
  border-radius: 13px;
  padding: 13px 14px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
  box-shadow: inset 0 1px 0 var(--top-highlight);
}
.zw-side { display: flex; flex-direction: column; gap: 12px; }
.zw-grid-wrap { position: relative; }
.zw-fly-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 4;
  overflow: visible;
}
.zw-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
}
.zw-toolbar-right { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.mut-jump {
  border: 0.5px solid var(--hairline);
  background: var(--card-strong);
  color: var(--text);
  border-radius: 8px;
  padding: 6px 9px;
  font-size: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  text-align: left;
  transition: border-color 160ms ease, background 160ms ease, transform 120ms ease;
}
.mut-jump:hover { border-color: var(--accent); background: var(--accent-soft); }
.mut-jump:active { transform: scale(0.98); }
.mut-jump:focus-visible { outline: none; box-shadow: 0 0 0 3px var(--accent-ring); }
.claim-boundary {
  margin-top: 8px;
  padding-top: 7px;
  border-top: 0.5px solid var(--hairline);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: var(--text-muted);
}
.zw-center h3 { margin: 0; font-size: 14px; font-weight: 650; }
.legend-row { display: flex; flex-wrap: wrap; gap: 8px; font-size: 11px; color: var(--text-muted); }
.legend-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 4px; }
.report-section { display: flex; flex-direction: column; gap: 12px; }
.claim-item {
  background: var(--card-strong);
  border: 0.5px solid var(--hairline);
  border-radius: 11px;
  padding: 11px 13px;
  font-size: 13.5px;
  line-height: 1.62;
}
.claim-meta { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 7px; font-size: 11.5px; color: var(--text-muted); }
details.fold {
  border: 0.5px solid var(--hairline);
  border-radius: 10px;
  padding: 8px 12px;
  background: var(--card-strong);
}
details.fold summary { cursor: pointer; font-weight: 600; font-size: 13px; }
pre.json-box {
  margin: 8px 0 0;
  padding: 10px;
  border-radius: 8px;
  background: var(--sidebar-bg);
  font-size: 11.5px;
  overflow-x: auto;
  font-family: var(--font-mono);
}

@media (max-width: 1020px) {
  .zw-layout { grid-template-columns: 1fr; }
  .bento-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .bento-2 { grid-template-columns: 1fr; }
}
@media (max-width: 680px) {
  .viewport { padding: 10px 8px 24px; }
  .titlebar { padding: 11px 13px; }
  .traffic-lights { display: none; }
  .zw-fly-svg { display: none; }
  .zw-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: auto; }
  .zw-center { grid-column: 1 / -1; grid-row: auto; order: -1; }
  .bento-4 { grid-template-columns: 1fr; }
}

/* 单盘与完整报告的 SOTA 打印/PDF 精调 */
@media print {
  .bento-4 { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; gap: 7pt !important; }
  .bento-2 { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8pt !important; }
  .pillar-card {
    border: 0.5pt solid #d6d0c6 !important;
    border-top: 1.5pt solid #1c1917 !important;
    border-radius: 2.5pt !important;
    padding: 7pt 8pt !important;
    box-shadow: none !important;
    background: #fcfbf8 !important;
    break-inside: avoid;
  }
  .pillar-gz {
    font-family: var(--font-serif) !important;
    font-size: 21pt !important;
    letter-spacing: 0.04em !important;
    margin: 2pt 0;
  }
  .pillar-head { font-size: 7.6pt !important; }
  .timeline-strip, .year-timeline-track, .zw-toolbar, details.fold { display: none !important; }

  /* 紫微 4×4 全幅居中，飞化轨迹柔和置于中宫卡下方不压文字 */
  .zw-layout { grid-template-columns: 1fr !important; gap: 7pt !important; }
  .zw-grid-wrap { break-inside: avoid; page-break-inside: avoid; }
  .zw-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
    grid-template-rows: repeat(4, minmax(82pt, auto)) !important;
    gap: 4pt !important;
  }
  .zw-fly-svg { display: block !important; z-index: 4 !important; }
  .zw-fly-svg path { stroke-width: 1.25 !important; opacity: 0.62 !important; }
  .palace-cell {
    border: 0.5pt solid #cfc8bc !important;
    border-radius: 2.5pt !important;
    padding: 4.5pt 6pt !important;
    box-shadow: none !important;
    background: #ffffff !important;
  }
  .palace-cell.is-selected {
    border: 1pt solid #9e2a2b !important;
    background: #fdf9f7 !important;
  }
  .palace-cell.is-opposite { border: 0.9pt solid #3d4f6f !important; }
  .palace-cell.is-trine { border: 0.8pt dashed #2d6a6b !important; }
  .palace-name { font-family: var(--font-serif) !important; font-size: 8.6pt !important; }
  .star-major { font-size: 8.4pt !important; font-weight: 600 !important; }
  .star-minor { font-size: 7pt !important; }
  .star-empty { font-size: 7.2pt !important; }
  .palace-gz { font-size: 7.4pt !important; }
  .zw-center {
    position: relative !important;
    z-index: 5 !important;
    border: 0.7pt solid #b8b0a2 !important;
    border-radius: 3pt !important;
    background: #faf8f4 !important;
    padding: 7pt 8.5pt !important;
    box-shadow: none !important;
  }
  .zw-center h3 { font-family: var(--font-serif) !important; font-size: 9.8pt !important; }
  .zw-side {
    display: grid !important;
    grid-template-columns: 1.38fr 0.62fr !important;
    gap: 7pt !important;
    break-inside: avoid;
  }
  .mut-jump {
    border: 0.45pt solid #ddd7cd !important;
    border-radius: 2.5pt !important;
    padding: 3.5pt 6pt !important;
    font-size: 7.9pt !important;
    background: #fcfbf8 !important;
  }
  .print-yearly-table { font-size: 7.5pt !important; line-height: 1.4 !important; }
  .print-yearly-table th { padding: 3.5pt 5pt !important; font-size: 7.4pt !important; white-space: nowrap; }
  .print-yearly-table td { padding: 3.2pt 5pt !important; }

  /* 完整报告正文：杂志书稿排版质感 */
  .report-section { gap: 8.5pt !important; }
  .claim-item {
    background: #fcfbf9 !important;
    border: none !important;
    border-left: 1.8pt solid #9e2a2b !important;
    border-radius: 0 2.5pt 2.5pt 0 !important;
    padding: 6.5pt 9pt !important;
    font-size: 8.9pt !important;
    line-height: 1.66 !important;
    text-wrap: pretty;
    break-inside: avoid;
  }
  .claim-item.is-unresolved { border-left-color: #b45309 !important; }
  .claim-boundary {
    margin-top: 5pt !important;
    padding-top: 4pt !important;
    border-top: 0.35pt dashed #d6d0c6 !important;
    font-size: 7.5pt !important;
  }
  .claim-meta { margin-top: 3.5pt !important; gap: 4pt !important; }
  .reasoning-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 7pt !important; }
  .reasoning-card { break-inside: avoid; }
  .reasoning-card:last-child:nth-child(odd) { grid-column: 1 / -1; }
  .footer { margin-top: 4pt !important; padding-top: 5pt !important; }
}
`;
