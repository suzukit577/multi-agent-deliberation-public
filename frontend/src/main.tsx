import { LanguageProvider } from "./LanguageButton";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./styles.css";

/** Select an entry point at build time to keep live API code and demo fixtures apart. */
async function mountApplication() {
  const Application =
    import.meta.env.MODE === "demo"
      ? (await import("./demo/PublicDemo")).PublicDemo
      : (await import("./App")).default;

  // Keep StrictMode enabled to catch missing cleanup in effects such as SSE subscriptions.
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <LanguageProvider>
        <Application />
      </LanguageProvider>
    </StrictMode>,
  );
}

void mountApplication();
