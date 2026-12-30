import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

const projectRoot = fileURLToPath(new URL("..", import.meta.url));

/** Share the root APP_PORT between FastAPI and the Vite proxy. */
export default defineConfig(({ mode }) => {
  const environment = loadEnv(mode, projectRoot, "");
  const configuredPort = Number(
    process.env.APP_PORT || environment.APP_PORT || 8000,
  );
  const backendPort =
    Number.isInteger(configuredPort) &&
    configuredPort > 0 &&
    configuredPort <= 65535
      ? configuredPort
      : 8000;

  return {
    plugins: [react()],
    // Support subdirectory hosting and include notices for bundled dependencies.
    base: mode === "demo" ? "./" : "/",
    build: {
      license:
        mode === "demo" ? { fileName: "third-party-licenses.txt" } : false,
    },
    server: {
      // Use the same backend URL during development to keep the API key out of the browser.
      proxy:
        mode === "demo"
          ? undefined
          : {
              "/api": `http://127.0.0.1:${backendPort}`,
            },
    },
    test: {
      environment: "jsdom",
      setupFiles: "./src/test/setup.ts",
      // Keep Playwright suites outside Vitest so each runner owns its browser lifecycle.
      include: ["src/**/*.test.{ts,tsx}"],
    },
  };
});
