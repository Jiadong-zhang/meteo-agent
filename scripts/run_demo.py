from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from meteo_agent.workflow import run_workflow


DEFAULT_QUERY = "我想做华北区域降水预报订正：先选择 ERA5/GFS/站点数据，再把站点降水转成栅格，并做轻量同化和 Gamma 分布诊断。"


if __name__ == "__main__":
    result = run_workflow(
        query=DEFAULT_QUERY,
        forum_posts_path=Path("data/sample_forum_posts.jsonl"),
        output_dir=Path("outputs"),
        use_llm=True,
    )
    print(result.report)
    print("\nArtifacts:")
    for name, path in result.artifacts.items():
        print(f"- {name}: {path}")
