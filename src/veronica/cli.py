"""CLI entry point for the Veronica AP00 Option A first runnable business-loop prototype."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from veronica.first_loop_runtime import FirstLoopPlatformRuntime
from veronica.http_server import serve_http


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='veronica', description='Veronica first runnable business-loop prototype')
    sub = parser.add_subparsers(dest='command', required=True)

    p_demo = sub.add_parser('demo-first-loop', help='Execute full first-loop demo over independent SQLite stores')
    p_demo.add_argument('--data-dir', type=Path, required=True, help='Directory for per-owner SQLite stores')

    p_serve = sub.add_parser('serve', help='Run local HTTP JSON server over per-owner SQLite stores')
    p_serve.add_argument('--data-dir', type=Path, required=True, help='Directory for per-owner SQLite stores')
    p_serve.add_argument('--host', default='127.0.0.1')
    p_serve.add_argument('--port', type=int, default=8080)

    args = parser.parse_args(argv)
    if args.command == 'demo-first-loop':
        runtime = FirstLoopPlatformRuntime(args.data_dir)
        try:
            result = runtime.run_full_demo()
            print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        finally:
            runtime.close()

    if args.command == 'serve':
        serve_http(args.data_dir, host=args.host, port=args.port)
        return 0

    return 2


if __name__ == '__main__':
    sys.exit(main())
