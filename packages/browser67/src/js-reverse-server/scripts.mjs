import { pageEval } from "./tmwd-adapter.mjs";
import {
  COMMON_KEYWORDS,
  asArray,
} from "./utils.mjs";

async function handleListScripts(args, runtimeOptions = {}) {
  const result = await pageEval(args, `
    return Array.from(document.scripts).map((script, index) => ({
      id: script.src ? 'src:' + index : 'inline:' + index,
      index,
      src: script.src || '',
      inline: !script.src,
      length: (script.textContent || '').length,
      preview: (script.textContent || '').slice(0, 240)
    }));
  `, {}, runtimeOptions);
  return { ok: true, transport: result.transport, page: result.page, scripts: result.value };
}

async function handleGetScriptSource(args, runtimeOptions = {}) {
  const scriptId = String(args?.script_id ?? "").trim();
  const sourceUrl = String(args?.source_url ?? "").trim();
  const result = await pageEval(args, `
    const scriptId = input.scriptId;
    const sourceUrl = input.sourceUrl;
    const scripts = Array.from(document.scripts);
    let script = null;
    if (sourceUrl) script = scripts.find((item) => item.src === sourceUrl);
    if (!script && scriptId) {
      const index = Number(String(scriptId).split(':').pop());
      if (Number.isFinite(index)) script = scripts[index];
    }
    if (!script) return { ok: false, error: 'script not found' };
    if (!script.src) return { ok: true, id: scriptId, source_url: '', source: script.textContent || '', inline: true };
    try {
      const res = await fetch(script.src, { credentials: 'include', cache: 'force-cache' });
      const text = await res.text();
      return { ok: true, id: scriptId, source_url: script.src, source: text, inline: false, status: res.status };
    } catch (error) {
      return { ok: false, id: scriptId, source_url: script.src, inline: false, error: error.message || String(error) };
    }
  `, { scriptId, sourceUrl }, runtimeOptions);
  return { ok: result.value?.ok !== false, transport: result.transport, page: result.page, ...result.value };
}

async function scriptSources(args, limit = 80, runtimeOptions = {}) {
  const result = await pageEval(args, `
    const scripts = Array.from(document.scripts).slice(0, input.limit);
    return await Promise.all(scripts.map(async (script, index) => {
      if (!script.src) {
        return { id: 'inline:' + index, source_url: '', inline: true, source: script.textContent || '' };
      }
      try {
        const res = await fetch(script.src, { credentials: 'include', cache: 'force-cache' });
        const text = await res.text();
        return { id: 'src:' + index, source_url: script.src, inline: false, source: text, status: res.status };
      } catch (error) {
        return { id: 'src:' + index, source_url: script.src, inline: false, source: '', error: error.message || String(error) };
      }
    }));
  `, { limit }, runtimeOptions);
  return {
    transport: result.transport,
    page: result.page,
    rows: Array.isArray(result.value) ? result.value : [],
  };
}

