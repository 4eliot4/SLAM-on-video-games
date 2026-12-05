# 12 月 5 日会议准备：大家做到哪里，你可以接什么

核对来源：共享研究问题文档、WhatsApp 群近期消息、仓库四个已有分支。这里只把已看到的代码/输出算作已完成；计划和群里的进度陈述单独说明。

## 已完成与尚未完成

| 成员 | 已有成果 | 目前不能据此声称 |
|---|---|---|
| Eliot | `Eliot/Spatial`：COLMAP 特征、匹配、稀疏和稠密重建脚本；18 秒左右 CS2 片段，89/89 帧注册，21,930 个稀疏点。README 报告稠密点云 873,159 顶点，提供预览。 | 0.393 px 重投影误差不是相机位置真值误差；还没有在这个片段上验证真实轨迹/表面精度。仓库包含稀疏模型，但没有 `fused.ply` 本体，`fused.ply.vis` 不能替代点云。 |
| Shivamm | `Shivamm/CS2_SLAM`：6 个系统、7 个片段的实验报告/CSV，数据准备、GT 提取、分段评估和运行脚本。还已有 HUD mask、ORB/DPVO mask 补丁、切镜检测 `cuts.py`、拼接和合图评估 `merge_eval.py`。 | 有脚本不等于已有验证结果。当前检查到的报告还把 mask 后性能、切镜后的重启、跨玩家合图列为下一步。不要把 66 个已完成调度任务当成 66 次独立 SLAM 实验；群里报告的是 47 runs。 |
| 臻心 | 12 月 4 日 14:59 群消息明确说在调试 Shivamm 发现的 HUD 问题。 | 共享文档的 Zhenxin 部分仍只有“1.”，当前远端未见单独分支；尚未看到可核验的最终结果。不能据此推断她没有做工作。 |
| 你（Yuan） | `yuan/pubg-orb-slam3-baseline`：PUBG 原始/行走/裁剪试验与逐帧诊断。行走片段中 52.97% 的地图关联特征观测位于近似 minimap 区域，3 秒后是 74.09%。 | Tracking OK 不是轨迹正确；没有真实轨迹 GT，裁剪还改变了可见场景，不能把其差异全部归因于 HUD。 |

Shivamm 的结论应这样读：干净、平稳片段上 DPVO、DPV-SLAM、ORB-SLAM3 很准（约 0.06–0.12% 路径长度）；ORB 的地图经常断裂，B2 最大地图覆盖约 17–31%。VGGT 在某些急转片段更稳，但精度与表现随视角变化，不能称为全面赢家。DPV-SLAM 是目前较一致的连续轨迹基线，跨玩家地图合并还需要单独解决。HUD 的受控对比已经很充分，接下来该验证修复是否奏效。

视频、replay 和逐帧 GT 没有放在团队仓库。当前 Drive 搜索也没有找到群里提到的 README Word 报告，因此这里使用 GitHub 上可读取的报告/原始汇总 CSV，不声称读过那份 Word 文件。

## 建议：今天交缩放小实验，后续接相机变化与几何诊断

你文档中的第二个问题“缩放会不会被当成前进”最适合会前落地：无需重装六套系统，也无需下载新数据；直接复用 Eliot 的结果，与臻心的 HUD 调试互补。

今天已经运行两组试验：

1. **真实 CS2 重建几何上的缩放注入**：89 个视角 × 5 个缩放 × 3 种内参处理，共 1,335 个拟合。1.2× 时，固定内参的有效拟合为 87/89，虚假位置变化中位数为场景中位深度的 6.77%；正确补偿后数值上接近零。固定内参的残差也很大，所以真实系统可能丢跟踪，不能说它一定接受虚假运动。
2. **有独立真值的合成对照**：平面/多深度 × 静止/前进 × 缩放与补偿，共 24 组。相机静止、平面深度 8、放大 1.2×，错误内参会估计前进 1.333 单位，残差仍接近零。正确补偿可以同时消除假运动并保留真实前进。

脚本本机运行约 5 秒，依赖安装和首次字体缓存另计。它是 PnP 几何机制验证，**不是完整 ORB-SLAM3 成功改进，不是 ATE，也没有测量真实开镜镜头**。它的价值是把你的研究问题变成可重复、可证伪的测试，并说明为什么“重投影误差低”还不够。

会后优先把同样的四个条件接到一个已有短片段：静止不缩放、静止加缩放、真实移动不缩放、真实移动加缩放；记录位移误差、跟踪失败和地图重启。先使用已知缩放因子，不在两周期限内同时扩展到未知缩放估计和新数据集。

**团队主线仍是现有 CS2 数据上的 HUD 修复、切镜处理和共享地图。** 你可以承担相机变化的诊断/评估，与已有 `cuts.py` 对接；Eliot 负责可视化，Shivamm 保留系统/GT 基础，臻心负责 HUD。分工应在会上确认。你第一个“回头帮助合图”的想法适合作为共享地图阶段的后续对照，但要避免把同一张图重复播放造成虚假的合并成功；第三个 minimap 融合目前需要额外识别、坐标对齐和独立评价，不宜在会前仓促宣称跑通。

## 可直接在会上说的英文

> I reused Eliot's reconstructed CS2 landmarks for a small calibration stress test based on my zoom question. With fixed intrinsics, an injected 1.2x zoom produced a median pose shift of about 6.8% of scene depth across valid fits. Known-zoom compensation recovered the original pose numerically. The key control is a flat scene: zoom can look exactly like forward motion even with almost zero reprojection error. This is a PnP mechanism test, not an end-to-end SLAM improvement. I can next test the same controls on one of our existing clips and report tracking failures separately, while Zhenxin works on the HUD.

展示 [`results/zoom_pilot.png`](results/zoom_pilot.png)，详细方法和局限在 [README](README.md)。本说明没有发送到群里。

## 核对链接

- [共享研究问题](https://docs.google.com/document/d/1JsYDPpssVp09Mdue5iYXFfQP1OXFODAT_IKH3QVc2Tw)
- [Eliot 的重建](https://github.com/4eliot4/SLAM-on-video-games/tree/86d706957425309d239a1e115bb59faba288ae8c)
- [Shivamm 的结果](https://github.com/4eliot4/SLAM-on-video-games/blob/bf6f8a6ba1e57d9bf6cc200123e5fc5c4bfdd3c9/experiments/cs2_slam/docs/results_overnight.md)
- [你已有的 PUBG 结果](https://github.com/4eliot4/SLAM-on-video-games/blob/c9cadff75cbb159670245c2cdbed485d95a8fe0a/experiments/pubg_orb_slam3/RESULTS.md)
