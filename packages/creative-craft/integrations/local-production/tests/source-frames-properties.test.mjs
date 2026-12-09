import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CORRECTION_SECONDS,
  TRUNCATION_FRAMES,
  TRUNCATION_SECONDS,
  compiledView,
  correctedSourceIn,
  mediaZeroProblem,
  parseFrameRate,
  probedFrameRate,
  truncatedFrame,
} from '../source-frames.mjs';

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function exactDecimalRational(value) {
  const s = String(value);
  const m = /^(\d+)(?:\.(\d+))?(?:e([+-]\d+))?$/.exec(s);
  assert.ok(m, `unexpected number formatting: ${s}`);
  const digits = BigInt(`${m[1]}${m[2] ?? ''}`);
  const exp = Number(m[3] ?? 0) - (m[2]?.length ?? 0);
  if (exp >= 0) return { p: digits * (10n ** BigInt(exp)), q: 1n };
  return { p: digits, q: 10n ** BigInt(-exp) };
}

function oracleTruncatedFrame(seconds, frameRate) {
  const { num, den } = parseFrameRate(frameRate);
  const { p, q } = exactDecimalRational(seconds);
  // Find smallest integer frame k such that k * den / num > p / q
  // i.e. k > (p * num) / (q * den)
  const prod = p * num;
  const denom = q * den;
  if (prod % denom === 0n) return null; // exact frame start
  const k = prod / denom + 1n;
  // Exact distance in seconds: delta_s = k * den / num - p / q = (k * den * q - p * num) / (num * q)
  const deltaNum = k * den * q - p * num;
  const deltaDen = num * q;
  // Exact distance in frames: delta_f = delta_s * num / den = (k * den * q - p * num) / (den * q)
  const frameDistNum = deltaNum;
  const frameDistDen = den * q;
  const withinSeconds = deltaNum * TRUNCATION_SECONDS.den <= TRUNCATION_SECONDS.num * deltaDen;
  const strictlyUnderFrames = frameDistNum * TRUNCATION_FRAMES.den < TRUNCATION_FRAMES.num * frameDistDen;
  return withinSeconds && strictlyUnderFrames ? Number(k) : null;
}

const RATES = ['24/1', '25/1', '30/1', '50/1', '60/1', '120/1', '24000/1001', '30000/1001', '60000/1001'];

test('seeded Mulberry32 BigInt rational oracle for truncatedFrame, shift bound, and correctedSourceIn idempotency', () => {
  const rng = mulberry32(20261209);
  let correctedCount = 0;

  for (let i = 0; i < 400; i += 1) {
    const rate = RATES[Math.floor(rng() * RATES.length)];
    const { num, den } = parseFrameRate(rate);
    const frame = Math.floor(rng() * 5000) + 1;
    const frameStart = (frame * Number(den)) / Number(num);

    // Probe near-frame-start truncations, boundary values, and interior points
    const mode = i % 5;
    let candidate;
    if (mode === 0) {
      // Decimal truncation to 2..6 fractional digits
      const places = 2 + Math.floor(rng() * 5);
      const scale = 10 ** places;
      candidate = Math.floor(frameStart * scale) / scale;
    } else if (mode === 1) {
      // Tiny epsilon below frame start (within truncation window)
      const eps = (1 + Math.floor(rng() * 1990)) / 1e6; // 1us .. 1.99ms
      candidate = Math.max(0, Number((frameStart - eps).toFixed(7)));
    } else if (mode === 2) {
      // Just outside 2ms window
      const eps = (2001 + Math.floor(rng() * 3000)) / 1e6;
      candidate = Math.max(0, Number((frameStart - eps).toFixed(7)));
    } else if (mode === 3) {
      // Mid-frame interior
      candidate = Number((frameStart + 0.5 * Number(den) / Number(num)).toFixed(6));
    } else {
      // Random non-negative decimal
      candidate = Number((rng() * 120).toFixed(4));
    }

    const expected = oracleTruncatedFrame(candidate, rate);
    const actual = truncatedFrame(candidate, rate);
    assert.equal(actual, expected, `iter=${i} rate=${rate} candidate=${candidate}`);

    const fix = correctedSourceIn(candidate, rate);
    if (expected === null) {
      assert.equal(fix, null, `iter=${i} rate=${rate} candidate=${candidate}`);
    } else {
      correctedCount += 1;
      assert.ok(fix !== null);
      assert.equal(fix.frame, expected);

      // Shift bound invariant: 0 < shift <= min(2ms, 0.1 frame) + 0.1ms + rounding epsilon
      const maxGap = Math.min(0.002, 0.1 * Number(den) / Number(num));
      const shift = fix.seconds - candidate;
      assert.ok(shift > 0, `expected positive shift, got ${shift}`);
      assert.ok(
        shift <= maxGap + CORRECTION_SECONDS + 1e-9,
        `shift ${shift} exceeded bound for rate=${rate} candidate=${candidate}`,
      );

      // Idempotency invariant: correcting an already-corrected in-point is a no-op
      assert.equal(
        truncatedFrame(fix.seconds, rate),
        null,
        `corrected in-point ${fix.seconds} at ${rate} must not trigger another correction`,
      );
      assert.equal(correctedSourceIn(fix.seconds, rate), null);
    }
  }
  assert.ok(correctedCount >= 80, `expected broad coverage of corrected cases, got ${correctedCount}`);
});

