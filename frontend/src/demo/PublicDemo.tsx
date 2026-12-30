import { useText, useLanguage } from "../language";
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
  /** Respect reduced motion before starting playback. */
  return (
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
  );
}

/** Use the fictional scenario for the checkpoints and decision record. */
export function PublicDemo() {
  const t = useText();
  const { language } = useLanguage();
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
    /** Manual selection stops playback so the next timer cannot advance the stage. */
    setStage(next);
    setPlaying(false);
  }

  return (
    <div className="app-shell public-demo">
      <AppHeader badge="Public demo" />
      <section className="demo-controls" aria-label={t("Demo playback")}>
        <div className="demo-disclosure">
          <ShieldCheck size={17} />
          <span>
            {language === "ja"
              ? "架空の事例を使ったデモです。API の呼び出し、検索、保存は行いません。"
              : "This scripted example uses fictional data. It makes no API calls, runs no searches and saves nothing."}
          </span>
        </div>
        <div className="demo-stage-controls">
          <div className="demo-segments" role="group" aria-label={t("Stage")}>
            {publicDemoStageLabels.map((item) => (
              <button
                key={item.id}
                type="button"
                className={stage === item.id ? "selected" : ""}
                aria-pressed={stage === item.id}
                onClick={() => selectStage(item.id)}
              >
                {t(item.label)}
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
            {playing ? t("Pause") : t("Autoplay")}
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
          connectionLabel={t("Sample data")}
        />
      </div>
    </div>
  );
}
