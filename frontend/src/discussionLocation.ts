const STORAGE_KEY = "multi-agent-deliberation.active-discussion";
const QUERY_KEY = "discussion";

/** Prefer an explicit session in the URL and otherwise return the last opened ID. */
export function recoverableDiscussionId(): string {
  const fromUrl = new URL(window.location.href).searchParams
    .get(QUERY_KEY)
    ?.trim();
  return fromUrl || localStorage.getItem(STORAGE_KEY) || "";
}

/** Store only the session ID in the URL and localStorage to avoid exposing session contents. */
export function rememberDiscussion(id: string): void {
  localStorage.setItem(STORAGE_KEY, id);
  const url = new URL(window.location.href);
  url.searchParams.set(QUERY_KEY, id);
  window.history.replaceState(null, "", url);
}

/** Clear both references on a fresh start so the client cannot reopen the old session. */
export function forgetDiscussion(): void {
  localStorage.removeItem(STORAGE_KEY);
  const url = new URL(window.location.href);
  url.searchParams.delete(QUERY_KEY);
  window.history.replaceState(null, "", url);
}
