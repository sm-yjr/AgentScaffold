#!/usr/bin/env python3
"""Find a free TCP port in a range."""

from __future__ import annotations

import argparse
import socket


def find_port(start: int, end: int) -> int:
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port available")


def main() -> int:
    parser = argparse.ArgumentParser(description="Find a free local port")
    parser.add_argument("--start", type=int, default=3000)
    parser.add_argument("--end", type=int, default=3999)
    args = parser.parse_args()

    port = find_port(args.start, args.end)
    print(port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
