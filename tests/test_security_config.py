"""FastAPIのブラウザー公開範囲とエラー境界を検証する"""

import unittest
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from backend.app import app
from backend.discussion_routes import get_discussion_manager
from backend.manager import DiscussionManager
from backend.session import DiscussionNotFoundError


class ApiSecurityConfigTest(unittest.TestCase):
    """認証なしAPIを任意originへ公開しないための設定を検証する"""

    @classmethod
    def setUpClass(cls) -> None:
        """テストモジュール内でHTTP clientを共有する"""
        cls.client = TestClient(app, base_url="http://localhost")

    def setUp(self) -> None:
        """resource lifecycleと分離したmanager代替をAPIへ注入する"""
        self.manager = MagicMock(spec=DiscussionManager)
        app.dependency_overrides[get_discussion_manager] = lambda: self.manager

    def tearDown(self) -> None:
        """依存差し替えを次のテストへ残さない"""
        app.dependency_overrides.clear()

    def test_cors_allows_only_local_vite_origin(self) -> None:
        """開発用localhostは許可し、任意の外部originにはCORS許可を返さない"""
        allowed = self.client.options(
            "/api/v1/health",
            headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "GET"},
        )
        denied = self.client.options(
            "/api/v1/health",
            headers={"Origin": "https://example.com", "Access-Control-Request-Method": "GET"},
        )
        simple = self.client.get("/api/v1/health", headers={"Origin": "http://127.0.0.1:5173"})

        self.assertEqual(allowed.headers.get("access-control-allow-origin"), "http://127.0.0.1:5173")
        self.assertEqual(simple.headers.get("access-control-expose-headers"), "Location")
        self.assertNotIn("access-control-allow-origin", denied.headers)

    def test_host_header_is_limited_to_local_names(self) -> None:
        """DNS rebindingに使われる外部HostをAPI処理へ到達させない"""
        allowed = self.client.get("/api/v1/health", headers={"Host": "localhost:8000"})
        denied = self.client.get("/api/v1/health", headers={"Host": "evil.example"})

        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(denied.status_code, 400)

    def test_unknown_resource_uses_public_error_message(self) -> None:
        """不明セッションの内部KeyErrorをレスポンスへ公開しない"""
        self.manager.view.side_effect = DiscussionNotFoundError("not-found")

        response = self.client.get("/api/v1/discussions/not-found")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Discussion not found."})


if __name__ == "__main__":
    unittest.main()
