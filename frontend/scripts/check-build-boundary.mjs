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

/** Recursively combine the text assets served from the build directory. */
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
  throw new Error(
    "Build the live application and the public demo before running this check.",
  );
}

const liveAssets = readTextAssets(liveDirectory);
const demoAssets = readTextAssets(demoDirectory);

// Check the actual artifacts for demo fixtures to keep the static demo out of FastAPI.
if (demoMarkers.some((marker) => liveAssets.includes(marker))) {
  throw new Error("The live build includes public demo fixtures.");
}
if (!demoMarkers.every((marker) => demoAssets.includes(marker))) {
  throw new Error("The public demo build is missing the fixed fixtures.");
}

if (demoAssets.includes("/api/v1")) {
  throw new Error("The static demo includes live API paths.");
}
const notices = readFileSync(
  join(demoDirectory, "third-party-licenses.txt"),
  "utf8",
);
if (!notices.includes("lucide-react") || !notices.includes("react-dom")) {
  throw new Error("The public demo is missing required license notices.");
}

console.log("Live and demo build artifacts are isolated");
