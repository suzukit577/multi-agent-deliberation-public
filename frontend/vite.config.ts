import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

const projectRoot = fileURLToPath(new URL("..", import.meta.url));

/** rootのAPP_PORTを共有し、FastAPIとVite proxyの接続先を一致させる */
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
    // サブディレクトリからの配信に対応し、同梱ライブラリの権利表示を添える
    base: mode === "demo" ? "./" : "/",
    build: {
      license:
        mode === "demo" ? { fileName: "third-party-licenses.txt" } : false,
    },
    server: {
      // APIキーをブラウザーへ渡さず、開発時もbackend経由の同一URLとして扱う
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
      // Playwright suiteをVitestへ読み込まず、browser lifecycleを各runnerへ分離する
      include: ["src/**/*.test.{ts,tsx}"],
    },
  };
});
