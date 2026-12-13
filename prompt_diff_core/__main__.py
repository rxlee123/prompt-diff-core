import argparse

from .contract import load, summary


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Check a JSON document or JSONL stream against a strict contract"
    )
    p.add_argument("schema")
    p.add_argument("input")
    args = p.parse_args(argv)
    try:
        return summary(load(args.schema), args.input)
    except (OSError, ValueError, RecursionError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
