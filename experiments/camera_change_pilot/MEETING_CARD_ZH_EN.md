# 会上直接照着说

## 约 1 分钟英文

I want to focus on camera changes: zoom and switching between players.

My earlier test used Eliot's COLMAP model. It showed that ignoring zoom can cause false camera movement in a controlled pose test. I have not tested that in a full SLAM run yet.

Today I checked the data used to split clips D and D2. At the player switch, two different positions have the same timestamp. I found that the existing split script can put one point from the first player into the second player's path. I fixed the preparation step and checked it with the real ground-truth files. This is a data fix, not a SLAM accuracy result.

Next, I suggest comparing the full D2 clip with a manual split and an automatic split. I will check tracking coverage, recovery time, and pose error. The videos are not in GitHub, so I need the shared video folder to run that comparison.

## 中文意思

我想负责相机变化：缩放和玩家视角切换。

之前我基于 Eliot 的模型做了位置估计小测试，发现忽略缩放会产生假的相机运动，但还没有跑完整 SLAM 来验证。

今天我检查了 D/D2 的切分数据：切镜时两个玩家的位置共用一个时间戳。现有切分脚本可能把前一个玩家的一个点放到后一段。我修好了数据准备步骤，并用真实真值文件做了检查。这是数据处理修复，还不是 SLAM 精度提升的结果。

接下来我建议比较完整视频、人工切分和自动切分，观察跟踪覆盖率、恢复时间和位置误差。GitHub 没有原视频，需要团队共享视频文件夹。

## 图怎么解释

打开 `figures/boundary_selection.png`。蓝色是第二个玩家实际路径的长度；橙色是错误混入的另一个玩家位置造成的间隔。我们从分段数据中排除了这个错误点。不要把“31.6%”说成 SLAM 提升：它只是这个软件测试设置下，路程分母被多算的比例。实际视频的切镜帧尚未核对。

## 如果被问到

- **这和臻心有什么关系？** 使用她上传的 GT 和已有运行基础；她负责 HUD，我接相机变化及分段评价。
- **这和 Eliot 有什么关系？** 之前 zoom 测试用他的三维重建；之后可把轨迹给他做三维可视化。
- **切镜检测器是你新写的吗？** 检测方法复用 Shivamm 的脚本，我补了数据准备、验证和公平对比方案。
- **原有结果是不是错了？** 不能这么说。已发布的是最长地图评分，不一定经过这个切分流程，也未证明它们跨过切镜。
- **切分能不能让 SLAM 更好？** 还不知道，需要跑完整片段与分段对照；系统可能本来就会重启。
- **是否完成多人地图合并？** 没有。各段独立对齐、评分不代表它们进入了同一个地图。

## 会上要确定的三件事

1. 我接相机变化方向，先做 D2 切镜对照是否合适。
2. D2 原视频/15 fps 帧的共享地址，以及使用谁的 ORB 运行环境。
3. 首轮交付：三条件结果表 + 切镜前后的轨迹/跟踪状态图；每条件三次重复。
