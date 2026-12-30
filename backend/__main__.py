"""Start the API and serve the production build with `python -m backend`."""

import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

_DEFAULT_PORT = 8000


def server_port() -> int:
    """Return a valid TCP port from the environment or the default for invalid input."""
    # Load .env at the entry point because uvicorn needs the port before it imports backend.app.
    load_dotenv(Path.cwd() / ".env", override=False)
    try:
        port = int(os.getenv("APP_PORT", str(_DEFAULT_PORT)))
    except ValueError:
        return _DEFAULT_PORT
    return port if 1 <= port <= 65535 else _DEFAULT_PORT


def main() -> None:
    """Run FastAPI on the loopback interface."""
    # Only the port is configurable to avoid exposing an unauthenticated API by accident.
    uvicorn.run(
        "backend.app:app",
        host="127.0.0.1",
        port=server_port(),
        reload=False,
        timeout_graceful_shutdown=10,
    )


# Tests can import the application without starting a server.
if __name__ == "__main__":
    main()
