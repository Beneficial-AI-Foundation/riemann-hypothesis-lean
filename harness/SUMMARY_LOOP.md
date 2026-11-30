# Summary agent 当前怎么循环

一次运行从一个指定的 Lean 定理开始。脚本读取它的原证明，生成一份不超过 500 个英文词的 LaTeX 证明草图。草图写出证明主线，并把需要补证的步骤列为 `Gap 1`、`Gap 2` 等。**这些 gap 只是草图中的数学命题，不需要在 Lean 源码中有对应的 theorem。**

接下来反复做这几步：

1. 检查草图能否编译、是否超过词数限制，以及 gap 编号是否连续。检查失败就重新生成。
2. 用一个新会话复核草图：**先暂时假设所有 gap 的完整陈述为真**，检查草图主线能否推出当前目标，单独记录这个条件性结论及缺失环节；再逐个尝试证明 gap；最后检查去掉临时假设后整份论证是否闭合。即使某个 gap 尚未证明，也能判断草图主线是否接得上；但不能判定完整论证通过。
3. 如果复核没通过，**overall agent** 阅读草图和复核意见，决定下一步：若假设所有 gap 后主线仍不闭合，就修改当前草图；若主线闭合但有未证明的 gap，可为其中一个写子草图，或修改当前草图（包括有问题的 gap 陈述）。决定和理由会保存下来。
4. 若选择子草图，直接以该 gap 的原陈述为目标；子草图也可以提出新 gap，无须创建 Lean theorem。子目标通过后，把它的证明交给父草图的新复核会话，确认它能填上原 gap，并能接成当前目标。若一次子草图尝试未通过，问题会交回父层的 overall agent，让它决定重试这个 gap 还是修改父草图。

例如，第一次复核原草图时，Gap 1 未通过，Gap 2 通过。overall agent 若判断 Gap 1 陈述合理，就为它生成子草图；子草图可以提出 Gap 3、Gap 4。若它判断 Gap 1 缺少假设，就修改原草图并重新复核，而不悄悄把子目标改弱。gap 编号在一次运行中全局连续。

只有**假设 gap 后的主线闭合、原定理的所有 gap 都通过，且完整论证闭合**，运行才记为 `passed`。这只是 AI 的 informal 复核，**不是 Lean 类型检查**。

反复拆分 gap **不保证**最终能消除所有 gap：某个 gap 可能需要新的关键思路、原陈述可能有误，或者子草图一直产生新的未证明步骤。当前脚本也有生成次数和递归深度上限。

入口是 [`run_sketch_loop.py`](run_sketch_loop.py)：

```bash
python3 harness/run_sketch_loop.py --source src/path/to/Target.lean --target Namespace.theoremName
```

默认目标是 `GlobalTheory.SquareAgree.mem_kerPD`；它已有通过记录，重跑需加 `--force`。`--max-rounds` 限制整棵树生成的草图总数，默认 3；`--max-depth` 限制子 gap 深度，默认 4。`--overall-model` 可单独指定 overall agent 的模型。未在限额内完成时记为 `round_limit_reached`。

草图、overall agent 的决定和每步状态保存在 `harness/runs/`，复核记录保存在 `harness/reviews/`。[`mem_kerPD` 试跑](runs/GlobalTheory_SquareAgree_mem_kerPD_20261127T105607Z/run.json)通过了原草图的两个 gap。2026-11-30 的 [`normPrimes_short_interval_lower` 自然试跑](runs/GlobalTheory_Hk_normPrimes_short_interval_lower_20261130T032218Z/run.json)也在第一次复核通过。随后在[受控分支试验](runs/GlobalTheory_Hk_normPrimes_short_interval_lower_20261130T032828Z/run.json)中，首轮草图复用该自然试跑的结果，并人工注入首轮复核失败；真实 overall agent 选择展开 Gap 1，真实子草图生成和独立复核通过，真实父层复核也通过。这个试验验证了后半段的实际模型调用，但没有观察到自然产生的复核失败。