test('seeded compiledView idempotency (same-reference and deep-cloned) and audio-track non-mutation', () => {
  const rng = mulberry32(20261210);
  for (let trial = 0; trial < 40; trial += 1) {
    const rate = RATES[Math.floor(rng() * RATES.length)];
    const { num, den } = parseFrameRate(rate);
    const items = [];
    for (let j = 0; j < 6; j += 1) {
      const k = Math.floor(rng() * 600) + 1;
      const truncated = Math.floor(((k * Number(den)) / Number(num)) * 1000) / 1000;
      const isVideo = j % 2 === 0;
      items.push({
        id: `item-${j}`,
        track_id: isVideo ? 'v1' : 'a1',
        kind: 'media',
        asset_id: 'clip',
        start_frame: j * 30,
        frames: 30,
        source_in_seconds: truncated,
        volume: isVideo ? 0 : 1,
      });
    }
    const doc = {
      canvas: { width: 1080, height: 1920, fps: 30 },
      assets: [{ id: 'clip', frame_rate: rate, duration: 120 }],
      tracks: [
        { id: 'v1', kind: 'video', locked: false },
        { id: 'a1', kind: 'audio', locked: false },
      ],
      items,
    };
    const snapshot = structuredClone(doc);
    const view1 = compiledView(doc);
    // Input doc is never mutated
    assert.deepEqual(doc, snapshot);
    // Same-reference idempotency
    assert.equal(compiledView(view1), view1);
    // Value idempotency even after stripping WeakSet identity via structuredClone
    const view2 = compiledView(structuredClone(view1));
    assert.deepEqual(
      view2.items.map(item => item.source_in_seconds),
      view1.items.map(item => item.source_in_seconds),
      `trial=${trial} rate=${rate}`,
    );
    // Audio-track items are never shifted
    for (const item of view1.items.filter(entry => entry.track_id === 'a1')) {
      const original = snapshot.items.find(entry => entry.id === item.id);
      assert.equal(item.source_in_seconds, original.source_in_seconds);
    }
  }
});

test('seeded mediaZeroProblem and probedFrameRate monotonicity on negative/earlier audio start_pts', () => {
  const rng = mulberry32(20261211);
  const timeBases = ['1/1000', '1/15360', '1/44100', '1/48000', '1/90000'];

  for (let i = 0; i < 120; i += 1) {
    const rate = RATES[Math.floor(rng() * RATES.length)];
    const vTb = timeBases[Math.floor(rng() * timeBases.length)];
    const aTb = timeBases[Math.floor(rng() * timeBases.length)];
    const vDen = BigInt(vTb.split('/')[1]);
    const aDen = BigInt(aTb.split('/')[1]);

    const vPts = BigInt(Math.floor(rng() * 50000)); // >= 0
    const negAudioPts = -BigInt(1 + Math.floor(rng() * 5000)); // strictly negative (< 0 <= vStart)

    const videoStream = {
      codec_type: 'video',
      r_frame_rate: rate,
      avg_frame_rate: rate,
      time_base: vTb,
      start_pts: Number(vPts),
    };
    const negAudioStream = {
      codec_type: 'audio',
      r_frame_rate: '0/0',
      avg_frame_rate: '0/0',
      time_base: aTb,
      start_pts: Number(negAudioPts),
    };

    // Any negative audio start_pts with non-negative video start_pts MUST reject media-zero alignment.
    const negInfo = { streams: [videoStream, negAudioStream] };
    assert.notEqual(mediaZeroProblem(negInfo), null, `iter=${i} negAudioPts=${negAudioPts}`);
    assert.equal(probedFrameRate(negInfo), null, `iter=${i}`);

    // Monotonicity: adding an even earlier (more negative) audio stream never restores alignment.
    const earlierAudio = { ...negAudioStream, start_pts: Number(negAudioPts - BigInt(1 + Math.floor(rng() * 1000))) };
    assert.notEqual(mediaZeroProblem({ streams: [videoStream, negAudioStream, earlierAudio] }), null);
    assert.equal(probedFrameRate({ streams: [videoStream, negAudioStream, earlierAudio] }), null);

    // Conversely, an audio stream at or after video start (aPts / aDen >= vPts / vDen) keeps alignment.
    const minAlignedAPts = (vPts * aDen + vDen - 1n) / vDen;
    const alignedAudio = {
      ...negAudioStream,
      start_pts: Number(minAlignedAPts + BigInt(Math.floor(rng() * 2000))),
    };
    const alignedInfo = { streams: [videoStream, alignedAudio] };
    assert.equal(mediaZeroProblem(alignedInfo), null, `iter=${i} aligned`);
    assert.equal(probedFrameRate(alignedInfo), rate, `iter=${i} rate`);

    // Strictly one tick before exact video start must fail whenever vPts > 0 or aPts < 0.
    const oneBefore = (vPts * aDen) / vDen - (vPts * aDen % vDen === 0n ? 1n : 0n);
    if (oneBefore * vDen < vPts * aDen) {
      const earlyInfo = { streams: [videoStream, { ...negAudioStream, start_pts: Number(oneBefore) }] };
      assert.notEqual(mediaZeroProblem(earlyInfo), null, `iter=${i} oneBefore=${oneBefore}`);
      assert.equal(probedFrameRate(earlyInfo), null, `iter=${i}`);
    }
  }
});
