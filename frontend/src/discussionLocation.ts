const STORAGE_KEY = "multi-agent-deliberation.active-discussion";
const QUERY_KEY = "discussion";

/** URLで明示されたsessionを優先し、なければ直前に開いたIDを返す */
export function recoverableDiscussionId(): string {
  const fromUrl = new URL(window.location.href).searchParams
    .get(QUERY_KEY)
    ?.trim();
  return fromUrl || localStorage.getItem(STORAGE_KEY) || "";
}

/** session内容を露出せずIDだけをURLとlocalStorageへ記録する */
export function rememberDiscussion(id: string): void {
  localStorage.setItem(STORAGE_KEY, id);
  const url = new URL(window.location.href);
  url.searchParams.set(QUERY_KEY, id);
  window.history.replaceState(null, "", url);
}

/** 新規開始時に復元先を両方から除き、古いsessionへ戻らないようにする */
export function forgetDiscussion(): void {
  localStorage.removeItem(STORAGE_KEY);
  const url = new URL(window.location.href);
  url.searchParams.delete(QUERY_KEY);
  window.history.replaceState(null, "", url);
}
