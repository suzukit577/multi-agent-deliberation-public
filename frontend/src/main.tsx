import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./styles.css";

/** build mode固有のentryを読み込み、不要なAPI実装やfixtureをbundleから除外する */
async function mountApplication() {
  const Application =
    import.meta.env.MODE === "demo"
      ? (await import("./demo/PublicDemo")).PublicDemo
      : (await import("./App")).default;

  // SSE購読などのeffectがcleanup可能かを開発時に検知するためStrictModeを維持する
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <Application />
    </StrictMode>,
  );
}

void mountApplication();
