---
title: "Play2Perfect: What Matters in Dexterous Play Pretraining for Precise Assembly?"
short: Play2Perfect
authors: [Tyler Ga Wei Lum, Kushal Kedia, C. Karen Liu, Jeannette Bohg]
year: 2026
venue: CoRL (Best Paper Finalist)
arxiv: https://arxiv.org/abs/2606.26428
website: https://play2perfect.github.io/
code: https://github.com/kushal2000/play2perfect
categories: [dexterous-manipulation]
keywords: [dexterous hand, RL pretraining, play data, precise assembly, tight insertion, sim-to-real, sparse reward, SAPG]
tldr: 先让多指手在仿真里"玩"1000 种物体、追随机 6D 目标位姿，学到通用的手内操作先验；再用稀疏奖励 finetune 到精密装配。比从零训练（即使用密集奖励）样本效率高 33 倍，zero-shot 真机在 0.5 mm 间隙插入上成功率 60%。
status: read
rating: 4
added: 2026-12-05
reviewed: 2026-12-05
cover: https://play2perfect.github.io/static/images/interactive-preview.png
related: []
---

## 一句话

**接触丰富的精密装配直接用 RL 从零学很难**：奖励稀疏、要靠多指在手内精细调整、对扰动敏感。Play2Perfect 的回答是先做**与任务无关的 play 预训练**（在空中把各种物体摆到各种 6D 目标位姿），得到一个会抓、会手内重定向、会到达目标的先验，再用**只有稀疏奖励**的 RL 把它"打磨"到具体装配任务。

论文标题里的 "What Matters" 才是主要贡献：系统消融了 play 预训练的四个设计维度（物体多样性、训练目标、轨迹多样性、目标精度），回答了"怎样的 play 才能迁移到精密装配"。

## 方法：两阶段流程

点击图中的方块可以看每个组件的细节，以及它在消融里的表现。

{{viz: viz/pipeline.html height=560 caption="两阶段流程（Claude 绘制，可点击）"}}

几个关键设计：

- **统一的目标接口**：观测里只放"当前关键点 + 目标关键点"。play 阶段的目标是随机采样的 6D 位姿，finetune 阶段的目标换成 CAD 拆卸反推出来的路径点，策略网络完全不用改。这是先验能直接迁移的前提。
- **Assembly-by-disassembly**：从装配好的 CAD 反向拆开零件，自动得到预插入位姿、拧螺丝每 90° 一个偏移这类路径点，用来代替人工设计的多阶段密集奖励。
- **稀疏 finetune 奖励**：只有平滑项和路径点 bonus。抓取、抬起这些"教会它怎么做"的奖励都去掉了，因为先验里已经有了。

原文的流程视频：

