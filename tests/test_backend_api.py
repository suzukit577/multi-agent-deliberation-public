"""Check FastAPI input validation, REST resources and the SSE contract."""

import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.app import app
from backend.discussion_routes import get_discussion_manager
from backend.manager import DiscussionManager
from backend.session import DiscussionNotFoundError
from backend.state_views import DiscussionStateView
from backend.view_models import DiscussionView
from deliberation.state import AgentState
from services.discussion_models import DiscussionInputError
from settings import settings


class BackendApiTest(unittest.TestCase):
    """Exercise the HTTP boundary without calling external models."""

    @classmethod
    def setUpClass(cls) -> None:
        """Share a TestClient for one FastAPI application across tests."""
        cls.client = TestClient(app, base_url="http://localhost")

    def setUp(self) -> None:
        """Override the manager dependency with a test-specific instance."""
        self.manager = MagicMock(spec=DiscussionManager)
        app.dependency_overrides[get_discussion_manager] = lambda: self.manager

    def tearDown(self) -> None:
        """Remove the override to isolate subsequent tests."""
        app.dependency_overrides.clear()

    def test_runtime_config_exposes_openai_profiles_and_web_defaults(self) -> None:
        """Expose OpenAI options, specialist perspectives and extended input limits on the start screen."""
        self.assertEqual(self.client.get("/api/v1/health").json(), {"status": "ok"})

        response = self.client.get("/api/v1/config")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("gpt-6.1-sol", payload["openai_models"])
        self.assertIn("standard", payload["profiles"])
        self.assertEqual(payload["profiles"]["standard"]["label"], "Standard")
        self.assertEqual(payload["profiles"]["standard"]["min_deliberation_cycles"], 2)
        self.assertEqual(payload["profiles"]["standard"]["max_deliberation_cycles"], 3)
        self.assertEqual(payload["profiles"]["thorough"]["min_deliberation_cycles"], 3)
        self.assertEqual(payload["profiles"]["thorough"]["max_deliberation_cycles"], 4)
        self.assertEqual(payload["profiles"]["thorough"]["max_research_passes"], 3)
        self.assertEqual(payload["profiles"]["thorough"]["max_human_continuations"], 3)
        self.assertIn("risk", payload["perspectives"])
        self.assertIn("exit conditions", payload["perspectives"]["risk"]["mandate"])
        self.assertEqual(payload["limits"]["context"], settings.max_context_length)
        self.assertNotIn("providers", payload)

    def test_blank_or_nul_question_is_rejected_before_worker_start(self) -> None:
        """Reject empty decision questions with HTTP 422 before creating a run."""
        for value in ("   ", "\x00"):
            with self.subTest(value=repr(value)):
                response = self.client.post("/api/v1/discussions", json={"question": value})
                self.assertEqual(response.status_code, 422)
                self.assertIn("Enter a decision question.", response.text)

    def test_nested_input_and_provider_settings_are_bounded(self) -> None:
        """Reject oversized list entries and provider settings before worker startup."""
        cases = (
            {"question": "判断する", "constraints": ["x" * (settings.max_input_item_chars + 1)]},
            {"question": "判断する", "model": "m" * 121},
            {"question": "判断する", "run_profile": "p" * 33},
            {"question": "判断する", "run_profile": "unknown"},
            {"question": "判断する", "reasoning_effort": "r" * 17},
            {"question": "判断する", "reasoning_effort": "extreme"},
            {"question": "判断する", "unexpected": "value"},
        )
        for payload in cases:
            with self.subTest(field=next(key for key in payload if key != "question")):
                response = self.client.post("/api/v1/discussions", json=payload)

                self.assertEqual(response.status_code, 422)
                self.manager.create.assert_not_called()

    def test_unknown_discussion_returns_public_not_found(self) -> None:
        """Return consistent 404 responses for unknown IDs without exposing internal exceptions."""
        self.manager.view.side_effect = DiscussionNotFoundError("missing")

        response = self.client.get("/api/v1/discussions/missing")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Discussion not found.")

    def test_unknown_api_path_does_not_fall_back_to_react(self) -> None:
        """Return a machine-readable 404 for unknown API paths even when index.html exists."""
        response = self.client.get("/api/v1/unknown")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "API endpoint not found.")

    def test_terminal_sse_event_preserves_cursor_and_event_name(self) -> None:
        """Use standard SSE IDs, event names and JSON data to support reconnection."""
        snapshot = DiscussionView(id="event-test", status="complete", event_cursor=8)
        event = {"id": 8, "type": "discussion.completed", "data": {}}
        self.manager.view.return_value = snapshot
        self.manager.events_after.side_effect = [([event], True), ([], True)]

        response = self.client.get("/api/v1/discussions/event-test/events?after=7")

        self.assertIn("id: 8", response.text)
        self.assertIn("event: discussion.completed", response.text)
        self.assertEqual(self.manager.events_after.call_args_list[0].args, ("event-test", 7))

    def test_resource_creation_returns_accepted_and_location(self) -> None:
        """Accept asynchronous creation with HTTP 202 and return the snapshot URL in Location."""
        snapshot = DiscussionView(id="created-test", status="starting")
        self.manager.create.return_value = snapshot

        response = self.client.post("/api/v1/discussions", json={"question": "導入方法を決める"})

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.headers["location"], "/api/v1/discussions/created-test")

    def test_intervention_uses_discriminator_and_single_resource_path(self) -> None:
        """Accept typed stop interventions and keep obsolete action endpoints out of OpenAPI."""
        snapshot = DiscussionView(id="intervention-test", status="stopping")
        self.manager.create_intervention.return_value = snapshot

        response = self.client.post(
            "/api/v1/discussions/intervention-test/interventions",
            json={"type": "stop_request"},
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.headers["location"], "/api/v1/discussions/intervention-test")
        self.assertEqual(self.manager.create_intervention.call_args.args[1].type, "stop_request")
        paths = self.client.get("/api/openapi.json").json()["paths"]
        self.assertNotIn("/api/v1/discussions/{discussion_id}/brief", paths)
        self.assertNotIn("/api/v1/discussions/{discussion_id}/decision", paths)
        self.assertNotIn("/api/v1/discussions/{discussion_id}/stop", paths)

    def test_unknown_intervention_type_is_rejected_by_schema(self) -> None:
        """Reject unknown intervention types with 422 at the discriminator before reaching the manager."""
        response = self.client.post(
            "/api/v1/discussions/intervention-test/interventions",
            json={"type": "unknown"},
        )

        self.assertEqual(response.status_code, 422)
        self.manager.create_intervention.assert_not_called()

    def test_invalid_decision_targets_are_reported_as_unprocessable(self) -> None:
        """Return 422 for invalid checkpoint-specific requests for further deliberation."""
        self.manager.create_intervention.side_effect = DiscussionInputError(
            "Choose only open issues for the next round."
        )

        response = self.client.post(
            "/api/v1/discussions/intervention-test/interventions",
            json={
                "type": "decision_submission",
                "action": "continue",
                "feedback": "対象論点を追加検討する",
                "target_issue_ids": ["I999"],
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("open issues", response.json()["detail"])

    def test_delete_returns_no_content(self) -> None:
        """Return an empty body after deleting a finished discussion."""
        response = self.client.delete("/api/v1/discussions/delete-test")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.manager.delete.assert_called_once_with("delete-test")

    def test_public_state_contract_tracks_internal_state_fields(self) -> None:
        """Detect internal state additions missing from the REST view."""
        self.assertEqual(set(AgentState.__annotations__), set(DiscussionStateView.model_fields))
        schemas = self.client.get("/api/openapi.json").json()["components"]["schemas"]
        self.assertIn("DiscussionStateView", schemas)
        self.assertEqual(
            schemas["DiscussionStateView"]["properties"]["issue_ledger"]["items"]["$ref"],
            "#/components/schemas/DeliberationIssueView",
        )
        state_properties = schemas["DiscussionStateView"]["properties"]
        self.assertEqual(state_properties["strategy"]["$ref"], "#/components/schemas/StrategyView")
        self.assertEqual(state_properties["evaluations"]["items"]["$ref"], "#/components/schemas/EvaluationView")
        self.assertEqual(state_properties["challenge"]["$ref"], "#/components/schemas/ChallengeView")
        self.assertEqual(state_properties["final_report"]["$ref"], "#/components/schemas/DecisionRecordView")
        self.assertEqual(
            state_properties["agent_metrics"]["additionalProperties"]["items"]["$ref"],
            "#/components/schemas/AgentMetricView",
        )
        config_schema = self.client.get("/api/openapi.json").json()["paths"]["/api/v1/config"]["get"]["responses"][
            "200"
        ]["content"]["application/json"]["schema"]
        self.assertEqual(config_schema["$ref"], "#/components/schemas/RuntimeConfigView")

    def test_application_lifespan_owns_manager_shutdown(self) -> None:
        """Create and release the manager within FastAPI's lifespan independently of route imports."""
        with patch("backend.app.DiscussionManager") as manager_type:
            with TestClient(app, base_url="http://localhost") as client:
                self.assertEqual(client.get("/api/v1/health").status_code, 200)

        manager_type.return_value.shutdown.assert_called_once_with()
        self.assertFalse(hasattr(app.state, "discussion_manager"))


if __name__ == "__main__":
    unittest.main()
