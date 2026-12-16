#!/usr/bin/env python3
"""Stop a release whose tag or fork file does not match the code in this repository.

The release workflow builds cpp3d.exe from the fork's copy of cpp3d.py. Only two things may
differ there: the module docstring and the PROG line.
"""

import argparse
from pathlib import Path
import re
import sys

CODE = Path(__file__).resolve().parents[1] / "cpp3d.py"
STANDALONE_WORDING = ("affiliated", 'PROG = "cpp3d"  #')


def comparable(text):
    text = re.sub(r'\A(#![^\n]*\n)?""".*?"""\n', r"\1", text, flags=re.S)
    return re.sub(r"^PROG = .*\n", "", text, flags=re.M)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tag", help="The pushed tag, for example v0.1.0")
    parser.add_argument("fork_file", type=Path, help="The fork's scripts/windows.py")
    args = parser.parse_args(argv)
    code = CODE.read_text(encoding="utf-8")
    fork = args.fork_file.read_text(encoding="utf-8")
    version = re.search(r'^VERSION = "([^"]+)"', code, re.M)[1]
    problems = []
    if args.tag != f"v{version}":
        problems.append(f"The tag is {args.tag}, but VERSION is {version}.")
    if comparable(fork) != comparable(code):
        problems.append(f"{args.fork_file} differs from cpp3d.py. Update the fork's windows-support branch.")
    problems += [f"{args.fork_file} still says: {words}" for words in STANDALONE_WORDING if words in fork]
    for problem in problems:
        print(f"release_check: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
