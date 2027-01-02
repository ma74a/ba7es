"""CLI entry point for running the ba7es FastAPI UI server.

Responsibility:
    Parse host, port, and reload flags and launch uvicorn serving ui.app:app.
Inputs / Outputs:
    Accepts --host, --port, and --reload CLI flags; starts a blocking HTTP
    server at the configured address.
Interactions:
    Uses uvicorn.run with the ui.app FastAPI application.
Out of scope:
    Does not build the research graph, configure research agents, or manage
    production deployment/process supervision.
"""

import argparse

import uvicorn


def main() -> None:
    """Run the FastAPI UI server with uvicorn."""
    parser = argparse.ArgumentParser(description="Serve the ba7es web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()

    print(f"ba7es UI running at http://{args.host}:{args.port}")
    uvicorn.run(
        "ui.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
