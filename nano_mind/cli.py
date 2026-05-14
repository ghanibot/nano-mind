"""nano-mind CLI."""
from __future__ import annotations
import argparse
import json
import sys


def cmd_learn(args):
    from nano_mind import Mind
    m = Mind()
    kid = m.learn(topic=args.topic, content=args.content,
                   source=args.source or "", tags=args.tags.split(",") if args.tags else [])
    print(f"Learned: {kid}")


def cmd_recall(args):
    from nano_mind import Mind
    m = Mind()
    results = m.recall(args.query, topic=args.topic or "", limit=args.limit)
    if not results:
        print("No results found.")
        return
    for r in results:
        print(f"\n[{r['topic']}] {r['id']}")
        print(f"  {r['content'][:200]}")
        print(f"  source: {r['source']}  |  agent: {r['agent_id']}")


def cmd_topics(args):
    from nano_mind import Mind
    m = Mind()
    topics = m.topics()
    print("\n".join(topics) if topics else "(no topics)")


def cmd_stats(args):
    from nano_mind import Mind
    m = Mind()
    print(json.dumps(m.stats(), indent=2))


def cmd_forget(args):
    from nano_mind import Mind
    m = Mind()
    m.forget(args.id)
    print(f"Forgot: {args.id}")


def main():
    parser = argparse.ArgumentParser(prog="nano-mind", description="nano-mind — org knowledge base")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("learn", help="Store knowledge")
    p.add_argument("topic")
    p.add_argument("content")
    p.add_argument("--source", default="")
    p.add_argument("--tags", default="")
    p.set_defaults(func=cmd_learn)

    p = sub.add_parser("recall", help="Search knowledge")
    p.add_argument("query")
    p.add_argument("--topic", default="")
    p.add_argument("--limit", type=int, default=5)
    p.set_defaults(func=cmd_recall)

    p = sub.add_parser("topics", help="List all topics")
    p.set_defaults(func=cmd_topics)

    p = sub.add_parser("stats", help="Show org mind stats")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("forget", help="Delete a knowledge entry")
    p.add_argument("id")
    p.set_defaults(func=cmd_forget)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)
    args.func(args)


if __name__ == "__main__":
    main()
