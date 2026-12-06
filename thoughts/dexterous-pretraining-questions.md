---
title: 灵巧预训练能否用于精密插入？
keywords: [pretraining, precise insertion, research question]
tldr: 跨论文的研究问题：与任务无关的操作先验（play、grasp、6D 到达）对精密 6-DoF 插入到底有多大帮助，先验应该是什么形式。
added: 2026-12-05
related: [play2perfect]
---

## 起点

[[play2perfect]] 说明：在灵巧手上，"追随机 6D 目标"的 play 先验，可以让稀疏奖励的装配 RL 从完全学不会，变成 2–5 小时就能学会。

## 想要回答的问题

> [!question] 先验的形式
> RL 策略权重（Play2Perfect）、大规模抓取预训练、还是演示数据训练的基础模型——对精密插入来说，哪种先验最划算？

> [!idea] 可以做的小实验
> 拿我们的插入任务，用"6D 到达"这类通用目标做一轮预训练，再在插入上 finetune，看样本效率能否复现类似的提升。

## 待补充的论文

- [ ] 读完相关工作后，把对应论文加进来并用 `related` 连上
- [ ] 整理一张对比表：先验类型 × 下游精度 × 是否真机
