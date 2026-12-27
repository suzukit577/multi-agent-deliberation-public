"""agentの正規化、引用抽出、障害時フォールバックを検証する"""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx2
from openai import AuthenticationError

from agents.decision_editor import _fallback_record
from agents.facilitator import _fallback_synthesis, run_brief, run_synthesis
from agents.facilitator_models import SynthesisOutput
from agents.researcher import _extract_response, run_researcher
from agents.reviewer import _run_one
from agents.strategist import _fallback_options
from deliberation.evidence import merge_evidence
from deliberation.roles import PERSPECTIVES, normalize_perspectives
from deliberation.state import AgentState, build_initial_state


def _state() -> AgentState:
    """agent単体テストに必要なBriefと選択肢を持つstateを返す"""
    state = build_initial_state("導入方法を決める", model="gpt-test")
    state["brief"] = {
        "decision_statement": "導入方法を決める",
        "success_state": "実行案を選べる",
        "selected_perspectives": ["operations", "risk", "technology"],
    }
    state["options"], state["strategy"] = _fallback_options(state)
    state["challenge"] = {"missing_evidence": ["費用根拠"]}
    state["research_backlog"] = [
        {
            "id": "RQ1",
            "question": "費用根拠は何か",
            "status": "pending",
            "priority": "high",
            "created_cycle": 0,
        }
    ]
    return state


