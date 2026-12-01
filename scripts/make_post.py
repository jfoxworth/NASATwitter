"""Print one news post.  Usage: python -m scripts.make_post --tone snarky"""

import argparse
import sys

import anthropic

from core.env import load_env_file
from core.errors import PostError
from core.fetch import make_http_client
from core.generate import generate_post
from core.pipeline import pick_article


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tone", default="informative")
    parser.add_argument("--source", help="source name from core/sources.yaml")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show the chosen article and stop before calling the model",
    )
    args = parser.parse_args()
    load_env_file()

    try:
        with make_http_client() as http:
            item, article = pick_article(http, args.source)
        if args.dry_run:
            print(f"{item.source}: {item.title}\n{item.link}")
            print(f"Text from: {article.text_source}, {len(article.text)} chars\n")
            print(article.text[:600])
            return 0
        result = generate_post(item, article, args.tone, anthropic.Anthropic())
    except PostError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(result.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
