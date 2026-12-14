"""Private subprocess bridge for the disposable fixture; use the normal CLI handlers."""

import contextlib
import functools
import io
import json
import sys

from core import cli


cli._build_parser = functools.cache(cli._build_parser)


def run(request: dict) -> dict:
    original = sys.stdin
    stdout = io.StringIO()
    stderr = io.StringIO()
    try:
        sys.stdin = io.StringIO(request.get("input") or "")
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli.main(request["args"])
    except SystemExit as error:
        code = error.code if isinstance(error.code, int) else 1
        if isinstance(error.code, str):
            stderr.write(error.code)
    finally:
        sys.stdin = original
    return {"code": code, "out": stdout.getvalue(), "err": stderr.getvalue()}


for line in sys.stdin:
    print(json.dumps(run(json.loads(line))), flush=True)
