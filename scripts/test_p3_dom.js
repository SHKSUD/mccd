const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const specs = JSON.parse(fs.readFileSync(path.join(ROOT, 'canonical-specs.json'), 'utf8'));
const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map(m => m[1]);
const mainJs = scripts[1];

// ── 1. Exam exit dialog & focus trap assertions ──
const startIdx = mainJs.indexOf('function examHasAnswers()');
const endIdx = mainJs.indexOf('// ── Reading options:');
assert(startIdx > 0 && endIdx > startIdx, 'Could not slice exam exit dialog functions');
const examSlice = mainJs.slice(startIdx, endIdx);

let activeEl = null;
const els = {
    moduleView: { style: { display: 'block' } },
    examSubmit: { id: 'examSubmit' },
    leaveExamOverlay: { hidden: true, contains: x => x === els.leaveExamConfirmBtn || x === els.leaveExamStayBtn },
    leaveExamDesc: { textContent: '' },
    leaveExamConfirmBtn: { id: 'leaveExamConfirmBtn', disabled: false, hidden: false, offsetParent: {}, focus() { activeEl = this; } },
    leaveExamStayBtn: { id: 'leaveExamStayBtn', disabled: false, hidden: false, offsetParent: {}, focus() { activeEl = this; } },
    homeBtn: { id: 'homeBtn', focus() { activeEl = this; } }
};
const checkedRadios = [{ id: 'eq0o1' }, { id: 'eq1o0' }];

const examSandbox = {
    navFromHistory: false,
    escapeHtml: s => String(s),
    setTimeout: fn => fn(),
    window: { top: { location: { href: '' } }, addEventListener() {} },
    document: {
        body: { id: 'body', style: { overflow: '' } },
        get activeElement() { return activeEl; },
        contains: () => true,
        getElementById: id => els[id] || null,
        querySelectorAll: sel => sel.includes('radio') ? checkedRadios : []
    }
};
vm.createContext(examSandbox);
vm.runInContext(examSlice, examSandbox);

activeEl = els.homeBtn;
let navigated = false;
assert.strictEqual(examSandbox.okToLeaveExam(() => { navigated = true; }), false);
assert.strictEqual(els.leaveExamOverlay.hidden, false);
assert.strictEqual(els.leaveExamDesc.textContent, 'Your 2 answers will not be saved if you leave now.');
assert.strictEqual(activeEl, els.leaveExamStayBtn);

const modalRoot = {
    querySelectorAll: () => [els.leaveExamConfirmBtn, els.leaveExamStayBtn],
    contains: x => x === els.leaveExamConfirmBtn || x === els.leaveExamStayBtn
};
let prevented = false;
examSandbox.trapDialogTab({ key: 'Tab', shiftKey: false, preventDefault() { prevented = true; } }, modalRoot);
assert.strictEqual(prevented, true);
assert.strictEqual(activeEl, els.leaveExamConfirmBtn);

examSandbox.closeLeaveExamModal(true);
assert.strictEqual(els.leaveExamOverlay.hidden, true);
assert.strictEqual(navigated, false);
assert.strictEqual(activeEl, els.homeBtn);

activeEl = els.homeBtn;
assert.strictEqual(examSandbox.okToLeaveExam(() => {
    assert.strictEqual(examSandbox.okToLeaveExam(() => {}), true);
    navigated = true;
}), false);
examSandbox.confirmLeaveExam();
assert.strictEqual(els.leaveExamOverlay.hidden, true);
assert.strictEqual(navigated, true);
assert.strictEqual(examSandbox.okToLeaveExam(() => { navigated = true; }), false);
console.log('[OK] #leaveExamOverlay and trapDialogTab unit assertions passed');

// ── 2. Declarative widget dispatch & canonical 2.0 m ISO 3691-4 zone math ──
const wStart = mainJs.indexOf('// ── MoRo Product-Centric Interactive Widgets');
const wEnd = mainJs.indexOf('// ── 10-Field Module Specification Card');
assert(wStart > 0 && wEnd > wStart, 'Could not slice widget functions');
const widgetSlice = mainJs.slice(wStart, wEnd);

const widgetSandbox = {
    escapeHtml: s => String(s),
    document: { getElementById: () => null, querySelectorAll: () => [] }
};
vm.createContext(widgetSandbox);
vm.runInContext(widgetSlice, widgetSandbox);

const nominalWarn = specs.safety.zones.nominal.warn;
const zoneModes = vm.runInContext('MORO_ZONE_MODES', widgetSandbox);
assert.strictEqual(zoneModes.nominal.warn, nominalWarn, 'MORO_ZONE_MODES.nominal.warn must match canonical-specs.json');
assert(widgetSandbox.evalMoroZone('nominal', 2.0).state.startsWith('WARNING FIELD'), '2.0 m must trigger WARNING FIELD');
assert(widgetSandbox.evalMoroZone('nominal', 2.1).state.startsWith('CLEAR AISLE'), '2.1 m must trigger CLEAR AISLE');
assert(widgetSandbox.evalMoroZone('nominal', 0.8).state.startsWith('PROTECTIVE STOP'), '0.8 m must trigger PROTECTIVE STOP');

