import argparse

from . import __version__


def main() -> int:
    parser = argparse.ArgumentParser(prog="copyscope")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.parse_args()
    parser.print_help()
    return 0
