/* The Compilation settings section edits physical_slots and header_slot in the shared draft. */
import assert from 'node:assert/strict';
import {Window} from 'happy-dom';
const window = new Window(); globalThis.document = window.document;
const {renderProjectSettings} = await import('../trajectory_remix/static/project-settings.js');
const root = document.createElement('div'); document.body.append(root);
let draft = {endpoints: {}, endpoint_roles: {}, tokenizer_profiles: {}, reasoning_levels: [], split_ratios: {}};
renderProjectSettings(root, draft, {getSettings: () => draft, onChange: value => { draft = value; }});
const byLabel = name => root.querySelector(`[aria-label="${name}"]`);
const slots = byLabel('Physical window slots'), header = byLabel('Write slot in window headers');
assert.equal(slots.value, '9');
assert.equal(header.checked, false);
slots.value = '5'; slots.dispatchEvent(new window.Event('input'));
assert.equal(draft.physical_slots, 5);
// Out-of-range counts are not written; the server would reject them on save.
slots.value = '1'; slots.dispatchEvent(new window.Event('input'));
assert.equal(draft.physical_slots, 5);
header.checked = true; header.dispatchEvent(new window.Event('change'));
assert.equal(draft.header_slot, true);
window.happyDOM.abort();
console.log('Compilation settings: physical slot count and header slot toggle passed.');
