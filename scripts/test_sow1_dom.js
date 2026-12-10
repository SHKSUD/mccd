#!/usr/bin/env node
/**
 * SOW 1 DOM & Logic Unit Test for release/1.2.1
 * Uses Node built-in fs, vm, assert (zero node_modules).
 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const ROOT = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');

// Extract all inline <script> blocks
const scriptMatches = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi)];
assert.ok(scriptMatches.length > 0, 'Expected inline scripts in index.html');

// Minimal browser-like sandbox
const store = new Map();
const makeStorage = () => ({
    getItem: k => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: k => store.delete(k),
    clear: () => store.clear()
});

const stubEl = () => {
    const el = {
        style: { setProperty() {}, removeProperty() {} },
        dataset: {},
        classList: { add() {}, remove() {}, toggle() {}, contains: () => false },
        addEventListener() {},
        removeEventListener() {},
        setAttribute() {},
        removeAttribute() {},
        hasAttribute: () => false,
        getAttribute: () => null,
        querySelector: () => stubEl(),
        querySelectorAll: () => [],
        closest: () => null,
        appendChild: c => c,
        insertBefore: c => c,
        remove() {},
        focus() {},
        blur() {},
        scrollIntoView() {},
        getBoundingClientRect: () => ({ top: 0, left: 0, width: 100, height: 40 }),
        innerHTML: '',
        textContent: '',
        value: '',
        checked: false,
        disabled: false,
        hidden: false,
        open: false,
        children: []
    };
    return el;
};
const elCache = new Map();
const getEl = id => { if (!elCache.has(id)) elCache.set(id, stubEl()); return elCache.get(id); };

const sandbox = {
    console,
    setTimeout: () => 0,
    clearTimeout: () => {},
    setInterval: () => 0,
    clearInterval: () => {},
    URLSearchParams,
    Date,
    Math,
    JSON,
    Object,
    Array,
    Number,
    String,
    Boolean,
    RegExp,
    Error,
    Promise,
    localStorage: makeStorage(),
    sessionStorage: makeStorage(),
    location: { search: '', hash: '', href: 'https://moro.local/', pathname: '/' },
    history: { replaceState() {}, pushState() {} },
    navigator: { serviceWorker: { register: () => Promise.resolve(), addEventListener() {} }, onLine: true },
    fetch: () => Promise.resolve({ ok: false, json: () => Promise.resolve({}) }),
    addEventListener() {},
    removeEventListener() {},
    matchMedia: () => ({ matches: false, addEventListener() {}, removeEventListener() {} }),
    scrollTo() {},
    print() {},
    document: {
        documentElement: stubEl(),
        body: stubEl(),
        getElementById: getEl,
        querySelector: () => stubEl(),
        querySelectorAll: () => [],
        createElement: () => stubEl(),
        addEventListener() {},
        title: ''
    },
    window: null
};
sandbox.window = sandbox;
sandbox.self = sandbox;

const ctx = vm.createContext(sandbox);
for (const m of scriptMatches) {
    vm.runInContext(m[1], ctx);
}

console.log('=== MoRo SOW 1 DOM & Logic Tests (release/1.2.1) ===');

// 1. Sequential Unlock Gate & Reviewer Bypass
assert.strictEqual(typeof ctx.prerequisiteModulesFor, 'function', 'prerequisiteModulesFor missing');
assert.strictEqual(typeof ctx.isModuleUnlocked, 'function', 'isModuleUnlocked missing');

assert.deepStrictEqual(Array.from(ctx.prerequisiteModulesFor('L1-M1')), []);
assert.deepStrictEqual(Array.from(ctx.prerequisiteModulesFor('L1-M2')), ['L1-M1']);
assert.deepStrictEqual(Array.from(ctx.prerequisiteModulesFor('L2-M1')), ['L1-M5']);
assert.deepStrictEqual(Array.from(ctx.prerequisiteModulesFor('L5-M1')), ['L4A-M6', 'L4B-M5']);

// Fresh learner: L1-M1 unlocked, L1-M2 locked, L2-M1 locked
assert.strictEqual(ctx.isModuleUnlocked('L1-M1'), true, 'L1-M1 must always be unlocked');
assert.strictEqual(ctx.isModuleUnlocked('L1-M2'), false, 'L1-M2 must be locked before L1-M1');
assert.strictEqual(ctx.isModuleUnlocked('L2-M1'), false, 'L2-M1 must be locked before L1-M5');

// Complete L1-M1 -> L1-M2 unlocks
const setCompletedMods = arr => ctx.localStorage.setItem('moroCompletedModules', JSON.stringify(arr));
setCompletedMods(['L1-M1']);
assert.strictEqual(ctx.isModuleUnlocked('L1-M2'), true, 'L1-M2 must unlock after L1-M1 completion');
assert.strictEqual(ctx.isModuleUnlocked('L1-M3'), false, 'L1-M3 must stay locked');

// L5-M1 unlocks via either L4A-M6 or L4B-M5
setCompletedMods(['L4A-M6']);
assert.strictEqual(ctx.isModuleUnlocked('L5-M1'), true, 'L5-M1 must unlock via L4A-M6');
setCompletedMods(['L4B-M5']);
assert.strictEqual(ctx.isModuleUnlocked('L5-M1'), true, 'L5-M1 must unlock via L4B-M5');

// Reviewer bypass unlocks everything
setCompletedMods([]);
ctx.sessionStorage.setItem('moroReviewer', '1');
assert.strictEqual(ctx.isModuleUnlocked('L4A-M1'), true, 'Reviewer bypass must unlock any module');
ctx.sessionStorage.removeItem('moroReviewer');
console.log('  [PASS] Sequential unlock gates & Reviewer Bypass verified');

// 2. ISO 3691-4 Safety-Zone Visualizer (2.0 m canonical)
const zStop = ctx.evalMoroZone('nominal', 0.8);
const zWarn = ctx.evalMoroZone('nominal', 2.0);
const zClear = ctx.evalMoroZone('nominal', 2.1);
assert.ok(zStop.state.includes('PROTECTIVE STOP'), '0.8m must trigger PROTECTIVE STOP');
assert.ok(zWarn.state.includes('WARNING FIELD'), '2.0m must trigger WARNING FIELD');
assert.ok(zClear.state.includes('CLEAR AISLE'), '2.1m must be CLEAR AISLE');
const svg = ctx.renderMoroZoneSvg('nominal', 1.8);
assert.ok(svg.includes('E-Stop Corners') && svg.includes('Warn 2m'), 'Safety zone SVG must show E-Stop corners & 2m warning');
console.log('  [PASS] ISO 3691-4 Safety-Zone & E-Stop visualizer verified');

// 3. Practical Lab Card + Print Sign-Off
const labHtml = ctx.renderPracticalLabCard({
    labCode: 'LAB-L2-01',
    title: 'Startup & Docking Check',
    preLabSafetyLockout: ['Verify aisle clear'],
    steps: ['Power on MoRo', 'Verify ±1 cm docking'],
    passFailRubric: ['Zero safety breaches']
});
assert.ok(labHtml.includes('Print Sign-Off'), 'Practical lab card must include Print Sign-Off button');
assert.ok(labHtml.includes('Official Practical Assessment Sign-Off (LAB-L2-01)'), 'Practical lab card must include sign-off block');
console.log('  [PASS] Practical lab card & Print Sign-Off verified');

// 4. Declarative Interactive Widgets
assert.ok(ctx.renderFaultTreeWidget('operator').includes('Operator Fault-Tree'), 'Operator fault tree widget failed');
assert.ok(ctx.renderFaultTreeWidget('technician').includes('Technician Root-Cause'), 'Technician fault tree widget failed');
assert.ok(ctx.renderInterlockGateWidget('loto-battery').includes('OSHA 1910.147 LOTO'), 'LOTO interlock gate failed');
assert.ok(ctx.renderInterlockGateWidget('fanuc-handshake').includes('FANUC'), 'FANUC handshake gate failed');
assert.ok(ctx.renderInterlockGateWidget('safety-plc').includes('EN ISO 13849-1'), 'Safety PLC gate failed');
assert.ok(ctx.renderConceptDiagramWidget('system-arch').includes('MES / WMS'), 'System arch diagram failed');
assert.ok(ctx.renderCncTendingWidget().includes('CNC Machine-Tending'), 'CNC tending drill failed');
console.log('  [PASS] All declarative interactive widgets verified');

// 5. All 7 Level Exams wired in EXAM_META
const examKeys = Array.from(vm.runInContext('Object.keys(EXAM_META)', ctx));
assert.deepStrictEqual(examKeys, ['L1', 'L2', 'L3A', 'L3B', 'L4A', 'L4B', 'L5'], 'EXAM_META must contain all 7 SOW 1 levels');
console.log('  [PASS] All 7/7 SOW 1 level exams registered in EXAM_META');

console.log('\nALL SOW 1 DOM & LOGIC TESTS PASSED.');
