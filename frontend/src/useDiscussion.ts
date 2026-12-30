import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError } from "./api";
import {
  forgetDiscussion,
  recoverableDiscussionId,
  rememberDiscussion,
} from "./discussionLocation";
import type {
  AgentStartedEvent,
  CreateDiscussion,
  DiscussionView,
} from "./domain/runtime";
import type { DecisionBrief } from "./domain/deliberation";
import { terminalStatuses } from "./utils";

function eventData<T>(event: Event): T {
  return JSON.parse((event as MessageEvent<string>).data) as T;
}

export function useDiscussion() {
  const [discussion, setDiscussion] = useState<DiscussionView | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);
  const restored = useRef(false);

  const refresh = useCallback(async (id: string) => {
    try {
      const next = await api.getDiscussion(id);
      setDiscussion(next);
      rememberDiscussion(next.id);
      return next;
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 404) {
        forgetDiscussion();
        setDiscussion(null);
      }
      throw reason;
    }
  }, []);

  useEffect(() => {
    if (restored.current) return;
    restored.current = true;
    const id = recoverableDiscussionId();
    if (!id) return;
    // Store only the ID in localStorage and restore sensitive content from the server snapshot.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh(id).catch((reason: unknown) => {
      // Return quietly to the start screen when retention limits or a different database leave the ID unavailable.
      if (reason instanceof ApiError && reason.status === 404) return;
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not restore the discussion.",
      );
    });
  }, [refresh]);

  const id = discussion?.id;
  const isTerminal = discussion
    ? terminalStatuses.has(discussion.status)
    : false;
  const eventCursor = discussion?.event_cursor ?? 0;

  useEffect(() => {
    if (!id || isTerminal) {
      return;
    }
    // Subscribe after the snapshot cursor so rerenders cannot apply token deltas twice.
    const source = new EventSource(
      `/api/v1/discussions/${id}/events?after=${eventCursor}`,
    );
    const sync = () => {
      refresh(id).catch((reason: unknown) => {
        setError(
          reason instanceof Error
            ? reason.message
            : "Could not update the status.",
        );
      });
    };
    source.onopen = () => setConnected(true);
    source.onerror = () => {
      setConnected(false);
      // Resync from the persisted REST snapshot when a server restart invalidates the SSE cursor.
      sync();
    };
    source.addEventListener("agent.started", (event) => {
      const payload = eventData<AgentStartedEvent>(event);
      setDiscussion((current) =>
        current
          ? {
              ...current,
              status: "running",
              active_role: payload.role,
              active_round: payload.round,
              active_prompt: payload.input_prompt,
              active_output: "",
            }
          : current,
      );
    });
    source.addEventListener("agent.delta", (event) => {
      const payload = eventData<{ delta: string }>(event);
      setDiscussion((current) =>
        current
          ? { ...current, active_output: current.active_output + payload.delta }
          : current,
      );
    });
    for (const name of [
      "agent.completed",
      "input.required",
      "discussion.completed",
      "discussion.stopped",
      "discussion.failed",
    ]) {
      source.addEventListener(name, sync);
    }
    return () => source.close();
    // Reconnect only when the confirmed snapshot cursor advances to avoid reconnecting mid-stream.
  }, [eventCursor, id, isTerminal, refresh]);

  const runAction = useCallback(
    async <T>(action: () => Promise<T>): Promise<T | undefined> => {
      setBusy(true);
      setError("");
      try {
        return await action();
      } catch (reason) {
        setError(
          reason instanceof Error ? reason.message : "The action failed.",
        );
        return undefined;
      } finally {
        setBusy(false);
      }
    },
    [],
  );

  const start = useCallback(
    async (payload: CreateDiscussion) => {
      const created = await runAction(() => api.createDiscussion(payload));
      if (created) {
        rememberDiscussion(created.id);
        setDiscussion(created);
      }
    },
    [runAction],
  );

  const submitBrief = useCallback(
    async (brief: DecisionBrief) => {
      if (!id) return;
      const next = await runAction(() => api.submitBrief(id, brief));
      if (next) setDiscussion(next);
    },
    [id, runAction],
  );

  const submitDecision = useCallback(
    async (
      action: "accept" | "continue",
      feedback: string,
      targetIssueIds: string[],
    ) => {
      if (!id) return;
      const next = await runAction(() =>
        api.submitDecision(id, action, feedback, targetIssueIds),
      );
      if (next) setDiscussion(next);
    },
    [id, runAction],
  );

  const stop = useCallback(async () => {
    if (!id) return;
    const next = await runAction(() => api.stopDiscussion(id));
    if (next) setDiscussion(next);
  }, [id, runAction]);

  const reset = useCallback(async () => {
    const current = discussion;
    forgetDiscussion();
    setConnected(false);
    setDiscussion(null);
    setError("");
    if (!current) return;
    try {
      let final = current;
      if (!terminalStatuses.has(final.status))
        final = await api.stopDiscussion(final.id);
      if (terminalStatuses.has(final.status))
        await api.deleteDiscussion(final.id);
    } catch {
      // Prioritize a fresh view and leave server-side eviction to the retention limit.
    }
  }, [discussion]);

  return {
    discussion,
    busy,
    error,
    connected: connected && !isTerminal,
    start,
    submitBrief,
    submitDecision,
    stop,
    reset,
  };
}
