"""Verify loopback binding and port selection at FastAPI startup."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.__main__ import main, server_port


class BackendMainTest(unittest.TestCase):
    """Avoid local port conflicts while keeping the server private."""

    def test_valid_custom_port_is_used_with_fixed_loopback_host(self) -> None:
        """Bind to loopback when a valid custom port is selected."""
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
        """Fall back to the default for nonnumeric or out-of-range ports."""
        # Check port fallback on parsing failures and both ends of the TCP range.
        for value in ("invalid", "0", "65536"):
            with self.subTest(value=value), patch.dict("os.environ", {"APP_PORT": value}):
                self.assertEqual(server_port(), 8000)

    def test_port_is_loaded_from_dotenv_before_uvicorn_configuration(self) -> None:
        """Use APP_PORT from the root .env when it is absent from the shell."""
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, ".env").write_text("APP_PORT=8766\n", encoding="utf-8")
            with (
                patch.dict(os.environ, {}, clear=True),
                patch("backend.__main__.Path.cwd", return_value=Path(directory)),
            ):
                self.assertEqual(server_port(), 8766)


if __name__ == "__main__":
    unittest.main()
