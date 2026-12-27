import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("api client", () => {
  it("submits human decisions through the typed intervention collection", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ id: "d1" }), { status: 202 }),
      );
    vi.stubGlobal("fetch", fetchMock);

    await api.submitDecision("d1", "continue", "費用を再調査する", ["I1"]);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/discussions/d1/interventions",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          type: "decision_submission",
          action: "continue",
          feedback: "費用を再調査する",
          target_issue_ids: ["I1"],
        }),
      }),
    );
  });

  it("displays the validation message without exposing the submitted input", async () => {
    const detail = [
      {
        msg: "Value error, Enter a decision question.",
        input: "not for display",
      },
    ];
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify({ detail }), { status: 422 }),
        ),
    );

    await expect(
      api.createDiscussion({
        question: " ",
        context: "",
        constraints: [],
        stakeholders: [],
        run_profile: "focused",
        model: "gpt-test",
        reasoning_effort: "low",
        web_search_enabled: false,
      }),
    ).rejects.toMatchObject({
      status: 422,
      message: "Enter a decision question.",
    });
  });

  it("accepts an empty 204 response when deleting a discussion", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(api.deleteDiscussion("d1")).resolves.toBeUndefined();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/discussions/d1",
      expect.objectContaining({ method: "DELETE" }),
    );
  });
});
