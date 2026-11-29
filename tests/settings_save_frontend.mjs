// Unit test for saving the settings draft: plain save, resolved conflict, and force save fallback.
import assert from 'node:assert/strict';
import {saveSettingsDraft} from '../trajectory_remix/static/settings-save.js';

const conflict = (conflicts) => Object.assign(new Error('Revision conflict'), {data: {code: 'revision_conflict', ...(conflicts ? {conflicts} : {})}});
const fakeApi = responses => { const calls = []; return {calls, api: async (path, method, body) => { calls.push(body); const r = responses.shift(); if (r instanceof Error) throw r; return r; }}; };
const body = {settings: {}, expected_revision: 1};

// No clash: one PUT.
let f = fakeApi([{revision: 2}]);
assert.deepEqual(await saveSettingsDraft(body, {api: f.api, resolve: assert.fail, confirmForce: assert.fail}), {revision: 2});

// Listed clash: resolver choices are sent.
f = fakeApi([conflict([{path: ['a']}]), {revision: 3}]);
await saveSettingsDraft(body, {api: f.api, resolve: async () => [{path: ['a'], keep: 'ours'}], confirmForce: assert.fail});
assert.deepEqual(f.calls[1].resolutions, [{path: ['a'], keep: 'ours'}]);

// Unlisted clash: confirm, then force.
f = fakeApi([conflict(), {revision: 4}]);
await saveSettingsDraft(body, {api: f.api, resolve: assert.fail, confirmForce: async () => true});
assert.equal(f.calls[1].force, true);

// Resolved retry clashes again: falls back to force.
f = fakeApi([conflict([{path: ['a']}]), conflict(), {revision: 5}]);
await saveSettingsDraft(body, {api: f.api, resolve: async () => [], confirmForce: async () => true});
assert.equal(f.calls[2].force, true);

// Declined force or cancelled resolver: not saved.
f = fakeApi([conflict()]);
await assert.rejects(saveSettingsDraft(body, {api: f.api, resolve: assert.fail, confirmForce: async () => false}), /Not saved/);
f = fakeApi([conflict([{path: ['a']}])]);
await assert.rejects(saveSettingsDraft(body, {api: f.api, resolve: async () => null, confirmForce: assert.fail}), /Not saved/);

// Other errors pass through untouched.
f = fakeApi([new Error('bad value')]);
await assert.rejects(saveSettingsDraft(body, {api: f.api, resolve: assert.fail, confirmForce: assert.fail}), /bad value/);
console.log('settings save ok');
