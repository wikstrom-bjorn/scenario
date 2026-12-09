// Reproduce SurveyJS model states behind canada-ca/aia-eia-js#1124.
// This is NOT a browser UI test or an assertion about exported PDFs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const { execFileSync } = require('node:child_process');

const clone = process.argv[2];
if (!clone) {
  console.error('Usage: node probe.cjs /path/to/aia-eia-js (commit b62573389db4946b4d70b7fa62c4ca8d9990dba3, npm ci)');
  process.exit(2);
}
const expectedCommit = 'b62573389db4946b4d70b7fa62c4ca8d9990dba3';
assert.equal(execFileSync('git', ['rev-parse', 'HEAD'], { cwd: clone, encoding: 'utf8' }).trim(), expectedCommit);
const upstreamRequire = createRequire(path.join(path.resolve(clone), 'package.json'));
assert.equal(upstreamRequire('survey-vue/package.json').version, '1.7.23');
const Survey = upstreamRequire('survey-vue');
const json = JSON.parse(fs.readFileSync(path.join(clone, 'src', 'survey-enfr.json'), 'utf8'));
const model = new Survey.Model(json);
const question = name => model.getQuestionByName(name);
const inPlainData = name => model.getPlainData({ includeEmpty: false }).some(item => item.name === name);

model.setValue('projectDetailsPhase', 'item1');
model.setValue('impact26', 'item1-0');
assert.equal(question('impact27').isVisible, true);
assert.equal(question('impact27').isEmpty(), true);
assert.equal(inPlainData('impact27'), false);
const visibleBlank = { impact27Visible: true, impact27Empty: true, inPlainData: false };

model.setValue('impact27', 'item1-1');
model.setValue('impact26', 'item6-0');
assert.equal(question('impact27').isVisible, false);
assert.equal(question('impact27').value, 'item1-1');
assert.equal(inPlainData('impact27'), true);
const hiddenRetained = { impact27Visible: false, value: 'item1-1', inPlainData: true };

model.setValue('projectDetailsPhase', 'item2');
assert.equal(question('consultationDesign1').isVisible, true);
assert.equal(question('consultationDesign1').page.isVisible, false);
assert.equal(question('consultationImplementation1').page.isVisible, true);
const hiddenPage = { designQuestionVisible: true, designPageVisible: false, implementationPageVisible: true };

console.log(JSON.stringify({ commit: expectedCommit, surveyVue: '1.7.23', visibleBlank, hiddenRetained, hiddenPage,
  warning: 'The final browser result excludes the hidden retained answer; see ui-test.md.' }, null, 2));
