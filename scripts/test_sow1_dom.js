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
for (const mode of ['loto-energy-map', 'bms-triage-matrix', 'fanuc-io-timing', 'mes-idempotency-flow', 'iso13849-pld-cat3']) {
    const dHtml = ctx.renderConceptDiagramWidget(mode);
    assert.ok(dHtml.includes('<svg') && dHtml.includes('moro-cd-tab'), `Engineering schematic ${mode} failed`);
}
const demoVids = Array.from(vm.runInContext('DEMO_VIDEOS', ctx));
assert.strictEqual(demoVids.length, 41, 'Expected 41 clean DEMO_VIDEOS');
for (const qid of ['V001', 'V004', 'V008', 'V029', 'V036', 'V039', 'V045']) {
    assert.ok(!demoVids.includes(qid), `Quarantined video ${qid} must stay excluded from DEMO_VIDEOS`);
}
assert.ok(ctx.renderCncTendingWidget().includes('CNC Machine-Tending'), 'CNC tending drill failed');
console.log('  [PASS] All declarative interactive widgets verified');

// 5. All 7 Level Exams wired in EXAM_META + 4-option startExam() rendering
const examKeys = Array.from(vm.runInContext('Object.keys(EXAM_META)', ctx));
assert.deepStrictEqual(examKeys, ['L1', 'L2', 'L3A', 'L3B', 'L4A', 'L4B', 'L5'], 'EXAM_META must contain all 7 SOW 1 levels');
const l1Exam = JSON.parse(fs.readFileSync(path.join(ROOT, 'exams', 'L1.json'), 'utf8'));
vm.runInContext(`currentExam = ${JSON.stringify(l1Exam)};`, ctx);
ctx.startExam();
const examHtml = getEl('mainContent').innerHTML;
assert.ok(examHtml.includes('id="eq0o3"') && examHtml.includes('id="eq19o3"'), 'startExam must render 4 options (o0..o3) for all L1 questions');
assert.ok(examHtml.includes('Safety-critical &middot; Must-pass'), 'startExam must render safety-critical must-pass badge on L1');

// Verify submitExam fails when score >= needed but a safetyCritical question is missed
const origQS = sandbox.document.querySelector;
const runItems = vm.runInContext('examRun.items', ctx);
const scIdx = runItems.findIndex(it => it.q.safetyCritical);
assert.ok(scIdx >= 0, 'Expected at least one safetyCritical question in L1 exam');
sandbox.document.querySelector = sel => {
    const m = /^input\[name="eq(\d+)"\]:checked$/.exec(sel);
    if (!m) return stubEl();
    const idx = parseInt(m[1], 10);
    const it = runItems[idx];
    const correctPos = it.order.indexOf(it.q.correctAnswer);
    const pickPos = (idx === scIdx) ? ((correctPos + 1) % it.order.length) : correctPos;
    return { value: String(pickPos) };
};
ctx.submitExam();
sandbox.document.querySelector = origQS;
const examResultHtml = getEl('mainContent').innerHTML;
assert.ok(examResultHtml.includes('Not Yet') && examResultHtml.includes('safety-critical must-pass question'), 'submitExam must fail when a safetyCritical question is missed even if overall score >= 70%');
console.log('  [PASS] All 7/7 SOW 1 level exams registered in EXAM_META, 4-option startExam() & safetyCritical gate verified');