const declHtml = widgetSandbox.moroProductWidgetHTML('ANY-MOD', 99, { widget: { type: 'safety-zone-sim' } });
assert(declHtml.includes('id="moroZoneViz"'), 'Declarative sec.widget.type="safety-zone-sim" must render #moroZoneViz regardless of section index');

const ftHtml = widgetSandbox.moroProductWidgetHTML('L2-M5', 1, { widget: { type: 'fault-tree-sim', mode: 'operator' } });
assert(ftHtml.includes('id="moroFaultTree"') && ftHtml.includes('Solid Red'), 'fault-tree-sim must render #moroFaultTree');

const gateHtml = widgetSandbox.moroProductWidgetHTML('L3A-M4', 5, { widget: { type: 'interlock-gate-sim', mode: 'loto-battery' } });
assert(gateHtml.includes('id="moroInterlockGate"') && gateHtml.includes('OSHA 1910.147'), 'interlock-gate-sim must render #moroInterlockGate with OSHA 1910.147 LOTO');

const labHtml = widgetSandbox.renderPracticalLabCard({
    labCode: 'L3A-LAB4',
    title: 'Battery LOTO Verification',
    preLabSafetyLockout: ['Apply OSHA 1910.147 LOTO'],
    steps: ['Inspect BMS state'],
    passFailRubric: ['Pass: Zero safety violations'],
    digitalTwinFallback: 'Recorded BMS walkthrough'
});
assert(labHtml.includes('id="moroPracticalLab"') && labHtml.includes('Pre-Lab Safety') && labHtml.includes('Print Sign-Off'), 'renderPracticalLabCard must render #moroPracticalLab with Print Sign-Off');

const cdHtml = widgetSandbox.moroProductWidgetHTML('L4A-M1', 0, { widget: { type: 'concept-diagram', mode: 'system-arch' } });
assert(cdHtml.includes('id="moroConceptDiag"') && cdHtml.includes('OPC-UA'), 'concept-diagram must render #moroConceptDiag');
const cyHtml = widgetSandbox.moroProductWidgetHTML('L3B-M7', 0, { widget: { type: 'cycle-estimator-sim' } });
assert(cyHtml.includes('id="moroCycleSim"'), 'cycle-estimator-sim must render #moroCycleSim');
assert.strictEqual(widgetSandbox.evalCycleEstimate(40, 8).okTol, true, '±8 mm must pass ±10 mm datum');
assert.strictEqual(widgetSandbox.evalCycleEstimate(40, 14).okTol, false, '±14 mm must flag collision risk');
const cncHtml = widgetSandbox.moroProductWidgetHTML('L4B-M1', 0, { widget: { type: 'cnc-tending-sim' } });
assert(cncHtml.includes('id="moroCncSim"'), 'cnc-tending-sim must render #moroCncSim');
const audHtml = widgetSandbox.moroProductWidgetHTML('L5-M7', 0, { widget: { type: 'site-audit-sim' } });
assert(audHtml.includes('id="moroAuditSim"'), 'site-audit-sim must render #moroAuditSim');

const hsHtml = widgetSandbox.moroProductWidgetHTML('L4A-M7', 0, { widget: { type: 'handshake-timing-sim', mode: 'fanuc-arm' } });
assert(hsHtml.includes('id="moroHandshakeSim"') && hsHtml.includes('ISO 10218-2'), 'handshake-timing-sim must render #moroHandshakeSim');
const hsFault = widgetSandbox.renderHandshakePanel('crx-cobot', 2, true);
assert(hsFault.includes('SAFETY FAULT') && hsFault.includes('ISO/TS 15066'), 'CRX fault panel must surface ISO/TS 15066 protective hold');

const rosHtml = widgetSandbox.moroProductWidgetHTML('L4B-M6', 0, { widget: { type: 'ros2-tf-inspector' } });
assert(rosHtml.includes('id="moroRos2Tf"') && rosHtml.includes('map → odom'), 'ros2-tf-inspector must render #moroRos2Tf');

