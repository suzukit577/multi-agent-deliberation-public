import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";

import { chromium } from "@playwright/test";
import gifenc from "gifenc";
import { PNG } from "pngjs";

const { GIFEncoder, applyPalette, quantize } = gifenc;

const serverUrl = "http://127.0.0.1:4173";
const outputPath = resolve(
  process.argv[2] || "../docs/assets/multi-agent-deliberation-demo.gif",
);
const frameDirectory = join(
  tmpdir(),
  `multi-agent-deliberation-demo-${process.pid}`,
);
const stages = ["Brief", "Discussion", "Decision", "Final record"];

/** Bound the wait for Vite so a startup failure cannot hang the test. */
async function waitForServer() {
  for (let attempt = 0; attempt < 80; attempt += 1) {
    try {
      const response = await fetch(serverUrl);
      if (response.ok) return;
    } catch {
      // A refused connection during startup can succeed on the next attempt.
    }
    await new Promise((resolveDelay) => setTimeout(resolveDelay, 250));
  }
  throw new Error("Could not start the Vite server for the public demo.");
}

/** Capture each stage at a fixed browser viewport and assemble a GIF for the README. */
async function capture() {
  mkdirSync(frameDirectory, { recursive: true });
  const npmCommand = process.platform === "win32" ? "npm.cmd" : "npm";
  const server = spawn(npmCommand, ["run", "dev:demo"], { stdio: "ignore" });
  try {
    await waitForServer();
    const browser = await chromium.launch();
    const page = await browser.newPage({
      viewport: { width: 1280, height: 800 },
      deviceScaleFactor: 1,
    });
    await page.goto(serverUrl);

    const paths = [];
    for (const [index, stage] of stages.entries()) {
      await page.getByRole("button", { name: stage }).click();
      await page.waitForTimeout(350);
      const path = join(frameDirectory, `${index}.png`);
      await page.screenshot({ path });
      paths.push(path);
    }
    await browser.close();

    const gif = GIFEncoder();
    paths.forEach((path, index) => {
      const png = PNG.sync.read(readFileSync(path));
      const rgba = new Uint8Array(png.data);
      const palette = quantize(rgba, 256);
      const indexed = applyPalette(rgba, palette);
      gif.writeFrame(indexed, png.width, png.height, {
        palette,
        delay: index === paths.length - 1 ? 3200 : 2200,
        repeat: 0,
      });
    });
    gif.finish();
    mkdirSync(dirname(outputPath), { recursive: true });
    writeFileSync(outputPath, gif.bytes());
  } finally {
    server.kill("SIGTERM");
    rmSync(frameDirectory, { recursive: true, force: true });
  }
}

await capture();
