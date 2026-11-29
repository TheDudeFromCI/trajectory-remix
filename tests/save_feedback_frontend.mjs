// Unit test for save-button feedback: spinner, then "Saved!", then reset after 2 s.
import assert from 'node:assert/strict';
import {Window} from 'happy-dom';

const window = new Window(); window.document.body.innerHTML = '<button id="b" class="primary">Save</button>';
globalThis.document = window.document;
const {withSaveFeedback} = await import('../trajectory_remix/static/save-feedback.js');
const b = document.getElementById('b');

const pending = withSaveFeedback(b, () => new Promise(r => setTimeout(r, 20)));
assert.ok(b.querySelector('.spinner') && b.classList.contains('saving'));
await pending;
assert.equal(b.textContent, 'Saved!'); assert.ok(b.classList.contains('saved'));
await new Promise(r => setTimeout(r, 2100));
assert.equal(b.textContent, 'Save'); assert.ok(!b.classList.contains('saved'));

await assert.rejects(withSaveFeedback(b, async () => { throw new Error('no'); }));
assert.equal(b.textContent, 'Save'); assert.ok(!b.className.includes('sav'.concat('ed')));
console.log('save feedback ok');
