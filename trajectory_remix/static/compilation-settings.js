/* Project settings that shape compiled trajectories: physical slot count and header format. */
const node = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
const field = (text, control) => { const n = node('label', text); n.append(control); return n; };

/** A "Compilation" section editing physical_slots and header_slot through the shared draft. */
export function compilationSettings(current, write, input) {
  const section = node('details', undefined, 'settings-subsection'), grid = node('div', undefined, 'settings-grid');
  section.append(node('summary', 'Compilation'));
  const slots = input('Physical window slots', current().physical_slots ?? 9, value => {
    if (Number.isInteger(value) && value >= 2 && value <= 257) write(d => { d.physical_slots = value; });
  }, 'number');
  slots.min = 2; slots.max = 257; slots.step = 1;
  const slotsField = field('Physical window slots', slots);
  slotsField.append(node('span', 'Slots your model has, including the spare Available window. A trajectory with more windows open at once fails to preview or export.', 'settings-help'));
  const header = node('input'); header.type = 'checkbox'; header.checked = current().header_slot === true;
  header.setAttribute('aria-label', 'Write slot in window headers');
  header.onchange = () => write(d => { d.header_slot = header.checked; });
  const headerField = node('label', undefined, 'checkbox'); headerField.append(header, ' Write the slot number in each window header');
  grid.append(slotsField, headerField);
  section.append(grid, node('p', 'Turn the header slot on if your training setup reads a window\'s slot from its header to resolve window references. Leave it off if slot identity reaches the model another way, such as slot embeddings.', 'settings-help'));
  return section;
}