// ── 2b. Apple / Jony Ive Unified 3-Finish Engine (Silver / Titanium / Obsidian + Legacy Migration + 3-Tier Tokens) ──
assert(html.includes('--surface-control:') && html.includes('--accent-primary:') && html.includes('--danger-fill:'), 'index.html must define 3-tier Apple button tokens');
assert(html.includes('value="silver"') && html.includes('value="titanium"') && html.includes('value="obsidian"'), 'Aa readPanel must use Silver/Titanium/Obsidian radios');
const tStart = mainJs.indexOf('const THEMES = [');
const tEnd = mainJs.indexOf('function renderModuleBrowser()');
assert(tStart > 0 && tEnd > tStart, 'Could not slice THEMES / applyTheme functions');
const themeSlice = mainJs.slice(tStart, tEnd);
const attrs = {}, stored = {}, bodyClasses = new Set();
const finishSeg = { innerHTML: '' }, obFinishSeg = { innerHTML: '' }, metaTc = { setAttribute() {} };
const rpRadios = [{ value: 'silver', checked: false }, { value: 'titanium', checked: false }, { value: 'obsidian', checked: false }];
const themeSandbox = {
    escapeHtml: s => String(s),
    localStorage: { setItem: (k, v) => { stored[k] = v; }, getItem: k => stored[k] || null },
    document: {
        body: { classList: { toggle: (c, on) => on ? bodyClasses.add(c) : bodyClasses.delete(c) } },
        documentElement: {
            setAttribute: (k, v) => { attrs[k] = v; },
            getAttribute: k => attrs[k] || null,
            removeAttribute: k => { delete attrs[k]; }
        },
        getElementById: id => id === 'finishSeg' ? finishSeg : (id === 'obFinishSeg' ? obFinishSeg : null),
        querySelector: sel => sel.includes('theme-color') ? metaTc : null,
        querySelectorAll: sel => sel.includes('rpTheme') ? rpRadios : [],
        addEventListener() {}
    }
};
vm.createContext(themeSandbox);
vm.runInContext(themeSlice, themeSandbox);
assert.strictEqual(vm.runInContext('THEMES.length', themeSandbox), 3, 'Must define 3 Apple finishes');
themeSandbox.applyTheme('dark'); // legacy migration check
assert.strictEqual(attrs['data-theme'], 'obsidian', 'Legacy dark must migrate cleanly to obsidian');
assert.strictEqual(bodyClasses.has('read-dark'), true, 'Obsidian must sync body.read-dark');
assert.strictEqual(rpRadios.find(r => r.value === 'obsidian').checked, true, 'Aa readPanel radio must sync with Obsidian');
assert(obFinishSeg.innerHTML.includes('Obsidian'), 'Welcome screen finish seg must render');
themeSandbox.applyTheme('titanium');
assert.strictEqual(attrs['data-theme'], 'titanium');
assert.strictEqual(bodyClasses.has('read-dark'), false, 'Titanium must clear body.read-dark');
assert.strictEqual(rpRadios.find(r => r.value === 'titanium').checked, true);
assert(finishSeg.innerHTML.includes('aria-checked="true"') && finishSeg.innerHTML.includes('Titanium'));
assert.strictEqual(stored.moroTheme, 'titanium');
themeSandbox.applyTheme('silver');
assert.strictEqual(attrs['data-theme'], undefined, 'Silver default must remove data-theme');
assert.strictEqual(rpRadios.find(r => r.value === 'silver').checked, true);
console.log('[OK] Canonical 2.0 m ISO 3691-4 safety-zone math, Phase 2 & Phase 3 simulators, practicalLab & unified 3-finish Apple DS passed');

// ── 3. Offline playVideoCard() transcript-first fallback ──
const vStart = mainJs.indexOf('function playVideoCard(');
const vEnd = mainJs.indexOf('\nfunction ', vStart + 10);
assert(vStart > 0 && vEnd > vStart, 'Could not slice playVideoCard');
const playSlice = mainJs.slice(vStart, vEnd);

const stage = { hidden: true, innerHTML: '', querySelector: () => ({ addEventListener() {}, focus() {} }) };
const transcriptDetails = { open: false };
const classes = new Set();
const card = {
    classList: { contains: c => classes.has(c), add: c => classes.add(c), remove: c => classes.delete(c) },
    querySelector: sel => {
        if (sel === '.vid-stage') return stage;
        if (sel === 'a.vid-chip') return { getAttribute: () => 'videos/V048.mp4' };
        if (sel === '.vid-title') return { textContent: 'Watch: MoRo + FANUC CNC Machine Tending' };
        if (sel === 'details.vid-tr') return transcriptDetails;
        return null;
    }
};
const playBtn = {
    closest: () => card,
    querySelector: () => ({ getAttribute: () => 'videos/V048.jpg' }),
    setAttribute() {}
};

const offlineSandbox = {
    escapeHtml: s => String(s),
    navigator: { onLine: false },
    showFullscreenHint() {},
    toggleVideoFullscreen() {}
};
vm.createContext(offlineSandbox);
vm.runInContext(playSlice, offlineSandbox);

offlineSandbox.playVideoCard(playBtn);
assert.strictEqual(stage.hidden, false);
assert.strictEqual(transcriptDetails.open, true, 'Offline video click must auto-open transcript');
assert(!stage.innerHTML.includes('<video '), 'Offline video click must not mount <video> stream before user opts in');
assert(stage.innerHTML.includes('You are currently offline'), 'Offline video notice must be rendered');
console.log('[OK] Offline playVideoCard() transcript-first fallback passed');

console.log('\nALL DOM & WIDGET UNIT ASSERTIONS PASSED!');
