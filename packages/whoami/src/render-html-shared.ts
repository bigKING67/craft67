export const OFFLINE_CSP =
  "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:;";

export function escapeHtml(input: string): string {
  return input
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function safeJsonForHtml(value: unknown): string {
  return JSON.stringify(value).replace(/[<>&\u2028\u2029]/gu, (ch) => {
    switch (ch) {
      case "<":
        return "\\u003c";
      case ">":
        return "\\u003e";
      case "&":
        return "\\u0026";
      case "\u2028":
        return "\\u2028";
      case "\u2029":
        return "\\u2029";
      default:
        return ch;
    }
  });
}

/**
 * 屏幕端 macOS Sequoia Vibrancy 视觉基座 + 打印/PDF 端东亚人文典籍出版级排印系统。
 * 单盘检视器（render-html）与双盘对照（render-pair-html）共用同一设计基座与纸面排印规范。
 */
export const SHARED_BASE_CSS = `
:root {
  color-scheme: light dark;
  --font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  --font-serif: "Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC", "PingFang SC", Georgia, serif;
  --font-mono: ui-monospace, "SF Mono", Menlo, Monaco, monospace;
  --desktop-bg: radial-gradient(circle at 18% 12%, #dfe9f7 0%, #eef2f7 42%, #e6eaf2 100%);
  --window-bg: rgba(255, 255, 255, 0.8);
  --sidebar-bg: rgba(244, 246, 250, 0.66);
  --card-bg: rgba(255, 255, 255, 0.64);
  --card-strong: rgba(255, 255, 255, 0.88);
  --popover-bg: rgba(255, 255, 255, 0.92);
  --seg-bg: rgba(118, 118, 128, 0.12);
  --seg-active: #ffffff;
  --hairline: rgba(0, 0, 0, 0.08);
  --hairline-strong: rgba(0, 0, 0, 0.15);
  --top-highlight: rgba(255, 255, 255, 0.56);
  --text: #1d1d1f;
  --text-secondary: #515154;
  --text-muted: #6e6e73;
  --accent: #007aff;
  --accent-soft: rgba(0, 122, 255, 0.12);
  --accent-ring: rgba(0, 122, 255, 0.28);
  --opp-ring: rgba(88, 86, 214, 0.45);
  --trine-ring: rgba(48, 176, 199, 0.42);
  --warn-bg: rgba(255, 159, 10, 0.14);
  --warn-border: rgba(178, 80, 0, 0.28);
  --warn-text: #8a3d00;
  --shadow-window: 0 0 0 0.5px rgba(0,0,0,0.12), 0 18px 46px -12px rgba(0,0,0,0.18), 0 4px 12px rgba(0,0,0,0.06);
  --shadow-card: 0 0 0 0.5px rgba(0,0,0,0.07), 0 4px 14px -4px rgba(0,0,0,0.07);
  --el-wood: #1f7a37; --el-wood-bg: rgba(36, 138, 61, 0.12);
  --el-fire: #c4141f; --el-fire-bg: rgba(215, 0, 21, 0.11);
  --el-earth: #9a4700; --el-earth-bg: rgba(178, 80, 0, 0.12);
  --el-metal: #48484a; --el-metal-bg: rgba(99, 99, 102, 0.13);
  --el-water: #005bb5; --el-water-bg: rgba(0, 113, 227, 0.12);
  --mut-lu: #1f7a37; --mut-quan: #7d2ae8; --mut-ke: #0066cc; --mut-ji: #c4141f;
}
html[data-theme="dark"] {
  --desktop-bg: radial-gradient(circle at 18% 12%, #1b2434 0%, #14171f 48%, #0f1117 100%);
  --window-bg: rgba(40, 40, 44, 0.74);
  --sidebar-bg: rgba(30, 30, 34, 0.66);
  --card-bg: rgba(36, 36, 40, 0.6);
  --card-strong: rgba(46, 46, 52, 0.84);
  --popover-bg: rgba(50, 50, 56, 0.92);
  --seg-bg: rgba(255, 255, 255, 0.1);
  --seg-active: rgba(108, 108, 116, 0.72);
  --hairline: rgba(255, 255, 255, 0.11);
  --hairline-strong: rgba(255, 255, 255, 0.18);
  --top-highlight: rgba(255, 255, 255, 0.16);
  --text: #f5f5f7;
  --text-secondary: #d1d1d6;
  --text-muted: #98989f;
  --accent: #0a84ff;
  --accent-soft: rgba(10, 132, 255, 0.2);
  --accent-ring: rgba(10, 132, 255, 0.4);
  --opp-ring: rgba(125, 122, 255, 0.6);
  --trine-ring: rgba(64, 200, 224, 0.52);
  --warn-bg: rgba(255, 159, 10, 0.16);
  --warn-border: rgba(255, 159, 10, 0.36);
  --warn-text: #ffd08a;
  --shadow-window: 0 0 0 0.5px rgba(255,255,255,0.14), 0 24px 54px -10px rgba(0,0,0,0.58);
  --shadow-card: 0 0 0 0.5px rgba(255,255,255,0.1), 0 8px 22px -6px rgba(0,0,0,0.38);
  --el-wood: #32d74b; --el-wood-bg: rgba(50, 215, 75, 0.15);
  --el-fire: #ff6961; --el-fire-bg: rgba(255, 69, 58, 0.16);
  --el-earth: #ffb340; --el-earth-bg: rgba(255, 159, 10, 0.16);
  --el-metal: #d1d1d6; --el-metal-bg: rgba(174, 174, 178, 0.16);
  --el-water: #5ac8fa; --el-water-bg: rgba(10, 132, 255, 0.18);
  --mut-lu: #32d74b; --mut-quan: #bf5af2; --mut-ke: #64d2ff; --mut-ji: #ff6961;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  min-height: 100%;
  font-family: var(--font-sans);
  -webkit-font-smoothing: antialiased;
  color: var(--text);
  background: var(--desktop-bg);
  line-height: 1.5;
}
.viewport {
  max-width: 1320px;
  margin: 0 auto;
  padding: 20px 16px 36px;
}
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
.window::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0.015;
  background-image: repeating-radial-gradient(circle at 0 0, rgba(128,128,128,0.8) 0, rgba(128,128,128,0) 2px);
  background-size: 4px 4px;
}
.titlebar {
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 18px;
  background: var(--sidebar-bg);
  backdrop-filter: blur(28px) saturate(150%);
  -webkit-backdrop-filter: blur(28px) saturate(150%);
  border-bottom: 0.5px solid var(--hairline);
}
.titlebar-left { display: flex; align-items: center; gap: 14px; min-width: 0; }
.traffic-lights { display: flex; gap: 8px; flex-shrink: 0; }
.tl {
  width: 12px; height: 12px; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 9px; font-weight: 700; color: transparent;
  box-shadow: inset 0 0 0 0.5px rgba(0,0,0,0.18);
  transition: color 150ms ease;
  user-select: none;
}
.traffic-lights:hover .tl { color: rgba(0,0,0,0.55); }
.tl-red { background: #ff5f57; }
.tl-yellow { background: #febc2e; }
.tl-green { background: #28c840; }
.title-meta h1 {
  margin: 0;
  font-size: 16px;
  font-weight: 650;
  letter-spacing: -0.02em;
}
.title-sub {
  font-size: 12px;
  color: var(--text-muted);
  letter-spacing: 0.01em;
  font-variant-numeric: tabular-nums;
}
.titlebar-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.segmented {
  display: inline-flex;
  background: var(--seg-bg);
  border-radius: 9px;
  padding: 2px;
  gap: 2px;
  box-shadow: inset 0 1px 1px rgba(0,0,0,0.05);
}
.seg-btn {
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  font-weight: 550;
  padding: 5px 11px;
  border-radius: 7px;
  cursor: pointer;
  transition: background 180ms cubic-bezier(0.22,1,0.36,1), color 180ms ease, transform 120ms ease, box-shadow 180ms ease;
  white-space: nowrap;
}
.seg-btn:hover { color: var(--text); }
.seg-btn:active { transform: scale(0.96); }
.seg-btn[aria-selected="true"] {
  background: var(--seg-active);
  color: var(--text);
  box-shadow: 0 1px 3px rgba(0,0,0,0.12), inset 0 0.5px 0 var(--top-highlight);
}
.action-btn {
  border: 0.5px solid var(--hairline-strong);
  background: linear-gradient(180deg, var(--card-strong) 0%, var(--card-bg) 100%);
  color: var(--text);
  font-size: 12.5px;
  font-weight: 600;
  padding: 6px 12px;
  border-radius: 8px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06), inset 0 0.5px 0 var(--top-highlight);
  transition: transform 120ms ease, border-color 160ms ease, background 160ms ease;
  white-space: nowrap;
}
.action-btn:hover { border-color: var(--accent); color: var(--accent); }
.action-btn:active { transform: scale(0.96); }
.seg-btn:focus-visible, .action-btn:focus-visible, .palace-cell:focus-visible, .pill-btn:focus-visible, .year-node:focus-visible, .fly-row-btn:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3.5px var(--accent-ring);
}
.content {
  position: relative;
  z-index: 1;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.banner-warn {
  background: var(--warn-bg);
  border: 0.5px solid var(--warn-border);
  color: var(--warn-text);
  border-radius: 12px;
  padding: 11px 14px;
  font-size: 12.5px;
  box-shadow: inset 0 1px 0 var(--top-highlight);
}
.banner-warn strong { font-weight: 650; }
.card {
  background: var(--card-bg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-radius: 14px;
  border: 0.5px solid var(--hairline);
  box-shadow: var(--shadow-card), inset 0 1px 0 0 var(--top-highlight);
  padding: 15px 16px;
}
.card-title {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 650;
  letter-spacing: -0.01em;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 10px;
}
.subtle { font-size: 12px; font-weight: 500; color: var(--text-muted); }
.tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border-radius: 6px;
  font-size: 11.5px;
  font-weight: 550;
  border: 0.5px solid var(--hairline);
  background: var(--seg-bg);
  color: var(--text-secondary);
}
.tag-accent { background: var(--accent-soft); color: var(--accent); border-color: transparent; }
.tag-warn { background: var(--warn-bg); color: var(--warn-text); border-color: var(--warn-border); }
.el-木 { color: var(--el-wood); }
.el-火 { color: var(--el-fire); }
.el-土 { color: var(--el-earth); }
.el-金 { color: var(--el-metal); }
.el-水 { color: var(--el-water); }
.bg-木 { background: var(--el-wood-bg); color: var(--el-wood); border-color: transparent; }
.bg-火 { background: var(--el-fire-bg); color: var(--el-fire); border-color: transparent; }
.bg-土 { background: var(--el-earth-bg); color: var(--el-earth); border-color: transparent; }
.bg-金 { background: var(--el-metal-bg); color: var(--el-metal); border-color: transparent; }
.bg-水 { background: var(--el-water-bg); color: var(--el-water); border-color: transparent; }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.kv-list { display: grid; grid-template-columns: auto 1fr; gap: 5px 12px; font-size: 12.5px; }
.kv-k { color: var(--text-muted); white-space: nowrap; }
.kv-v { color: var(--text); word-break: break-word; }
.mut-badge {
  display: inline-block;
  font-size: 10px;
  font-weight: 700;
  padding: 0 4.5px;
  border-radius: 4px;
  margin-left: 3px;
  color: #fff;
  vertical-align: 1px;
}
.mut-禄 { background: var(--mut-lu); }
.mut-权 { background: var(--mut-quan); }
.mut-科 { background: var(--mut-ke); }
.mut-忌 { background: var(--mut-ji); }
.data-table { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }
.data-table th, .data-table td {
  text-align: left;
  padding: 7px 8px;
  border-bottom: 0.5px solid var(--hairline);
  vertical-align: top;
}
.data-table th { color: var(--text-muted); font-weight: 600; font-size: 11.5px; }
.data-table tbody tr:nth-child(even) { background: rgba(128,128,128,0.035); }
.footer {
  padding: 12px 18px;
  border-top: 0.5px solid var(--hairline);
  background: var(--sidebar-bg);
  font-size: 11.5px;
  color: var(--text-muted);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
}

/* 屏幕隐藏、仅在出版级 PDF / 打印中呈现的典籍版头、章节分隔与完整归档表 */
.print-only,
.print-masthead,
.print-chapter { display: none; }
.view-pane { display: flex; flex-direction: column; gap: 14px; }
.view-pane.is-hidden-screen { display: none; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}

/* ============================================================================
   SOTA 出版级打印与 PDF 排印系统（东亚人文典籍风 × 瑞士精密信息设计）
   ============================================================================ */
@page {
  size: A4 portrait;
  margin: 15mm 14mm 17mm 14mm;
  @top-left {
    content: "WHOAMI · 确定性排盘与条件性结构档案";
    font-family: "Songti SC", "STSong", "Noto Serif CJK SC", "PingFang SC", serif;
    font-size: 7.5pt;
    letter-spacing: 0.09em;
    color: #78716c;
    border-bottom: 0.4pt solid #e4dfd7;
    padding-bottom: 3pt;
    margin-bottom: 6pt;
    vertical-align: bottom;
  }
  @top-right {
    content: "OFFLINE DETERMINISTIC ARCHIVE";
    font-family: -apple-system, "SF Pro Text", "PingFang SC", sans-serif;
    font-size: 6.5pt;
    letter-spacing: 0.12em;
    color: #a8a29e;
    border-bottom: 0.4pt solid #e4dfd7;
    padding-bottom: 3pt;
    margin-bottom: 6pt;
    vertical-align: bottom;
  }
  @bottom-left {
    content: "传统框架下的条件性结构线索 · 不构成现实事件预测保证";
    font-family: -apple-system, "PingFang SC", sans-serif;
    font-size: 7pt;
    color: #78716c;
    border-top: 0.4pt solid #e4dfd7;
    padding-top: 4pt;
    vertical-align: top;
  }
  @bottom-right {
    content: "第 " counter(page) " 页 / 共 " counter(pages) " 页";
    font-family: "Songti SC", "STSong", "PingFang SC", serif;
    font-size: 7.5pt;
    color: #57534e;
    border-top: 0.4pt solid #e4dfd7;
    padding-top: 4pt;
    vertical-align: top;
  }
}
@page :first {
  margin-top: 13mm;
  @top-left { content: none; border: none; }
  @top-right { content: none; border: none; }
}

@media print {
  :root, html[data-theme="dark"], html[data-theme="light"] {
    color-scheme: light !important;
    --desktop-bg: #ffffff !important;
    --window-bg: #ffffff !important;
    --sidebar-bg: #faf8f4 !important;
    --card-bg: #ffffff !important;
    --card-strong: #fcfbf9 !important;
    --seg-bg: #f4f1eb !important;
    --seg-active: #ffffff !important;
    --hairline: #ddd7cd !important;
    --hairline-strong: #bdb5a8 !important;
    --top-highlight: transparent !important;
    --text: #1c1917 !important;
    --text-secondary: #44403c !important;
    --text-muted: #78716c !important;
    --accent: #9e2a2b !important;
    --accent-soft: #f9efee !important;
    --accent-ring: rgba(158, 42, 43, 0.25) !important;
    --opp-ring: #3d4f6f !important;
    --trine-ring: #2d6a6b !important;
    --warn-bg: #fbf6ec !important;
    --warn-border: #d9b882 !important;
    --warn-text: #7c4a0a !important;
    --shadow-window: none !important;
    --shadow-card: none !important;
    /* 纸面矿石色系：高对比、雅致耐看 */
    --el-wood: #1b5e36 !important; --el-wood-bg: #eef6f0 !important;
    --el-fire: #9e2a2b !important; --el-fire-bg: #faefef !important;
    --el-earth: #854d0e !important; --el-earth-bg: #f9f3e6 !important;
    --el-metal: #44464a !important; --el-metal-bg: #f1f2f4 !important;
    --el-water: #174c80 !important; --el-water-bg: #edf3f9 !important;
    --mut-lu: #1b5e36 !important; --mut-quan: #6b2d8a !important;
    --mut-ke: #174c80 !important; --mut-ji: #9e2a2b !important;
  }
  * {
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }
  html, body {
    background: #ffffff !important;
    color: #1c1917 !important;
    font-size: 9.2pt !important;
    line-height: 1.58 !important;
    orphans: 3;
    widows: 3;
  }
  .viewport { max-width: none !important; padding: 0 !important; margin: 0 !important; }
  .window {
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    overflow: visible !important;
    background: #ffffff !important;
  }
  .window::before { display: none !important; }
  .titlebar, .print-hide { display: none !important; }
  .content { padding: 0 !important; gap: 10pt !important; }
  .view-pane.is-hidden-screen { display: flex !important; }
  .print-only { display: block !important; }

  /* 典籍出版版头 + 朱砂方印 */
  .print-masthead {
    display: block !important;
    border-top: 2pt solid #1c1917;
    padding-top: 2.5pt;
    margin-bottom: 8pt;
    break-inside: avoid;
  }
  .print-masthead-inner {
    border-top: 0.5pt solid #a8a29e;
    border-bottom: 0.6pt solid #d6d0c6;
    padding: 9pt 0 8pt;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 14pt;
  }
  .print-kicker {
    font-family: var(--font-sans);
    font-size: 7pt;
    font-weight: 600;
    letter-spacing: 0.14em;
    color: #78716c;
    text-transform: uppercase;
    margin-bottom: 3pt;
  }
  .print-title {
    margin: 0;
    font-family: var(--font-serif);
    font-size: 18pt;
    font-weight: 700;
    line-height: 1.24;
    letter-spacing: 0.01em;
    color: #1c1917;
  }
  .print-meta-line {
    margin-top: 5pt;
    font-size: 8.2pt;
    color: #57534e;
    font-variant-numeric: tabular-nums;
  }
  .print-seal {
    flex-shrink: 0;
    width: 34pt;
    height: 34pt;
    border: 1.35pt solid #9e2a2b;
    border-radius: 2.5pt;
    background: #fdfaf7;
    color: #9e2a2b;
    font-family: var(--font-serif);
    font-size: 9.5pt;
    font-weight: 700;
    line-height: 1.15;
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    place-items: center;
    padding: 2pt;
    box-shadow: inset 0 0 0 0.4pt rgba(158, 42, 43, 0.35);
  }
  .print-boundary-note {
    margin-top: 6pt;
    padding: 5pt 8pt;
    background: #faf8f4;
    border-left: 2pt solid #9e2a2b;
    font-size: 7.8pt;
    color: #57534e;
    line-height: 1.5;
  }

  /* 章节大标 */
  .print-chapter {
    display: flex !important;
    align-items: baseline;
    justify-content: space-between;
    gap: 10pt;
    border-bottom: 1.1pt solid #1c1917;
    padding-bottom: 3.5pt;
    margin: 4pt 0 2pt;
    break-after: avoid;
  }
  .print-chapter h2 {
    margin: 0;
    font-family: var(--font-serif);
    font-size: 12.5pt;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #1c1917;
  }
  .print-chapter span {
    font-size: 7.5pt;
    letter-spacing: 0.08em;
    color: #78716c;
    text-transform: uppercase;
  }
  .print-page-break { break-before: page; page-break-before: always; }

  /* 卡片与表格纸面化 */
  .card {
    background: #ffffff !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    border: 0.5pt solid #ddd7cd !important;
    border-radius: 3.5pt !important;
    box-shadow: none !important;
    padding: 8.5pt 10.5pt !important;
  }
  .card-title {
    font-family: var(--font-serif);
    font-size: 10.5pt !important;
    font-weight: 700 !important;
    color: #1c1917 !important;
    border-bottom: 0.45pt solid #e7e1d7;
    padding-bottom: 3.5pt;
    margin: 0 0 7pt !important;
    break-after: avoid;
  }
  .subtle { font-size: 7.8pt !important; color: #78716c !important; font-family: var(--font-sans); font-weight: 400; }
  .banner-warn {
    border-radius: 3pt !important;
    padding: 6pt 9pt !important;
    font-size: 8pt !important;
    border: 0.5pt solid #d9b882 !important;
    border-left: 2pt solid #b45309 !important;
    background: #fbf6ec !important;
    box-shadow: none !important;
    break-inside: avoid;
  }
  .tag {
    font-size: 7.6pt !important;
    padding: 1.2pt 4.5pt !important;
    border-radius: 2.5pt !important;
    border-width: 0.4pt !important;
  }
  .mut-badge { font-size: 7.2pt !important; padding: 0.5pt 3.5pt !important; border-radius: 2pt !important; }
  .kv-list { gap: 3.5pt 10pt !important; font-size: 8.4pt !important; }
  .kv-k { color: #78716c !important; font-weight: 600; }
  .data-table { font-size: 8.2pt !important; }
  .data-table thead { display: table-header-group; }
  .data-table tr { break-inside: avoid; }
  .data-table th {
    background: #f6f3ed !important;
    color: #44403c !important;
    font-size: 7.8pt !important;
    border-top: 0.6pt solid #1c1917 !important;
    border-bottom: 0.6pt solid #a8a29e !important;
    padding: 4.5pt 6pt !important;
  }
  .data-table td {
    padding: 4.5pt 6pt !important;
    border-bottom: 0.4pt solid #e7e1d7 !important;
  }
  .data-table tbody tr:nth-child(even) { background: #fcfbf8 !important; }
  .footer {
    margin-top: 8pt;
    padding: 7pt 0 0 !important;
    background: transparent !important;
    border-top: 0.6pt solid #1c1917 !important;
    font-size: 7.5pt !important;
    color: #57534e !important;
    break-inside: avoid;
  }
}
`;