class DeliberationAgentTest(unittest.TestCase):
    """LLM出力が不完全でも参照整合性と判断材料を失わないことを保護する"""

    def test_citations_are_linked_per_output_block_and_deduplicated(self) -> None:
        """block内indexを使ってMarkdown citationと一意なEvidence IDを作る"""
        first = "## [RQ1]\n市場は拡大しています。"
        second = "導入率も上昇しています。"
        response = SimpleNamespace(
            output=[
                SimpleNamespace(
                    type="message",
                    content=[
                        SimpleNamespace(
                            type="output_text",
                            text=first,
                            annotations=[
                                SimpleNamespace(
                                    type="url_citation",
                                    start_index=3,
                                    end_index=5,
                                    title="市場資料",
                                    url="https://example.com/report#section",
                                )
                            ],
                        ),
                        SimpleNamespace(
                            type="output_text",
                            text=second,
                            annotations=[
                                SimpleNamespace(
                                    type="url_citation",
                                    start_index=0,
                                    end_index=3,
                                    title="市場資料",
                                    url="https://example.com/report",
                                )
                            ],
                        ),
                    ],
                )
            ]
        )

        summary, evidence = _extract_response(response, [], 1, ["RQ1"])

        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]["id"], "E1")
        self.assertNotIn("#section", evidence[0]["url"])
        self.assertEqual(evidence[0]["research_question_ids"], ["RQ1"])
        self.assertEqual(evidence[0]["source_domain"], "example.com")
        self.assertIn("[市場資料](https://example.com/report)", summary)

    def test_search_failure_is_visible_and_does_not_abort_deliberation(self) -> None:
        """Hosted Web Search障害をwarningへ変換し、空のEvidenceで継続する"""
        state = _state()
        with patch("agents.researcher.get_responses_client", side_effect=RuntimeError("offline")):
            summary, evidence, warnings, metrics = run_researcher(state)

        self.assertEqual(summary, "")
        self.assertEqual(evidence, [])
        self.assertIn("Web search failed", warnings[0])
        self.assertFalse(metrics["structured_ok"])
        self.assertNotIn("parsing_error", metrics)

    def test_authentication_error_is_not_converted_to_fallback(self) -> None:
        """認証失敗を暫定成果物へ変換せず、workerがrunをfailedにできるよう再送出する"""
        response = httpx2.Response(
            401,
            request=httpx2.Request("POST", "https://api.openai.com/v1/responses"),
        )
        error = AuthenticationError("unauthorized", response=response, body=None)
        llm = MagicMock()
        llm.with_structured_output.side_effect = error

        with self.assertRaises(AuthenticationError):
            run_brief(llm, _state())

    def test_existing_evidence_can_answer_a_new_research_request(self) -> None:
        """同じURLを複製せず、既存Evidenceへ新しいRQ参照を追加する"""
        text = "## [RQ2]\n既存資料でも確認できます。"
        response = SimpleNamespace(
            output=[
                SimpleNamespace(
                    type="message",
                    content=[
                        SimpleNamespace(
                            type="output_text",
                            text=text,
                            annotations=[
                                SimpleNamespace(
                                    type="url_citation",
                                    start_index=10,
                                    end_index=14,
                                    title="既存資料",
                                    url="https://example.com/report",
                                )
                            ],
                        )
                    ],
                )
            ]
        )
        existing = [
            {
                "id": "E1",
                "title": "既存資料",
                "url": "https://example.com/report",
                "claim": "既存の主張",
                "research_question_ids": ["RQ1"],
            }
        ]

        _, updates = _extract_response(response, existing, 2, ["RQ2"])
        merged = merge_evidence(existing, updates).items

        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["research_question_ids"], ["RQ1", "RQ2"])

    def test_evidence_limit_preserves_referenced_items_and_reports_discard(self) -> None:
        """全Evidenceが参照中なら新規項目を黙って保存済み扱いにしない"""
        existing = [{"id": f"E{index}", "url": f"https://example.com/{index}"} for index in range(1, 13)]
        protected = {item["id"] for item in existing}

        result = merge_evidence(existing, [{"id": "E13", "url": "https://example.com/13"}], protected_ids=protected)

        self.assertEqual([item["id"] for item in result.items], [item["id"] for item in existing])
        self.assertEqual(result.discarded_ids, ["E13"])

    def test_evidence_limit_replaces_only_old_unreferenced_items(self) -> None:
        """上限到達時は参照中Evidenceを残し、最古の未参照項目だけを置換する"""
        existing = [{"id": f"E{index}", "url": f"https://example.com/{index}"} for index in range(1, 13)]

        result = merge_evidence(
            existing,
            [{"id": "E13", "url": "https://example.com/13"}],
            protected_ids={"E1", "E2"},
        )

        self.assertEqual(result.evicted_ids, ["E3"])
        self.assertEqual(result.items[2]["id"], "E13")
        self.assertEqual(result.items[:2], existing[:2])

    def test_later_strategist_fallback_preserves_existing_options(self) -> None:
        """再設計失敗時にレビュー済みOptionを汎用案へ置き換えない"""
        state = _state()
        state["options"][0]["name"] = "既存案"

        options, strategy = _fallback_options(state)

        self.assertEqual(options[0]["name"], "既存案")
        self.assertEqual(strategy["status"], "fallback")

    def test_reviewer_parse_failure_is_not_reported_as_no_concern(self) -> None:
        """専門レビュー取得失敗を空の正常評価と区別する"""
        with patch(
            "agents.reviewer.invoke_structured",
            return_value=(None, {"structured_ok": False, "output_incomplete": True}),
        ):
            evaluation, _ = _run_one(MagicMock(), _state(), PERSPECTIVES["risk"])

        self.assertEqual(evaluation["status"], "incomplete")
        self.assertEqual(evaluation["assessment"], "")

    def test_successful_empty_issue_updates_remain_empty(self) -> None:
        """正常な統合結果の更新なし判断へ失敗時の論点を注入しない"""
        parsed = SynthesisOutput(recommendation_id="O2", recommendation="限定的な試行", issue_updates=[])
        with patch("agents.facilitator.invoke_structured", return_value=(parsed, {"structured_ok": True})):
            result, _ = run_synthesis(MagicMock(), _state())

        self.assertEqual(result["issue_updates"], [])

    def test_decision_record_keeps_audit_ids_outside_text_limit(self) -> None:
        """表示上限に関係なく未解決論点・調査・未取得レビューを監査fieldへ残す"""
        state = _state()
        state["issue_ledger"] = [
            {"id": f"I{index}", "issue": f"未解決論点{index}", "status": "open"} for index in range(1, 7)
        ]
        state["research_backlog"] = [
            {"id": f"RQ{index}", "question": f"未完了調査{index}", "status": "unresolved"} for index in range(1, 5)
        ]
        state["evaluations"] = [
            {"perspective_id": "risk", "status": "fallback"},
            {"perspective_id": "operations", "status": "ok"},
        ]
        state["research_warnings"] = ["検索警告"]

        record = _fallback_record(state)

        self.assertEqual(record["open_issue_ids"], [f"I{index}" for index in range(1, 7)])
        self.assertEqual(record["unresolved_research_request_ids"], [f"RQ{index}" for index in range(1, 5)])
        self.assertEqual(record["missing_review_perspective_ids"], ["risk"])
        self.assertEqual(record["warnings"], ["検索警告"])

    def test_unsafe_citation_is_not_exposed_to_the_ui(self) -> None:
        """検索結果由来の危険または不正なURLをEvidenceやMarkdown linkとして公開しない"""
        text = "不正な出典です。"
        unsafe_urls = (
            "javascript:alert(1)",
            "https://user:password@example.com/report",  # pragma: allowlist secret
            "https://example.com:invalid/report",
            "https://example.com\njavascript:alert(1)",
        )
        for unsafe_url in unsafe_urls:
            with self.subTest(url=unsafe_url):
                response = SimpleNamespace(
                    output=[
                        SimpleNamespace(
                            type="message",
                            content=[
                                SimpleNamespace(
                                    type="output_text",
                                    text=text,
                                    annotations=[
                                        SimpleNamespace(
                                            type="url_citation",
                                            start_index=0,
                                            end_index=5,
                                            title="不正URL",
                                            url=unsafe_url,
                                        )
                                    ],
                                )
                            ],
                        )
                    ]
                )

                summary, evidence = _extract_response(response, [], 1)

                self.assertEqual(summary, text)
                self.assertEqual(evidence, [])
                self.assertNotIn("](", summary)

    def test_fallback_synthesis_preserves_recommendation_and_evidence_gap(self) -> None:
        """統合失敗時も暫定推奨と重大な不足情報をcheckpointへ残す"""
        result = _fallback_synthesis(_state())

        self.assertEqual(result["recommendation_id"], "O2")
        self.assertIn("費用根拠", result["open_questions"])
        self.assertTrue(result["needs_more_research"])

    def test_perspective_selection_is_registered_unique_and_bounded(self) -> None:
        """動的Panelが任意ロール生成にならず、登録済み視点だけを使う"""
        result = normalize_perspectives(["risk", "unknown", "risk", "finance"], 3)

        self.assertEqual(result, ["risk", "finance", "operations"])


if __name__ == "__main__":
    unittest.main()