async function handleSearchInScripts(args, runtimeOptions = {}) {
  const keywords = asArray(args?.keywords).length > 0 ? asArray(args.keywords) : COMMON_KEYWORDS;
  const pattern = String(args?.pattern ?? "").trim();
  const regex = pattern
    ? new RegExp(pattern, "i")
    : new RegExp(keywords.map((item) => item.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|"), "i");
  const limit = Math.max(0, Number(args?.script_limit ?? 80));
  const maxRecords = Math.max(0, Number(args?.max_records ?? 200));
  const result = await pageEval(args, `
    const clipText = (value, max) => {
      const text = String(value ?? '');
      return text.length <= max
        ? text
        : text.slice(0, max) + '\\n...[truncated ' + String(text.length - max) + ' chars]';
    };
    const regex = new RegExp(input.regexSource, input.regexFlags);
    const scripts = Array.from(document.scripts).slice(0, input.limit);
    const rows = await Promise.all(scripts.map(async (script, index) => {
      if (!script.src) {
        return { id: 'inline:' + index, source_url: '', source: script.textContent || '' };
      }
      try {
        const res = await fetch(script.src, { credentials: 'include', cache: 'force-cache' });
        const text = await res.text();
        return { id: 'src:' + index, source_url: script.src, source: text };
      } catch {
        return { id: 'src:' + index, source_url: script.src, source: '' };
      }
    }));
    const matches = [];
    const maxRecords = input.maxRecords;
    for (let r = 0; r < rows.length && matches.length < maxRecords; r += 1) {
      const row = rows[r];
      const source = String(row.source || '');
      if (!source || !regex.test(source)) continue;
      const lines = source.split(/\\r?\\n/);
      for (let i = 0; i < lines.length && matches.length < maxRecords; i += 1) {
        if (regex.test(lines[i])) {
          matches.push({
            script_id: row.id,
            source_url: row.source_url,
            line: i + 1,
            text: clipText(lines[i].trim(), 500),
          });
        }
      }
    }
    return matches;
  `, {
    limit,
    maxRecords,
    regexSource: regex.source,
    regexFlags: regex.flags,
  }, runtimeOptions);
  return {
    ok: true,
    transport: result.transport,
    page: result.page,
    keywords,
    pattern,
    matches: Array.isArray(result.value) ? result.value : [],
  };
}

async function handleFindInScript(args, runtimeOptions = {}) {
  const needle = String(args?.pattern ?? args?.keywords ?? "").trim();
  if (!needle) {
    const source = await handleGetScriptSource(args, runtimeOptions);
    return { ok: false, error: source.error ?? "pattern is required", source };
  }
  const scriptId = String(args?.script_id ?? "").trim();
  const sourceUrl = String(args?.source_url ?? "").trim();
  const result = await pageEval(args, `
    const clipText = (value, max) => {
      const text = String(value ?? '');
      return text.length <= max
        ? text
        : text.slice(0, max) + '\\n...[truncated ' + String(text.length - max) + ' chars]';
    };
    const scriptId = input.scriptId;
    const sourceUrl = input.sourceUrl;
    const needle = input.needle;
    const scripts = Array.from(document.scripts);
    let script = null;
    if (sourceUrl) script = scripts.find((item) => item.src === sourceUrl);
    if (!script && scriptId) {
      const index = Number(String(scriptId).split(':').pop());
      if (Number.isFinite(index)) script = scripts[index];
    }
    if (!script) return { ok: false, error: 'script not found' };
    let text = '';
    let resolvedUrl = '';
    let inline = true;
    if (!script.src) {
      text = script.textContent || '';
    } else {
      resolvedUrl = script.src;
      inline = false;
      try {
        const res = await fetch(script.src, { credentials: 'include', cache: 'force-cache' });
        text = await res.text();
      } catch (error) {
        return { ok: false, id: scriptId, source_url: resolvedUrl, inline, error: error.message || String(error) };
      }
    }
    const matches = [];
    if (text.includes(needle)) {
      const lines = text.split(/\\r?\\n/);
      for (let i = 0; i < lines.length; i += 1) {
        if (lines[i].includes(needle)) {
          matches.push({ line: i + 1, text: clipText(lines[i].trim(), 500) });
        }
      }
    }
    return { ok: true, id: scriptId, source_url: resolvedUrl, matches };
  `, { scriptId, sourceUrl, needle }, runtimeOptions);
  const value = result.value && typeof result.value === "object" ? result.value : {};
  if (value.ok === false) {
    return {
      ok: false,
      error: value.error ?? "script not found",
      source: { ok: false, transport: result.transport, page: result.page, ...value },
    };
  }
  return {
    ok: true,
    script_id: value.id,
    source_url: value.source_url,
    matches: Array.isArray(value.matches) ? value.matches : [],
  };
}

export {
  handleFindInScript,
  handleGetScriptSource,
  handleListScripts,
  handleSearchInScripts,
  scriptSources,
};
