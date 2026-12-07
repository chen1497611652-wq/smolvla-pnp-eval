# SmolVLA 机械臂抓放微调与可复现评测

在 LeRobot 和 MuJoCo 中评估语言条件机械臂策略，任务是按指令把红杯抓起并放在盘中。项目实现了 YAML 实验配置、模型随机性控制、严格物理成功判定，以及按 seed 比较闭环结果的工具。

## 30 个 seed 的闭环结果

| 对照权重 | 严格成功 | 平均动作数 | 平均最大抬升 |
|---|---:|---:|---:|
| Datawhale 课程任务权重 | 28/30 | 132.3 | 5.62 cm |
| 本地 20,000 步微调权重 | 30/30 | 113.4 | 6.73 cm |

两组使用相同的红杯指令和 seed 0–29。Seed 8、11 从失败转为成功，原先成功的 28 个 seed 都保持成功。平均动作数包含达到 300 步上限的失败试跑。历史结果描述这一任务上的有限样本，原始批次未保存逐次启动配置和权重哈希，适合用于核查本批观测。

[逐 seed 对照](results/benchmark30/summary.md) · [10 份运行记录和 SHA-256](results/benchmark30/manifest.json)

## 评测复现检查

- **同一权重重复执行。** 场景使用固定 seed，每个 seed 开始前设置 PyTorch 和 NumPy 随机种子并重置策略队列。本机历史记录中，seed 0–5 的两次闭环结果按字段精确比较一致。
- **重构回归。** 配置外置和成功判定拆分的三份历史记录覆盖 seed 6–11，排除耗时和视频路径后，每个 seed 的 17 个字段一致。该批课程权重结果是 4/6，属于独立的回归检查。
- **判定。** 严格成功要求原环境判定成立，并检验持续抬升、杯身直立、盘子与夹爪状态及连续稳定放置。关键阈值有 22 项边界与行为测试。

[随机性调查](docs/finding-02-nondeterminism.md) · [六个 seed 的图表和报告](results/smolvla_d15_seeds6-11_report.md)

## 查看已有证据

在仓库根目录运行。汇总与对比工具只依赖 Python 标准库，测试另需 `numpy` 和 `pytest`。

```powershell
python tools/summarize_benchmark.py
python -m pytest -q
python -m src.nondeterminism_check results/benchmark30/course/flip_a.jsonl results/reproducibility/flip_b.jsonl
python -m src.nondeterminism_check results/smolvla_baseline_seeds6-11.jsonl results/smolvla_refactor_seeds6-11.jsonl results/smolvla_d15_seeds6-11.jsonl
```

公开归档将 `video` 中的本机路径改为相对引用，保留原实验数值。清单分别登记公开文件和原始文件的 SHA-256。视频、模型权重与数据集由外部资源提供。`repro_a.jsonl` 有一条历史记录因换行损坏，上面的命令使用可直接比较的记录。

## 微调与重新评测

**训练。** 使用课程项目的 `train_model.py`、`omy_pnp_language` 和 LeRobot。训练入口加载 `lerobot/smolvla_base` 作为初始化，表格中的课程对照权重来自单独的课程任务 checkpoint。[原始 YAML](configs/archive/smolvla_omy.yaml) · [最终 checkpoint 保存的训练配置](configs/archive/train_config_020000.json) · [训练步数记录](configs/archive/training_step_020000.json)

复制原始 YAML 作为运行配置，将 `dataset.root` 指向语言示教数据，`output_dir` 指向新的训练目录。然后在课程工程根目录用 `python train_model.py --config_path <新配置的绝对路径>` 启动。归档中的配置记录了 batch size 1、随机种子 42、20,000 步、每 10,000 步保存一次；20k 训练的 loss 历史没有留档。

**评测。** 本机参考环境为 Python 3.10.21、PyTorch 2.7.0+cu128、MuJoCo 3.1.6、LeRobot `10b7b3532543b4adfb65760f02a49b4c537afde7`，另需 PyYAML、Pillow 和视频写出依赖。准备课程工程中的 `mujoco_env/`、`asset/`、语言数据和模型权重。评测模板中的相对路径从仓库根目录计算，可按上游工程、数据和权重的实际位置调整。

```powershell
python -m src.evaluate --config configs/default.yaml
python -m src.evaluate --config configs/finetuned.yaml
```

两个模板分别通过 seed 6 的单步真实推理检查。它们默认评估 seed 6–11。要复跑 30 seed，分别复制配置并依次填写 0–5、6–11、12–17、18–23、24–29，每组用一条命令在新进程执行。为每组设置独立的 `paths.output_root`。评测输出位于该目录的 `smolvla_closed_loop/`，重新运行同一配置前先切换输出目录。模型载入使用与权重对应的数据集统计量。

## 来源与致谢

评测代码来自原 [pnp-policy-eval](https://github.com/chen1497611652-wq/pnp-policy-eval) 的 `2748346`，图表和报告来自 `91b47cc`、`78b85d7`。30 seed 基准和训练记录由原课程工程的本机归档整理。

`src/evaluate.py` 与 `src/video_io.py` 改编自 [Datawhale every-embodied](https://github.com/datawhalechina/every-embodied) 的「04-AMD-ROCm策略复刻专题」中的同类脚本，原作 Copyright (c) Datawhale and contributors，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权。本项目增加 YAML 配置、严格物理判定拆分与随机性检查，并保留原仿真控制过程。
