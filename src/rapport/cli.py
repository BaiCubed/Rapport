"""Command line: ``rapport demo``, ``reproduce``, ``run``, ``fit`` and ``report``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.go(args) or 0
    except ModuleNotFoundError as error:
        print(f"rapport: {error.name} is not installed; this command needs `pip install -e '.[bench]'`", file=sys.stderr)
    except (FileNotFoundError, ValueError) as error:
        print(f"rapport: {error}", file=sys.stderr)
    return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rapport", description="A personal GUI agent that asks when it is unsure and keeps the answer.")
    parser.add_argument("--version", action="version", version=f"rapport {__version__}")
    commands = parser.add_subparsers(required=True, metavar="command")

    demo = commands.add_parser("demo", help="watch a new user's first week in the terminal; needs no model")
    demo.add_argument("--fast", action="store_true", help="print everything at once")
    demo.set_defaults(go=_demo)

    again = commands.add_parser("reproduce", help="recompute the results of the paper from the recorded outcomes")
    again.add_argument("names", nargs="*", help="results to compute (default: all)")
    again.add_argument("--list", action="store_true", help="show the available results")
    again.add_argument("--markdown", action="store_true", help="print a Markdown page, like docs/results.md")
    again.set_defaults(go=_reproduce)

    run = commands.add_parser("run", help="run methods on a benchmark with your own model; needs a GPU")
    run.add_argument("methods", nargs="+", help="for example rapport@30 cold3/rapport@40 self-ask p-true@30 memorybank")
    run.add_argument("--ranker", default="qwen3-vl-4b", help="backbone name or file of the agent-memory ranker (default: %(default)s)")
    run.add_argument("--answers-only", action="store_true", help="do not add finished episodes to the memory, see docs/reproduce.md")
    run.add_argument("--wrong", type=float, default=0.0, metavar="SHARE", help="share of the questions answered with a wrong app")
    run.add_argument("--unanswered", type=float, default=0.0, metavar="SHARE", help="share of the questions left unanswered")
    run.add_argument("--seed", type=int, default=0)
    run.set_defaults(go=_run)

    fit = commands.add_parser("fit", help="train the agent-memory ranker for another backbone or dataset; needs a GPU")
    fit.set_defaults(go=_fit)
    for command, out in ((run, "folder of the records; a finished method is not run again"), (fit, "file of the new ranker")):
        command.add_argument("--model", default="Qwen/Qwen3-VL-4B-Instruct", help="vision-language model for vLLM (default: %(default)s)")
        command.add_argument("--personalalign", type=Path, required=True, metavar="DIR", help="clone of the PersonalAlign repository")
        command.add_argument("--fingertip", type=Path, metavar="DIR", help="FingerTip-20K with screenshots, for AndroidIntent")
        command.add_argument("--istas", type=Path, metavar="FILE", help="istas.json, to use ISTAS instead of AndroidIntent")
        command.add_argument("--rewrites", type=Path, metavar="FILE", help="JSONL with rewritten past requests, see docs/data.md")
        command.add_argument("--examples", type=Path, metavar="FILE", help="text that replaces the format examples in the agent's prompt")
        command.add_argument("--users", default="", help="only these users, separated by commas")
        command.add_argument("--embed-device", metavar="DEVICE", help="device of the embedding model, e.g. cpu")
        command.add_argument("--out", type=Path, required=True, help=out)

    report = commands.add_parser("report", help="summarise the records of `rapport run`")
    report.add_argument("folder", type=Path)
    report.set_defaults(go=_report)
    return parser


def _demo(args: argparse.Namespace) -> None:
    from .demo import show

    show(pause=0 if args.fast else 0.35)


def _reproduce(args: argparse.Namespace) -> None:
    from .reproduce.results import RESULTS, page

    if args.list:
        width = max(map(len, RESULTS))
        print("\n".join(f"{name:<{width}}  {result.title}" for name, result in RESULTS.items()))
        return
    if unknown := set(args.names) - set(RESULTS):
        raise ValueError(f"unknown result {', '.join(sorted(unknown))}; see `rapport reproduce --list`")
    names = args.names or list(RESULTS)
    print(page(names) if args.markdown else "\n\n".join(str(RESULTS[name]()) for name in names))


def _bench(args: argparse.Namespace):
    """The loader of the chosen dataset, the agent and the embedder."""
    from .bench import androidintent, istas
    from .bench.agent import EXAMPLES, Agent
    from .bench.models import VLLM
    from .embed import Cached, QwenEmbedder

    chosen = {user for user in args.users.split(",") if user}
    if args.istas:
        home = str(args.personalalign / "samples/desktop.jpg")
        load = lambda split: [u for u in istas.load(args.istas, split, home) if not chosen or u.id in chosen]  # noqa: E731
    elif args.fingertip:
        load = lambda split: androidintent.load(args.personalalign, args.fingertip, split, chosen, args.rewrites)  # noqa: E731
    else:
        raise ValueError("pass --fingertip for AndroidIntent or --istas for ISTAS")
    for path in (args.personalalign / "src/eval_execution/prompt.py", args.istas or args.fingertip):
        if not path.exists():
            raise FileNotFoundError(f"{path} not found, see docs/data.md")
    examples = args.examples.read_text(encoding="utf-8") if args.examples else EXAMPLES
    vectors = (args.out if args.out.suffix != ".json" else args.out.parent) / "vectors.npz"
    embedder = Cached(QwenEmbedder(device=args.embed_device), vectors)
    return load, Agent(VLLM(args.model), args.personalalign, examples), embedder


def _run(args: argparse.Namespace) -> None:
    from .bench.run import method
    from .bench.session import Session, read, report, summary

    for name in args.methods:
        method(name)  # complains about a wrong name before the model is loaded
    load, agent, embedder = _bench(args)
    options = {name: getattr(args, name) for name in ("ranker", "answers_only", "wrong", "unanswered", "seed")}
    session = Session(load, agent, embedder, args.out, **options)
    for name in args.methods:
        print(f"{name}: {summary(session.records(name))}", flush=True)
        embedder.save()
    session.later()
    print("\n" + "\n\n".join(map(str, report(read(args.out)))))


def _fit(args: argparse.Namespace) -> None:
    from .bench.run import fit

    load, agent, embedder = _bench(args)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fit(load("validation"), agent, embedder).save(args.out)
    embedder.save()
    print(f"wrote {args.out}; use it with `rapport run ... --ranker {args.out}`")


def _report(args: argparse.Namespace) -> None:
    from .bench.session import read, report

    print("\n\n".join(map(str, report(read(args.folder)))))


if __name__ == "__main__":
    sys.exit(main())
