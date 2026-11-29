/* Save the project-settings draft. A save edited from an older revision is merged on the server;
   values both saves changed open the conflict resolver. When a clash can't be merged or listed
   (or the resolved retry clashes again), offer a force save that overwrites the latest settings. */

const isConflict = error => error?.data?.code === 'revision_conflict';
const NOT_SAVED = 'Not saved: project settings changed since you opened them.';

/** PUT `body` ({settings, expected_revision}); `resolve(conflicts)` gives resolutions or null,
    `confirmForce(message)` says whether to overwrite. Resolves to the saved settings record. */
export async function saveSettingsDraft(body, {api, resolve, confirmForce}) {
  let error;
  try { return await api('/settings', 'PUT', body); } catch (e) { if (!isConflict(e)) throw e; error = e; }
  const conflicts = error.data.conflicts;
  if (Array.isArray(conflicts) && conflicts.length) {
    const resolutions = await resolve(conflicts);
    if (!resolutions) throw new Error(`${NOT_SAVED} The conflict was not resolved.`);
    try { return await api('/settings', 'PUT', {...body, resolutions}); } catch (e) { if (!isConflict(e)) throw e; error = e; }
  }
  if (!await confirmForce(error.message)) throw new Error(NOT_SAVED);
  return api('/settings', 'PUT', {...body, force: true});
}

/** The confirm prompt for a force save. */
export const forceSaveQuestion = detail =>
  `Your settings could not be merged with the latest saved version.\n\n${detail}\n\nForce save? Your version replaces the saved settings, including any changes made elsewhere since you opened them.`;
