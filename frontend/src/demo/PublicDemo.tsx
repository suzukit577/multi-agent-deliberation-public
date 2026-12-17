import { Pause, Play, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { AppHeader } from "../components/AppHeader";
import { DiscussionWorkspace } from "../components/DiscussionWorkspace";
import { publicDemoConfig } from "./publicDemoConfig";
import {
  publicDemoDiscussion,
  publicDemoStageLabels,
  type PublicDemoStage,
} from "./publicDemoScenario";

const AUTO_ADVANCE_MS = 6500;

function prefersReducedMotion(): boolean {
  /** browserが指定した動きの抑制を、初期自動再生より優先する */
  return (
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
  );
}

/** 架空fixtureだけでHuman Checkpointと意思決定記録を再生する */
export function PublicDemo() {
  const [stage, setStage] = useState<PublicDemoStage>("brief");
  const [playing, setPlaying] = useState(() => !prefersReducedMotion());
  const stageIndex = publicDemoStageLabels.findIndex(
    (item) => item.id === stage,
  );
  const discussion = publicDemoDiscussion(stage);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => {
      const nextIndex = (stageIndex + 1) % publicDemoStageLabels.length;
      setStage(publicDemoStageLabels[nextIndex].id);
    }, AUTO_ADVANCE_MS);
    return () => window.clearTimeout(timer);
  }, [playing, stageIndex]);

  function selectStage(next: PublicDemoStage) {
    /** 手動選択後の意図しない画面遷移を避けるため、自動再生も停止する */
    setStage(next);
    setPlaying(false);
  }

  return (
    <div className="app-shell public-demo">
      <AppHeader badge="Public demo" />
      <section className="demo-controls" aria-label="Demo playback">
        <div className="demo-disclosure">
          <ShieldCheck size={17} />
          <span>
            This scripted example uses fictional data. It makes no API calls,
            runs no searches and saves nothing.
          </span>
        </div>
        <div className="demo-stage-controls">
          <div className="demo-segments" role="group" aria-label="Stage">
            {publicDemoStageLabels.map((item) => (
              <button
                key={item.id}
                type="button"
                className={stage === item.id ? "selected" : ""}
                aria-pressed={stage === item.id}
                onClick={() => selectStage(item.id)}
              >
                {item.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            className="icon-text-button demo-play-button"
            aria-pressed={playing}
            onClick={() => setPlaying((current) => !current)}
          >
            {playing ? <Pause size={15} /> : <Play size={15} />}
            {playing ? "Pause" : "Autoplay"}
          </button>
        </div>
      </section>
      <div
        className="demo-stage"
        key={stage}
        data-demo-stage={stage}
        onFocusCapture={() => setPlaying(false)}
        onPointerDownCapture={() => setPlaying(false)}
      >
        <DiscussionWorkspace
          config={publicDemoConfig}
          busy={false}
          connected={stage === "deliberation"}
          discussion={discussion}
          onBrief={async () => selectStage("deliberation")}
          onDecision={async (action) =>
            selectStage(action === "accept" ? "record" : "deliberation")
          }
          artifactsEnabled={false}
          connectionLabel="Sample data"
        />
      </div>
    </div>
  );
}
