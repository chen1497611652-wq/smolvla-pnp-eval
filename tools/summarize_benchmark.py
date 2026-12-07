"""Verify the archived SmolVLA benchmark and print a Markdown report."""

from hashlib import sha256
import json
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "results" / "benchmark30" / "manifest.json"


def verified_bytes(entry):
    path = ROOT / entry["file"]
    content = path.read_bytes()
    if sha256(content).hexdigest() != entry["sha256"]:
        raise ValueError(f"SHA-256 不匹配：{entry['file']}")
    return content


def load_group(entries, expected_seeds, task):
    records = {}
    for entry in entries:
        for line in verified_bytes(entry).decode("utf-8").splitlines():
            row = json.loads(line)
            seed = row["seed"]
            if type(seed) is not int or seed not in expected_seeds or seed in records:
                raise ValueError(f"{entry['file']} 中的 seed 无效或重复：{seed!r}")
            if row["policy_type"] != "smolvla" or row["instruction"] != task:
                raise ValueError(f"{entry['file']} 的模型或任务与归档不匹配")
            if type(row["physical_success"]) is not bool:
                raise ValueError(f"{entry['file']} 中的 physical_success 须为布尔值")
            records[seed] = row
    missing = expected_seeds - records.keys()
    if missing:
        raise ValueError(f"缺少 seed：{sorted(missing)}")
    return records


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for field in ("training_config_files", "repeat_check_files"):
        for entry in manifest[field]:
            verified_bytes(entry)

    first_seed, last_seed = manifest["seed_range"]
    seeds = set(range(first_seed, last_seed + 1))
    course = load_group(manifest["groups"]["course"], seeds, manifest["task"])
    finetuned = load_group(manifest["groups"]["finetuned"], seeds, manifest["task"])

    improved = [
        seed for seed in sorted(seeds)
        if not course[seed]["physical_success"] and finetuned[seed]["physical_success"]
    ]
    regressed = [
        seed for seed in sorted(seeds)
        if course[seed]["physical_success"] and not finetuned[seed]["physical_success"]
    ]

    print("# SmolVLA 红杯抓放 30 seed 对照")
    print()
    print("数据来自 [归档清单](manifest.json) 中的 10 份按批次归档的 JSONL，按 seed 配对。")
    print()
    print("| 权重 | 严格成功 | 平均动作数 | 平均最大抬升 |")
    print("|---|---:|---:|---:|")
    for label, records in (("课程任务权重", course), ("本地 20k 微调权重", finetuned)):
        successes = sum(row["physical_success"] for row in records.values())
        steps = mean(row["action_steps"] for row in records.values())
        lift_cm = mean(row["max_target_lift"] for row in records.values()) * 100
        print(f"| {label} | {successes}/{len(seeds)} | {steps:.1f} | {lift_cm:.2f} cm |")
    print()
    improved_seeds = ', '.join(map(str, improved)) or '无'
    regressed_seeds = ', '.join(map(str, regressed)) or '无'
    print(f"失败转成功的 seed（{improved_seeds}），成功转失败的 seed（{regressed_seeds}）。")
    print()
    print("| Seed | 课程权重 | 微调权重 | 课程动作数 | 微调动作数 | 课程抬升（cm） | 微调抬升（cm） |")
    print("|---:|---|---|---:|---:|---:|---:|")
    for seed in sorted(seeds):
        baseline, tuned = course[seed], finetuned[seed]
        baseline_result = "成功" if baseline["physical_success"] else "失败"
        tuned_result = "成功" if tuned["physical_success"] else "失败"
        print(f"| {seed} | {baseline_result} | {tuned_result} | "
              f"{baseline['action_steps']} | {tuned['action_steps']} | "
              f"{baseline['max_target_lift'] * 100:.2f} | {tuned['max_target_lift'] * 100:.2f} |")
    print()
    print("以上是该任务、这 30 个 seed 的历史观测。动作均值包含达到预算上限的失败试跑。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"归档校验失败：{error}") from error
