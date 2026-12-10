import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';

const source = readFileSync(new URL('../src/main.ts', import.meta.url), 'utf8');
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');

function localeModule() {
  const start = source.indexOf('type Locale =');
  const end = source.indexOf('let locale: Locale =');
  assert.ok(start >= 0 && end > start, 'locale definitions are testable independently of the DOM');
  const code = ts.transpileModule(`${source.slice(start, end)}\n({ localeFor, resolveLocale, translations })`, { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.None } }).outputText;
  return vm.runInNewContext(code, {});
}

test('system Swedish chooses sv and every other locale falls back to en', () => {
  const { localeFor } = localeModule();
  assert.equal(localeFor('sv-SE'), 'sv');
  assert.equal(localeFor('sv'), 'sv');
  assert.equal(localeFor('SV-se'), 'sv');
  for (const language of ['en-US', 'de-DE', '']) assert.equal(localeFor(language), 'en');
});

test('system command wins; unavailable command falls back to navigator language', async () => {
  const { resolveLocale } = localeModule();
  assert.equal(await resolveLocale(async () => 'sv', 'en-US'), 'sv');
  assert.equal(await resolveLocale(async () => 'en_US.UTF-8', 'sv-SE'), 'en');
  assert.equal(await resolveLocale(async () => '', 'sv-SE'), 'sv');
  assert.equal(await resolveLocale(async () => { throw Error('command not found'); }, 'sv-SE'), 'sv');
  assert.equal(await resolveLocale(async () => { throw Error('command not found'); }, 'de-DE'), 'en');
});

test('locale refresh responds to focus and visibility without changing command payloads', () => {
  assert.match(source, /invoke<string>\("system_language"\)/);
  assert.match(source, /window\.addEventListener\("focus", refreshLocale\)/);
  assert.match(source, /document\.addEventListener\("visibilitychange"/);
});

test('both locales cover every marked static text and accessibility attribute', () => {
  const { translations } = localeModule();
  const keys = [...html.matchAll(/data-i18n(?:-aria-label|-placeholder|-title)?="([^"]+)"/g)].map(match => match[1]);
  assert.ok(keys.length > 40, 'visible static UI is marked for translation');
  for (const locale of ['sv', 'en']) {
    for (const key of keys) assert.ok(translations[locale][key], `${locale}: missing ${key}`);
  }
  assert.deepEqual(Object.keys(translations.sv).sort(), Object.keys(translations.en).sort());
  for (const key of ['introTitle', 'editorHelp', 'reviewMarked', 'saveFirst', 'failed', 'reportDone']) {
    assert.notEqual(translations.sv[key], translations.en[key], `${key} must differ by locale`);
  }
  assert.match(source, /notice\.textContent = t\(key, values\)/);
  assert.match(source, /assumption\.replaceChildren\(new Option\(t\("chooseAssumption"\)/);
  assert.match(source, /dot\.setAttribute\("aria-label", t\(/);
  assert.match(source, /if \(lastNotice && !notice\.hidden\) notice\.textContent = t\(/);
  assert.match(source, /document\.documentElement\.lang = locale/);
});

test('all dynamic UI messages have localized strings', () => {
  const { translations } = localeModule();
  for (const key of ['unsaved', 'reviewUnsaved', 'reviewApproved', 'reviewDraft', 'noProjects', 'failed', 'leaveUnsaved', 'createUnsaved', 'created', 'createdListError', 'savedMessage', 'reviewMissing', 'reviewMarked', 'validationDone', 'reportDone', 'compareDone', 'answerDone', 'missingAssumption', 'missingModel', 'noResult']) {
    assert.ok(translations.sv[key], `sv: ${key}`);
    assert.ok(translations.en[key], `en: ${key}`);
  }
});

test('all seven desktop commands are wired to the frontend', () => {
  for (const command of ['list_projects', 'create_project', 'load_project', 'save_project', 'validate_project', 'run_analysis', 'ask_project']) {
    assert.match(source, new RegExp(`invoke(?:<[^>]+>)?\\("${command}"`), command);
  }
});

test('report is sandboxed and generated content is not inserted into the app DOM', () => {
  assert.match(html, /<iframe[^>]+sandbox=""/);
  assert.match(source, /\.srcdoc\s*=/);
  assert.doesNotMatch(source, /\.innerHTML\s*=/);
});

test('unsaved edits gate analysis and model calls', () => {
  assert.match(source, /function requireSaved\(/);
  assert.match(source, /if \(!requireSaved\(\)\) return;/g);
});

test('changing project content or selected assumption clears stale results', () => {
  assert.match(source, /editor\.addEventListener\("input", \(\) => \{ resetOutput\(\);/);
  assert.match(source, /assumption\.addEventListener\("change", \(\) => \{ resetOutput\(\);/);
});

test('editing the brief after confirming review requires fresh confirmation before approval', () => {
  const editor = new EventTarget();
  editor.value = '[project]\nreview_status = "draft"\ntitle = "Original"\n';
  const reviewConfirm = { checked: true };
  const approveButton = { disabled: false };
  const context = {
    editor, reviewConfirm, working: false, active: { id: 'example' },
    resetOutput() {}, updateAssumptions() { approveButton.disabled = !reviewConfirm.checked; },
    updateControls() { approveButton.disabled = !reviewConfirm.checked; },
    message() {},
  };
  const approval = source.slice(source.indexOf('function approveReview()'), source.indexOf('async function validateProject()'));
  const inputListener = source.slice(source.indexOf('editor.addEventListener("input"'), source.indexOf('editor.addEventListener("keydown"'));
  const code = ts.transpileModule(`${approval}\n${inputListener}\nglobalThis.approveReview = approveReview;`, {
    compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.None },
  }).outputText;
  vm.runInNewContext(code, context);

  editor.value = editor.value.replace('Original', 'Changed');
  editor.dispatchEvent(new Event('input'));
  assert.equal(reviewConfirm.checked, false, 'the prior confirmation applies only to the old brief');
  assert.equal(approveButton.disabled, true);
  context.approveReview();
  assert.match(editor.value, /review_status = "draft"/, 'the edited brief must not be approved');
});

test('saving a replaced brief clears a pending review confirmation', async () => {
  const reviewConfirm = { checked: true };
  const editor = { value: '[project]\nreview_status = "draft"\ntitle = "Changed"\n' };
  const context = {
    editor, reviewConfirm, active: { id: 'example' }, working: false, savedContent: '',
    dirty: () => true,
    run: async task => task(),
    invoke: async () => ({ id: 'example', content: '[project]\nreview_status = "draft"\ntitle = "Canonical"\n' }),
    updateAssumptions() {}, resetOutput() {}, renderProjects() {}, message() {},
    projects: [], projectReviewStatus: () => 'draft',
  };
  const save = source.slice(source.indexOf('async function saveProject()'), source.indexOf('function approveReview()'));
  const code = ts.transpileModule(`${save}\nglobalThis.saveProject = saveProject;`, {
    compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.None },
  }).outputText;
  vm.runInNewContext(code, context);

  await context.saveProject();
  assert.equal(editor.value.includes('Canonical'), true);
  assert.equal(reviewConfirm.checked, false, 'confirmation must not carry over to saved content');
});