// 6. Reader-First Core Concept Card, Two-Tier Container & Offline Audio Reader
const l2m1 = JSON.parse(fs.readFileSync(path.join(ROOT, 'modules', 'L2-M1.json'), 'utf8'));
vm.runInContext(`currentModule = ${JSON.stringify(l2m1)}; currentSectionIndex = 1;`, ctx);
ctx.renderSection(1);
let mainHtml = getEl('mainContent').innerHTML;
const idxTitle = mainHtml.indexOf('class="section-title"');
const idxCore = mainHtml.indexOf('class="core-concept-card"');
const idxTier = mainHtml.indexOf('class="practice-ref-tier');
const idxVid = mainHtml.indexOf('class="vid-card"');
const idxWidget = mainHtml.indexOf('class="moro-widget');
assert.ok(idxTitle !== -1 && idxCore > idxTitle, 'Core Concept card must render below section title');
assert.ok(idxTier > idxCore, 'Secondary practice-ref-tier must render after Core Concept card');
assert.ok(idxVid > idxTier && idxWidget > idxTier, 'Demo video and interactive simulator must sit inside practice-ref-tier after Core Concept card');
assert.ok(/id="audioReaderControls"\s+hidden/.test(mainHtml), 'Audio controls must hide gracefully when speechSynthesis is unsupported');
assert.strictEqual(ctx.toggleAudioReader(), false, 'toggleAudioReader must safely no-op when unsupported');
ctx.stopAudioReader();

// Attach speechSynthesis & SpeechSynthesisUtterance mock to verify lifecycle & auto-cancel hooks
let cancelCalls = 0, speakCalls = 0, pauseCalls = 0, resumeCalls = 0, lastRate = 0;
sandbox.SpeechSynthesisUtterance = function (text) { this.text = text; this.rate = 1; };
sandbox.speechSynthesis = {
    cancel() { cancelCalls++; },
    speak(u) { speakCalls++; lastRate = u.rate; },
    pause() { pauseCalls++; },
    resume() { resumeCalls++; }
};
ctx.renderSection(1);
mainHtml = getEl('mainContent').innerHTML;
assert.ok(!/id="audioReaderControls"\s+hidden/.test(mainHtml), 'Audio controls must be visible when speechSynthesis is supported');
assert.ok(mainHtml.includes('id="audioListenBtn"') && mainHtml.includes('id="audioStopBtn"') && mainHtml.includes('id="audioRateBtn"'), 'Expected Listen, Stop, and Speed buttons');

assert.strictEqual(ctx.toggleAudioReader(), true);
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'playing');
assert.strictEqual(speakCalls, 1);
assert.strictEqual(lastRate, 1);

assert.strictEqual(ctx.toggleAudioReader(), true);
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'paused');
assert.strictEqual(pauseCalls, 1);

assert.strictEqual(ctx.toggleAudioReader(), true);
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'playing');
assert.strictEqual(resumeCalls, 1);

assert.strictEqual(ctx.cycleAudioRate(), 1.25);
assert.strictEqual(lastRate, 1.25, 'Changing speed while active must restart utterance at 1.25x');
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'playing');

const beforeNavCancels = cancelCalls;
ctx.goSection(0);
assert.ok(cancelCalls > beforeNavCancels, 'Section navigation must cancel active speech');
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'idle');

ctx.toggleAudioReader();
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'playing');
ctx.setSlides(true);
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'idle', 'Scroll/Slide toggle must cancel active speech');

ctx.toggleAudioReader();
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'playing');
ctx.openFeedbackModal('Section 1');
assert.strictEqual(vm.runInContext('audioReaderState', ctx), 'idle', 'Opening feedback modal must cancel active speech');
const bulletHtml = ctx.formatCoreConceptHTML('Lead-in point:\n- First item\n- Second item');
assert.ok(
    bulletHtml.includes('<p class="body-text core-concept-body">Lead-in point:</p><ul class="core-concept-bullets"><li>First item</li><li>Second item</li></ul>'),
    'formatCoreConceptHTML must render lead-in <p> + sibling <ul class="core-concept-bullets">'
);
vm.runInContext(`currentModule = { moduleId: 'TEST', sections: [{ title: 'T', content: 'Lead-in:\\n- Alpha item\\n- Beta item' }] }; currentSectionIndex = 0;`, ctx);
assert.strictEqual(
    ctx.currentSectionSpeechText(),
    'Lead-in. Alpha item. Beta item.',
    'currentSectionSpeechText must strip bullet hyphens and pause cleanly at lead-in and items'
);
console.log('  [PASS] Reader-First Core Concept card, two-tier container, bullet TTS & offline Audio Reader lifecycle verified');

console.log('\nALL SOW 1 DOM & LOGIC TESTS PASSED.');
