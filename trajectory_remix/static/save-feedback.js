/** Save-button feedback: spinner while saving, "Saved!" on success, back to normal after 2 s. */

export const SAVED_MS = 2000;
const timers = new WeakMap();

const reset = (button, label) => {
  button.classList.remove('saving', 'saved');
  button.removeAttribute('aria-busy');
  button.textContent = label;
};

/** Run `task` while showing a spinner on `button`; show "Saved!" if it resolves. Errors propagate. */
export async function withSaveFeedback(button, task) {
  if (!button) return task();
  clearTimeout(timers.get(button));
  const label = button.dataset.saveLabel || button.textContent;
  button.dataset.saveLabel = label;
  button.classList.remove('saved');
  button.classList.add('saving');
  button.setAttribute('aria-busy', 'true');
  const spinner = document.createElement('span');
  spinner.className = 'spinner';
  spinner.setAttribute('aria-hidden', 'true');
  button.replaceChildren(spinner, document.createTextNode(' Saving…'));
  try {
    const result = await task();
    button.classList.remove('saving');
    button.removeAttribute('aria-busy');
    button.classList.add('saved');
    button.textContent = 'Saved!';
    timers.set(button, setTimeout(() => reset(button, label), SAVED_MS));
    return result;
  } catch (error) {
    reset(button, label);
    throw error;
  }
}
