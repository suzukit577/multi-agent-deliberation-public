"""公開入力、実行予算、グラフ、採点用記録の境界を外部通信なしで検証する"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import httpx
import httpx2
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from openai import RateLimitError
from pydantic import SecretStr

from evaluation.fixed_inputs import FOCUSED, MODEL, PANEL, SINGLE, fixed_text, load_cases, schedule
from evaluation.fixed_provider import CALLS, TOKENS, MeasuredModel, Meter, StopRun
from evaluation.fixed_workflow import Option, SingleOutput, initial, inspect_record
from evaluation.run_baseline import ROOT, check_trial_budget, execute, manifest, revision
from evaluation.summarize_baseline import summarize
from settings import settings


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

    def test_revision_requires_a_clean_checkout_and_system_git(self):
        """変更があれば版を採用せず、固定の引数と実行先でだけ版を確認する"""
        with (
            patch("evaluation.run_baseline.shutil.which", return_value="git") as which,
            patch("evaluation.run_baseline.subprocess.check_output") as command,
        ):
            with self.assertRaises(ValueError):
                revision()
            command.assert_not_called()
            which.return_value = "/usr/bin/git"
            command.side_effect = [b"?? changed", b"", b"revision-id\n"]
            with self.assertRaises(ValueError):
                revision()
            command.assert_called_once_with(["/usr/bin/git", "status", "--porcelain"], cwd=ROOT, shell=False)
            self.assertEqual(revision(), "revision-id")
            command.assert_called_with(["/usr/bin/git", "rev-parse", "HEAD"], cwd=ROOT, shell=False)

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

    def test_all_planned_trials_produce_distinct_review_packets_offline(self):
        """3事例の全反復を混ぜず、方式や使用量を伏せた採点資料と集計へ対応付ける"""
        cases = load_cases()
        with patch("evaluation.run_baseline.revision", return_value="a" * 40):
            plan = manifest(cases)
        with TemporaryDirectory() as path:
            root = Path(path)
            (root / "review").mkdir()
            (root / "audit").mkdir()
            rows = []
            for (case, _, _), trial in zip(schedule(cases), plan["trials"], strict=True):
                with patch("evaluation.fixed_provider.ChatOpenAI", return_value=FixtureProvider(case)):
                    rows.append(execute(case, trial, root))
                packet = json.loads((root / trial["packet"]).read_text())
                self.assertEqual(packet["artifact_id"], trial["artifact_id"])
                self.assertEqual(packet["input"], case["original"])
                self.assertTrue({"method", "model", "calls", "estimated_usd"}.isdisjoint(packet))
            result = summarize(plan, rows)
            self.assertEqual(result["counts"], {SINGLE: {"complete": 9}, PANEL: {"complete": 9}})
            self.assertCountEqual(plan["review_order"], [row["artifact_id"] for row in rows])

    def test_focused_plan_preserves_inputs_and_reaches_the_editor_after_one_round(self):
        """3事例とも単独と短い合議を別々に記録し、最終生成と2視点の取得を確認する"""
        cases = load_cases()
        with patch("evaluation.run_baseline.revision", return_value="b" * 40):
            plan = manifest(cases, "focused", 10)
        self.assertEqual(plan["max_usd"], 10)
        rows = []
        with TemporaryDirectory() as path:
            root = Path(path)
            (root / "audit").mkdir()
            (root / "review").mkdir()
            for (case, _, mode), trial in zip(schedule(cases, "focused"), plan["trials"], strict=True):
                fixture = FixtureProvider(case)
                with patch("evaluation.fixed_provider.ChatOpenAI", return_value=fixture):
                    row = execute(case, trial, root)
                rows.append(row)
                self.assertTrue(all(text.endswith(fixed_text(case)) for text in fixture.sent))
                self.assertTrue((root / trial["packet"]).is_file())
                if mode == FOCUSED:
                    self.assertEqual(row["cycles"], 1)
                    names = [c["schema"] for c in row["calls"]]
                    self.assertEqual(names.count("ReviewOutput"), 2)
                    self.assertEqual(names[-1], "DecisionRecordOutput")
                    self.assertIn("ChallengeOutput", names)
        self.assertEqual(summarize(plan, rows)["counts"], {SINGLE: {"complete": 9}, FOCUSED: {"complete": 9}})
        with self.assertRaises(ValueError):
            summarize(dict(plan, profile="standard"), rows)

    def test_low_verbosity_is_applied_to_both_arms_and_checked_on_replay(self):
        """回答の詳しさだけを両方式で変更し、別条件の記録を同じ測定へ混ぜない"""
        cases = load_cases()
        with patch("evaluation.run_baseline.revision", return_value="a" * 40):
            plan = manifest(cases, "focused", 5, verbosity="low")
            with self.assertRaises(ValueError):
                manifest(cases, "standard", 5, verbosity="low")
        rows = []
        with TemporaryDirectory() as path:
            root = Path(path)
            (root / "audit").mkdir()
            (root / "review").mkdir()
            for trial in plan["trials"][:2]:
                with patch("evaluation.fixed_provider.ChatOpenAI", return_value=FixtureProvider(cases[0])) as client:
                    rows.append(execute(cases[0], trial, root, verbosity=plan["verbosity"]))
                self.assertTrue(client.called)
                for call in client.call_args_list:
                    self.assertEqual(call.kwargs["verbosity"], "low")
                    self.assertEqual(call.kwargs["reasoning_effort"], "low")
        self.assertEqual(summarize(plan, rows)["verbosity"], "low")
        with self.assertRaises(ValueError):
            summarize(dict(plan, verbosity="medium"), rows)

    def test_reserve_accounts_for_whole_panel_and_editor(self):
        """並列レビュー後に最終生成枠を残せないときは呼び出し前に停止する"""
        meter = Meter("case")
        meter.calls = [{}] * (CALLS - 3)
        meter.check_intermediate(2, settings.reviewer_max_output_tokens)
        with self.assertRaises(StopRun):
            meter.check_intermediate(3, settings.reviewer_max_output_tokens)
        self.assertEqual(meter.flags, {"editor_reserve"})
        meter = Meter("case")
        meter.calls = [
            dict(
                input=TOKENS - settings.decision_editor_max_output_tokens - settings.reviewer_max_output_tokens,
                output=0,
                cached=0,
            )
        ]
        meter.check()
        with self.assertRaises(StopRun):
            meter.check_intermediate(1, settings.reviewer_max_output_tokens)
        self.assertEqual(meter.flags, {"editor_reserve"})

    def test_spend_target_is_checked_before_starting_each_trial(self):
        """次の試行の概算を含めて目安を超えるときと無効な値で停止する"""
        with patch("evaluation.run_baseline.revision", return_value="a" * 40):
            plan = manifest(load_cases(), "focused", 10)
        check_trial_budget(plan, 8)
        with self.assertRaises(SystemExit):
            check_trial_budget(plan, 8.01)
        for limit in [0, -1, float("nan"), float("inf")]:
            with self.assertRaises(SystemExit):
                check_trial_budget(dict(plan, max_usd=limit), 0)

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

    def test_rate_limit_does_not_imply_insufficient_quota(self):
        """明示的な残高不足と通常の利用制限を区別し、どちらも次の生成を止める"""
        response = httpx2.Response(429, request=httpx2.Request("POST", "https://example.invalid"))
        for body, flag in (
            ({"code": "insufficient_quota"}, "insufficient_quota"),
            ({"type": "insufficient_quota", "code": "credit_balance_exhausted"}, "insufficient_quota"),
            ({"type": "insufficient_quota"}, "insufficient_quota"),
            ({"code": "credit_balance_exhausted"}, "insufficient_quota"),
            ({"code": "rate_limit_exceeded"}, "rate_limited"),
            ({}, "rate_limited"),
        ):
            with self.subTest(body=body):
                meter = Meter("fixture")
                chain = Mock()
                chain.invoke.side_effect = RateLimitError("sensitive message", response=response, body=body)
                with self.assertRaises(RateLimitError):
                    meter.invoke(chain, [], {}, 100, SingleOutput)
                with self.assertRaises(StopRun):
                    meter.invoke(chain, [], {}, 100, SingleOutput)
                self.assertEqual(meter.flags, {"usage_unknown", "provider_failure", flag})
                self.assertNotIn("sensitive message", str(meter.calls))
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
