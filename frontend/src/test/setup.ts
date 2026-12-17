import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";

beforeEach(() => {
  // 再接続IDがテストをまたいで開始画面へ影響しないよう、ブラウザー保存領域を毎回消す
  localStorage.clear();
});

afterEach(() => {
  // Vitestのglobal設定に依存せず、前テストのDOMが次のqueryへ混入するのを防ぐ
  cleanup();
});
