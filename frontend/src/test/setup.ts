import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";

beforeEach(() => {
  // Clear browser storage between tests so reconnect IDs cannot affect the start screen.
  localStorage.clear();
});

afterEach(() => {
  // Remove the previous DOM before the next query regardless of Vitest globals.
  cleanup();
});
