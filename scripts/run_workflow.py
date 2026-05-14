import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from meteo_agent.research import DEFAULT_CROSSREF_MAILTO
from meteo_agent.workflow import run_workflow


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--forum-posts", type=Path, default=Path("data/sample_forum_posts.jsonl"))
    parser.add_argument("--out-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--no-llm", action="store_true")
    parser.add_argument("--llm-token", default="")
    parser.add_argument("--no-research", action="store_true")
    parser.add_argument("--openalex-api-key", default="")
    parser.add_argument("--crossref-mailto", default=DEFAULT_CROSSREF_MAILTO)
    parser.add_argument("--semantic-scholar-api-key", default="")
    parser.add_argument("--trust-env-proxy", action="store_true")
    args = parser.parse_args()

    result = run_workflow(
        args.query,
        forum_posts_path=args.forum_posts,
        output_dir=args.out_dir,
        use_llm=not args.no_llm,
        llm_token=args.llm_token,
        enable_research=not args.no_research,
        openalex_api_key=args.openalex_api_key,
        crossref_mailto=args.crossref_mailto,
        semantic_scholar_api_key=args.semantic_scholar_api_key,
        trust_env_proxy=args.trust_env_proxy,
    )
    print(result.report)


if __name__ == "__main__":
    main()
