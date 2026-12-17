import { existsSync, readdirSync, readFileSync } from "node:fs";
import { extname, join } from "node:path";
import { fileURLToPath } from "node:url";

const frontendDirectory = fileURLToPath(new URL("..", import.meta.url));
const liveDirectory = join(frontendDirectory, "dist");
const demoDirectory = join(frontendDirectory, "dist-demo");
const demoMarkers = [
  "This scripted example uses fictional data",
  "Should we offer evening consultations online?",
];
const textExtensions = new Set([
  ".css",
  ".html",
  ".js",
  ".json",
  ".map",
  ".txt",
]);

/** build先を再帰的に読み、配信されるtext assetの内容を結合する */
function readTextAssets(directory) {
  return readdirSync(directory, { withFileTypes: true })
    .flatMap((entry) => {
      const path = join(directory, entry.name);
      if (entry.isDirectory()) return [readTextAssets(path)];
      return textExtensions.has(extname(path))
        ? [readFileSync(path, "utf8")]
        : [];
    })
    .join("\n");
}

if (!existsSync(liveDirectory) || !existsSync(demoDirectory)) {
  throw new Error("通常版と公開デモの両方をbuildしてから検査してください");
}

const liveAssets = readTextAssets(liveDirectory);
const demoAssets = readTextAssets(demoDirectory);

// 固定fixtureの混入を実artifactで検出し、FastAPIがデモを配信する回帰を防ぐ
if (demoMarkers.some((marker) => liveAssets.includes(marker))) {
  throw new Error("通常版buildに公開デモのfixtureが混入しています");
}
if (!demoMarkers.every((marker) => demoAssets.includes(marker))) {
  throw new Error("公開デモbuildに固定fixtureが含まれていません");
}

if (demoAssets.includes("/api/v1")) {
  throw new Error("静的デモに通常版のAPIパスが混入しています");
}
const notices = readFileSync(
  join(demoDirectory, "third-party-licenses.txt"),
  "utf8",
);
if (!notices.includes("lucide-react") || !notices.includes("react-dom")) {
  throw new Error("公開デモの権利表示が不足しています");
}

console.log("Live and demo build artifacts are isolated");
