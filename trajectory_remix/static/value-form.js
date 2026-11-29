/* Form fields for nested configuration values: text, numbers, yes/no, lists and groups.
 * Edits write into the given object in place, so callers keep their own draft and save flow. */
const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
const button = (text, fn, name) => { const n = el('button', text, 'ghost sm'); n.type = 'button'; n.onclick = fn; if (name) { n.setAttribute('aria-label', name); n.title = name; } return n; };
export const humanize = key => String(key).replaceAll('_', ' ').replaceAll('.', ' / ');
const TYPES = {text: 'Text', number: 'Number', boolean: 'Yes / no', list: 'List', group: 'Group'};
export const kindOf = value => value === null ? 'empty' : Array.isArray(value) ? 'list' : typeof value === 'object' ? 'group' : typeof value === 'number' ? 'number' : typeof value === 'boolean' ? 'boolean' : 'text';
const blank = kind => ({text: '', number: 0, boolean: false, list: [], group: {}})[kind];

/**
 * Render editable fields for `target` (an object) into `root`.
 * options: name (accessible prefix), skip (top-level keys to hide), invalid (Map of pending bad
 * numbers, keyed by prefix + path), prefix, values / keys (datalist ids for suggestions),
 * onChange() after every edit (pending bad numbers included), onError(message) for rejected input,
 * onStructure() after a field or item is added or removed.
 */
export function valueForm(root, target, options = {}) {
  const o = {name: '', skip: [], invalid: new Map(), prefix: '', onChange() {}, onError() {}, onStructure() {}, ...options};
  const render = () => { root.replaceChildren(group(target, [], true)); };
  const structural = () => { for (const k of [...o.invalid.keys()]) if (k.startsWith(o.prefix)) o.invalid.delete(k); render(); o.onStructure(); o.onChange(); };
  const title = path => [o.name, ...path.map(humanize)].filter(Boolean).join(' · ');

  function primitive(parent, key, path) {
    const value = parent[key], name = title(path), id = o.prefix + path.join('.');
    if (typeof value === 'boolean') {
      const box = el('input'); box.type = 'checkbox'; box.checked = value; box.setAttribute('aria-label', name);
      box.onchange = () => { parent[key] = box.checked; o.onChange(); }; return box;
    }
    if (typeof value === 'number') {
      const n = el('input'); n.type = 'number'; n.step = 'any'; n.value = o.invalid.get(id) ?? value; n.setAttribute('aria-label', name);
      if (o.invalid.has(id)) n.setAttribute('aria-invalid', 'true');
      n.oninput = () => {
        if (n.value === '' || !n.checkValidity() || !Number.isFinite(Number(n.value))) { n.setAttribute('aria-invalid', 'true'); o.invalid.set(id, n.value); o.onChange(); o.onError(`Enter a number for ${name}.`); return; }
        n.removeAttribute('aria-invalid'); o.invalid.delete(id); parent[key] = Number(n.value); o.onChange();
      };
      return n;
    }
    const long = typeof value === 'string' && (value.length > 72 || value.includes('\n'));
    const n = el(long ? 'textarea' : 'input'); if (!long) { n.type = 'text'; if (o.values) n.setAttribute('list', o.values); }
    n.value = value ?? ''; n.setAttribute('aria-label', name); if (value === null) n.placeholder = 'Not set';
    n.oninput = () => { parent[key] = value === null && n.value === '' ? null : n.value; o.onChange(); };
    return n;
  }

  function control(parent, key, path) {
    const kind = kindOf(parent[key]);
    return kind === 'list' ? list(parent[key], path) : kind === 'group' ? group(parent[key], path) : primitive(parent, key, path);
  }

  function list(items, path) {
    const box = el('div', undefined, 'vf-list'), name = title(path);
    items.forEach((_, i) => {
      const row = el('div', undefined, kindOf(items[i]) === 'group' ? 'vf-item vf-nested' : 'vf-item');
      row.append(control(items, i, [...path, String(i + 1)]), button('×', () => { items.splice(i, 1); structural(); }, `Remove item ${i + 1} from ${name}`));
      box.append(row);
    });
    if (!items.length) box.append(el('span', 'No items', 'vf-empty'));
    const last = items.at(-1);
    box.append(button('+ Add item', () => { items.push(last === undefined ? '' : typeof last === 'object' && last !== null ? structuredClone(last) : blank(kindOf(last))); structural(); }, `Add item to ${name}`));
    return box;
  }

  function group(obj, path, top = false) {
    const box = el(top ? 'div' : 'fieldset', undefined, top ? 'vf-form' : 'vf-group'), name = title(path);
    const keys = Object.keys(obj).filter(k => !(top && o.skip.includes(k)));
    for (const key of keys) {
      const row = el('div', undefined, 'vf-row'), caption = el('span', humanize(key), 'vf-label');
      row.append(caption, control(obj, key, [...path, key]), button('Remove', () => { delete obj[key]; structural(); }, `Remove field ${humanize(key)}${name ? ' from ' + name : ''}`));
      box.append(row);
    }
    if (!keys.length) box.append(el('span', 'No fields', 'vf-empty'));
    box.append(adder(obj, path, keys));
    return box;
  }

  function adder(obj, path, keys) {
    const row = el('div', undefined, 'vf-add'), where = title(path) || 'this entry';
    const key = el('input'); key.type = 'text'; key.placeholder = 'New field name'; key.setAttribute('aria-label', `New field name in ${where}`); if (o.keys) key.setAttribute('list', o.keys);
    const type = el('select'); type.setAttribute('aria-label', `New field type in ${where}`);
    for (const [value, text] of Object.entries(TYPES)) { const opt = el('option', text); opt.value = value; type.append(opt); }
    const sibling = keys.length ? kindOf(obj[keys[0]]) : 'text'; if (sibling in TYPES) type.value = sibling;
    row.append(key, type, button('Add field', () => {
      const name = key.value.trim();
      if (!name) return o.onError('Enter a field name first.');
      if (Object.hasOwn(obj, name)) return o.onError(`${humanize(name)} already exists here.`);
      obj[name] = blank(type.value); structural();
    }, `Add field to ${where}`));
    return row;
  }

  render();
  return {render};
}

/** A read-only view of a nested value: labeled rows, lists and groups instead of raw text. */
export function valueView(value) {
  const kind = kindOf(value);
  if (kind === 'group') {
    const dl = el('dl', undefined, 'vf-view');
    for (const [key, v] of Object.entries(value)) { const dd = el('dd'); dd.append(valueView(v)); dl.append(el('dt', humanize(key)), dd); }
    if (!dl.children.length) return el('span', 'None', 'vf-empty');
    return dl;
  }
  if (kind === 'list') {
    if (!value.length) return el('span', 'None', 'vf-empty');
    if (value.every(v => kindOf(v) !== 'group' && kindOf(v) !== 'list')) return el('span', value.join(', '));
    const ol = el('ol', undefined, 'vf-view-list'); for (const v of value) { const li = el('li'); li.append(valueView(v)); ol.append(li); } return ol;
  }
  if (kind === 'boolean') return el('span', value ? 'Yes' : 'No');
  if (kind === 'empty') return el('span', 'Not set', 'vf-empty');
  return el('span', String(value));
}