{{video: https://play2perfect.github.io/static/videos/pipeline.mp4 caption="项目主页：two-stage pipeline"}}

## 关键结果

{{viz: viz/results.html height=520 caption="关键结果（Claude 根据论文数字重绘，可悬停，含表格视图）"}}

| 指标 | Play2Perfect | 对照 |
|---|---|---|
| fixtured insertion 达到高成功率的训练时间 | 约 2–5 h | 从零 + 密集奖励 >100 h（**33×**）；从零 + 稀疏奖励 24 h 无进展 |
| 10 N 外力扰动下的成功率 | 最大扰动仍 >75% | 从零（密集奖励）约 20%，更大扰动下为 0 |
| 真机 Tight-Insertion 0.5 mm | 6/10 | Play-only 0/10 |
| 真机 Assemble-Beam 端到端 | 12/20 | — |
| 真机 Screw-Leg 端到端 | 5/10 | — |
| 仿真日常插入（iPhone 插头 / YCB 叉子） | 90% / 90% | finetune 8.4 h / 2.8 h |

原文 Fig. 4（项目主页版本）：

![四个装配任务上成功率随训练时间的变化](https://play2perfect.github.io/static/videos/2a.png)

## What matters：四个消融

| 维度 | 试了什么 | 结论 |
|---|---|---|
| 物体多样性 | 10 / 100 / **1000** 个物体 | 越多越好，单调上升 |
| 训练目标 | 只平移 / 只旋转 / **完整 6D 位姿** | 只平移学不会朝向控制；只旋转比 6D 低约 10 个点 |
| 轨迹多样性 | 固定 10 条 / 固定 100 条 / **在线随机** | 10 条和 100 条差不多；在线随机最快、平台最高 |
| 目标精度 | 10 cm / 5 cm / **1 cm** | 10 cm 不能迁移；5 cm 平台约 60% |

作者总结的主线：**预训练要逼着手指做手内操作**，而不是抓住物体后只靠移动手臂。只平移的目标、太松的容差、太少的轨迹，都允许"固定抓握 + 移动手臂"这种捷径，所以迁移差。

下面这个示意动画可以直观看出容差和轨迹来源的影响（不是论文数据）：

{{viz: viz/goal-chain.html height=640 caption="示意：目标链、目标容差与轨迹覆盖（Claude 绘制）"}}

原文 Fig. 6（项目主页版本）：

![四个预训练设计维度的消融](https://play2perfect.github.io/static/videos/pretraining_ablations.svg)

## 局限（作者自述）

- 每个技能的时间跨度都较短：步骤顺序、零件选择和目标都由外部给定。
- 每个任务（或每类任务）单独 finetune 一个策略。附录里统一策略的表现相当，但不是主结果。
- 策略**看不到夹具和周围几何**，只能靠物体位姿和目标位姿。作者把视觉或触觉输入列为未来工作。
- 依赖 FoundationPose 追踪，遮挡或快速运动时会失效。
- 真机夹具是用胶带固定的，有一定柔顺性，仿真里没有建模。

## Claude 的解读

> [!claude] "33×" 要看清楚分母
> 33× 的对照对象是**在 fixtured insertion 上**、**带密集多阶段奖励**的从零训练（>100 h）。这个对照本身是公平的，因为作者确实给 baseline 设计了奖励。但它没有计入 play 预训练的成本：24,576 个环境 × 7 天。更准确的说法是：*一次性的预训练成本，可以摊销到每个新装配任务约 1 天的 finetune 上*。如果只有一个任务，总成本反而更高。

> [!claude] 真正的贡献是"什么样的 play 有用"
> 用 play 预训练加速 RL 这个思路并不新（Learning Latent Plans from Play、MimicPlay 等）。这篇的价值在于把灵巧手 play 的**设计空间**拆成四个维度，并给出了明确结论。其中最值得记住的是"目标容差 1 cm vs 5 cm"：预训练阶段的精度要求，直接决定了下游能达到的精度上限。

> [!claude] 精度来自哪里？
> 0.5 mm 间隙的插入，靠的是闭环的反复微调（见主页的慢放视频和 recovery 视频），而不是一次性精确对准。策略看不到孔，只知道目标位姿，所以感知到的"误差"全部来自物体位姿估计和 CAD 路径点。这意味着整个系统的精度天花板由**位姿追踪精度**决定，失败分析里的 4 次跟踪丢失也印证了这一点。

> [!claude] 和 sim-to-real 相关的细节值得借鉴
> SDF 网格只用在接触关键区域，兼顾了精度和并行速度。域随机化里加了随机外力和力矩，这很可能是抗扰动性能好的直接原因。另外，臂用 delta 动作、手用绝对动作、再加 EMA 平滑，这种组合也值得在自己的系统里试试。

## 与我研究的联系

> [!question] Play 先验能不能作为插入策略的初始化？
> 我们做的是精密 6-DoF 插入的通用框架。Play2Perfect 说明，与任务无关的 6D 目标到达先验，可以大幅降低插入任务的 RL 难度。我们的框架能否同样从某种"通用到达/对准"先验出发？那个先验应该是什么形式？

> [!question] 目标精度消融对我们的启示
> 他们发现预训练的目标容差直接限制下游精度。我们训练或采集数据时的精度要求，是否也存在类似的"上限效应"？

> [!question] 不看几何、只用位姿：是优点还是缺点？
> 只用位姿让策略很容易泛化到新的 CAD，但看不到夹具意味着位姿误差没法补偿。我们的方法在这一点上做了什么不同的选择？

## 讨论记录

<!-- 每次和 Claude 讨论后，把结论追加在这里，并注明日期 -->

- **2026-12-05**：首次整理。

## 我的批注

> [!me] 在这里写你自己的想法
> 这个区块和"讨论记录"之外的内容可以随时改。Claude 不会改动 `[!me]` 区块里的文字。

## 待读的相关工作

- **Play 学习**：Learning Latent Plans from Play；MimicPlay；Dex4D；SimToolReal
- **灵巧 RL 与 sim-to-real**：DextrAH-G；DeXtreme；Visual Dexterity；DexterityGen；Emergent Dexterity via Diverse Resets
- **装配**：IndustReal；AutoMate；Fabrica；FurnitureBench；FMB；JUICER
- **算法**：SAPG

## TODO

- [ ] 在浏览器里跑一下项目主页的交互 demo（MuJoCo）
- [ ] 看附录里统一策略和任务专用策略的对比（Fig. 16）
- [ ] 读 SAPG，搞清楚它相比 PPO 好在哪里
- [ ] 对比 IndustReal / AutoMate 的 sim-to-real 设置和本文的区别
- [ ] 想清楚：我们的插入框架能否借鉴 play 预训练，写到 [[dexterous-pretraining-questions]]
- [x] 第一次通读并整理笔记
