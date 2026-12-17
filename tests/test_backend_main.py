"""FastAPI起動entryのloopbackとport選択を検証する"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.__main__ import main, server_port


class BackendMainTest(unittest.TestCase):
    """local serverを外部公開せず、port衝突だけ回避できることを検証する"""

    def test_valid_custom_port_is_used_with_fixed_loopback_host(self) -> None:
        """有効なcustom portを使ってもbind先をloopbackから変更しない"""
        with patch.dict("os.environ", {"APP_PORT": "8765"}), patch("backend.__main__.uvicorn.run") as run:
            main()

        run.assert_called_once_with(
            "backend.app:app",
            host="127.0.0.1",
            port=8765,
            reload=False,
            timeout_graceful_shutdown=10,
        )

    def test_invalid_port_uses_default(self) -> None:
        """数値外またはTCP範囲外の設定で起動不能にせず既定値へ戻す"""
        # parse失敗とTCP範囲の上下限を1つのfallback契約として確認する
        for value in ("invalid", "0", "65536"):
            with self.subTest(value=value), patch.dict("os.environ", {"APP_PORT": value}):
                self.assertEqual(server_port(), 8000)

    def test_port_is_loaded_from_dotenv_before_uvicorn_configuration(self) -> None:
        """shell環境にAPP_PORTがなくてもproject rootの.envを起動portへ反映する"""
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, ".env").write_text("APP_PORT=8766\n", encoding="utf-8")
            with (
                patch.dict(os.environ, {}, clear=True),
                patch("backend.__main__.Path.cwd", return_value=Path(directory)),
            ):
                self.assertEqual(server_port(), 8766)


if __name__ == "__main__":
    unittest.main()
