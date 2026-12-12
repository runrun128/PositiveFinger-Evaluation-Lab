"""`python3 -m pf_eval <command>` dispatcher."""

from __future__ import annotations

import sys
from typing import List, Optional

COMMANDS = {
    "generate": "pf_eval.generate",
    "review": "pf_eval.review",
    "freeze": "pf_eval.freeze",
    "audit": "pf_eval.audit",
    "analyze": "pf_eval.analyze",
}


def main(argv: Optional[List[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"-h", "--help"}:
        print("usage: python3 -m pf_eval <command> ...")
        print("commands:")
        for name, module in COMMANDS.items():
            print(f"  {name:10s} -> {module}")
        return 0 if args else 2
    command = args.pop(0)
    if command not in COMMANDS:
        print(f"error: unknown command {command!r}", file=sys.stderr)
        return 2
    module_name = COMMANDS[command]
    module = __import__(module_name, fromlist=["main"])
    return int(module.main(args))


if __name__ == "__main__":
    raise SystemExit(main())
