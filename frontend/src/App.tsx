import { useText } from "./language";
import { FileText } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { AppHeader } from "./components/AppHeader";
import { DiscussionWorkspace } from "./components/DiscussionWorkspace";
import { StartView } from "./components/StartView";
import { api } from "./api";
import type { RuntimeConfig } from "./domain/runtime";
import { useDiscussion } from "./useDiscussion";
import { terminalStatuses } from "./utils";

/** Combine runtime settings and session state to switch between setup and discussion. */
export default function App() {
  const t = useText();
  const [config, setConfig] = useState<RuntimeConfig | null>(null);
  const [configError, setConfigError] = useState("");
  const controls = useDiscussion();

  useEffect(() => {
    api
      .config()
      .then(setConfig)
      .catch((reason: unknown) => {
        setConfigError(
          reason instanceof Error
            ? reason.message
            : "Could not retrieve settings.",
        );
      });
  }, []);

  const canStop = useMemo(
    () =>
      controls.discussion &&
      !terminalStatuses.has(controls.discussion.status) &&
      controls.discussion.status !== "stopping",
    [controls.discussion],
  );

  return (
    <div className="app-shell">
      <AppHeader
        status={controls.discussion?.status}
        busy={controls.busy}
        canStop={Boolean(canStop)}
        onStop={controls.stop}
        onReset={controls.discussion ? controls.reset : undefined}
      />

      {(controls.error || configError) && (
        <div className="global-error" role="alert">
          {controls.error || configError}
        </div>
      )}

      {!config ? (
        <div className="app-loading">
          <FileText size={22} />
          <span>
            {configError
              ? "Could not load settings"
              : t("Loading Multi-Agent Deliberation…")}
          </span>
        </div>
      ) : controls.discussion ? (
        <DiscussionWorkspace
          config={config}
          busy={controls.busy}
          connected={controls.connected}
          discussion={controls.discussion}
          onBrief={controls.submitBrief}
          onDecision={controls.submitDecision}
        />
      ) : (
        <StartView
          config={config}
          busy={controls.busy}
          onStart={controls.start}
        />
      )}
    </div>
  );
}
