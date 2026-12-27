"""公開入力、実行予算、グラフ、採点用記録の境界を外部通信なしで検証する"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import httpx
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from evaluation.fixed_inputs import MODEL, PANEL, SINGLE, fixed_text, load_cases, schedule
from evaluation.fixed_provider import CALLS, TOKENS, MeasuredModel, Meter, StopRun
from evaluation.fixed_workflow import Option, SingleOutput, initial, inspect_record
from evaluation.run_baseline import execute


class FixtureProvider:
    """実際の送信直前に渡された入力を記録し、各役割に固定の構造化応答を返す"""

    def __init__(self, case):
        """役割ごとの応答と比較対象を保持する"""
        self.case = case
        self.sent = []
        self.options = [dict(id=f"O{i}", name=f"Plan {i}", summary="example") for i in (1, 2)]
        self.record = dict(
            title="Decision",
            recommendation="O1",
            executive_summary="Outcome",
            rationale="Example",
            recommended_option_id="O1",
            supporting_evidence_ids=["E1"],
            options_considered=[dict(option_id=x["id"], reason="why", disposition="reviewed") for x in self.options],
            criteria_assessment=[dict(criterion=x, assessment="covered") for x in case["decision_criteria"]],
            dissenting_views=["risk"],
            assumptions_and_risks=["assumption"],
            remaining_questions=["cost"],
            action_items=[dict(action="check", owner="team", timing="now")],
        )

    def bind(self, *, response_format):
        """標準グラフで利用する型を呼び出しごとに照合する"""

        schema = response_format["json_schema"]
        assert schema["strict"] is True

        def invoke(messages, config):
            """架空のモデルは与えられた原文と整合する最小限の出力を返す"""
            self.sent.append(messages[-1].content)
            args = {
                "SingleOutput": dict(options=self.options, record=self.record),
                "DecisionBriefOutput": dict(
                    decision_statement="Decide",
                    scope="Local",
                    desired_output="Plan",
                    success_state="OK",
                    decision_criteria=self.case["decision_criteria"],
                ),
                "StrategyOutput": dict(options=[dict(name=x["name"], summary="example") for x in self.options]),
                "ReviewOutput": dict(assessment="OK"),
                "ChallengeOutput": {},
                "SynthesisOutput": dict(recommendation_id="O1", recommendation="yes"),
                "DecisionRecordOutput": self.record,
            }
            return AIMessage(
                content=json.dumps(args[schema["name"]]),
                usage_metadata={
                    "input_tokens": 10,
                    "output_tokens": 5,
                    "total_tokens": 15,
                    "input_token_details": {"cache_read": 0},
                },
                response_metadata={"model_name": MODEL},
            )

        return SimpleNamespace(invoke=invoke)


class ComparisonTest(TestCase):
    """同一条件と停止判定に関する回帰を検出する"""

    def test_schedule_and_both_workflows(self):
        """すべての生成に同じ全文を渡し、回数と履歴を方式別に記録する"""
        cases = load_cases()
        plan = schedule(cases)
        self.assertEqual(len(plan), 18)
        self.assertEqual([x[2] for x in plan[:4]], [SINGLE, PANEL, PANEL, SINGLE])
        case = cases[0]
        fixture = FixtureProvider(case)
        with (
            TemporaryDirectory() as path,
            patch("evaluation.fixed_provider.ChatOpenAI", return_value=fixture) as create,
        ):
            results = []
            for mode in (SINGLE, PANEL):
                results.append(
                    execute(
                        case,
                        dict(method=mode, artifact_id=mode, packet=mode + ".json", trace=mode + "-trace.json"),
                        Path(path),
                    )
                )
            for call in create.call_args_list:
                self.assertEqual(call.kwargs["max_retries"], 0)
            self.assertEqual(len(results[0]["calls"]), 1)
            self.assertFalse(results[0]["checks"]["trace"])
            self.assertGreaterEqual(results[1]["cycles"], 2)
            self.assertTrue(results[1]["checks"]["trace"]["turns"])
            self.assertTrue(all(row["checks"]["common"]["criteria"] for row in results))
            self.assertTrue(all(not row["flags"] for row in results), [r["flags"] for r in results])
            self.assertEqual(len(fixture.sent), sum(len(x["calls"]) for x in results))
            for message in fixture.sent:
                self.assertTrue(message.endswith(fixed_text(case)))

    def test_limits_unknown_usage_and_incomplete(self):
        """上限に収まらない並列要求と使用量不明後の追加要求を禁止する"""
        meter = Meter("case")
        meter.calls = [{}] * (CALLS - 2)
        with self.assertRaises(StopRun):
            meter.check(3)
        meter = Meter("case")
        meter.calls = [dict(input=TOKENS, output=5, cached=0)]
        with self.assertRaises(StopRun):
            meter.check()
        meter = Meter("case", started=-1801)
        with self.assertRaises(StopRun):
            meter.check()
        meter = Meter("case")
        chain = Mock()
        chain.invoke.return_value = AIMessage(content="", response_metadata={"status": "incomplete"})
        meter.invoke(chain, [], {}, 100, SingleOutput)
        self.assertEqual(meter.flags, {"usage_unknown", "incomplete", "fallback"})
        self.assertIsNone(meter.cost())
        with self.assertRaises(StopRun):
            meter.invoke(chain, [], {}, 100, SingleOutput)
        chain.invoke.assert_called_once()

    def test_sdk_retains_tokens_for_invalid_json_with_the_same_strict_schema(self):
        """自動パース時の送信形式を保ち、途中で切れた応答の使用量も記録する"""
        requests = []

        def respond(request):
            """外部送信せず、同じスキーマで完全な応答と途中で切れた応答を返す"""
            requests.append(json.loads(request.content))
            complete = len(requests) < 3
            status = "completed" if complete else "incomplete"
            text = '{"id":"O1","name":"Option","summary":"Summary"}' if complete else '{"id":"O1",'
            return httpx.Response(
                200,
                json={
                    "id": "resp_test",
                    "object": "response",
                    "created_at": 1,
                    "model": MODEL,
                    "status": status,
                    "incomplete_details": None if complete else {"reason": "max_output_tokens"},
                    "error": None,
                    "output": [
                        {
                            "type": "message",
                            "role": "assistant",
                            "id": "msg_test",
                            "status": status,
                            "content": [{"type": "output_text", "text": text, "annotations": []}],
                        }
                    ],
                    "usage": {
                        "input_tokens": 100,
                        "output_tokens": 10,
                        "total_tokens": 110,
                        "input_tokens_details": {"cached_tokens": 0},
                        "output_tokens_details": {"reasoning_tokens": 0},
                    },
                },
            )

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            llm = ChatOpenAI(
                model=MODEL,
                api_key=SecretStr("offline-test"),
                base_url="https://example.invalid/v1",
                http_client=client,
                use_responses_api=True,
                max_retries=0,
                store=False,
            )
            old = llm.with_structured_output(Option, include_raw=True).invoke([HumanMessage("case")])
            meter = Meter("case")
            chain = MeasuredModel(llm, meter, 10).with_structured_output(Option, include_raw=True)
            current = chain.invoke([HumanMessage("case")])
            partial = chain.invoke([HumanMessage("case")])
        self.assertEqual(requests[0]["text"], requests[1]["text"])
        self.assertEqual(current["parsed"], old["parsed"])
        self.assertIsNone(partial["parsed"])
        self.assertEqual(meter.flags, {"incomplete", "fallback"})
        self.assertEqual(meter.tokens, 220)
        self.assertEqual(len(requests), 3)

    def test_truncated_json_keeps_usage_without_repair_or_retry(self):
        """JSON が途中で切れても料金計算に使う使用量は読み取れる"""
        meter = Meter("case")
        chain = Mock()
        chain.invoke.return_value = AIMessage(
            content='{"options": [',
            usage_metadata={
                "input_tokens": 700,
                "output_tokens": 100,
                "total_tokens": 800,
                "input_token_details": {"cache_read": 0},
            },
            response_metadata={"status": "incomplete"},
        )
        result = meter.invoke(chain, [], {}, 100, SingleOutput)
        self.assertIsNone(result["parsed"])
        self.assertEqual(meter.flags, {"incomplete", "fallback"})
        self.assertEqual(meter.tokens, 800)
        cost = meter.cost()
        assert cost is not None
        self.assertAlmostEqual(cost, 0.0024)
        chain.invoke.assert_called_once()

    def test_unknown_source_and_missing_review(self):
        """不正参照の除去や空の履歴で生成失敗を隠さない"""
        case = load_cases()[0]
        state = initial(case)
        state["final_report"] = {"missing_review_perspective_ids": ["risk"], "unresolved_research_request_ids": ["R1"]}
        checks = inspect_record(state, {"supporting_evidence_ids": ["E9"]}, case, True)
        self.assertEqual(checks["invalid_sources"], ["E9"])
        self.assertFalse(checks["trace"]["reviews"])
        self.assertFalse(checks["trace"]["research_retained"])
        self.assertFalse(checks["trace"]["turns"])
        self.assertNotIn("reply_integrity", checks["trace"])
