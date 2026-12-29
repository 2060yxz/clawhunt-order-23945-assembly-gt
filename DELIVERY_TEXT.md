# Delivery - Order 23945

交付 1 个可编辑的 Blender「装配体参数系统」GT。公开仓库（匿名可访问，完整包在仓库内）：

https://github.com/2060yxz/clawhunt-order-23945-assembly-gt

主文件 `package/assembly_params_GT.blend`，构建与验证环境为 Blender 5.3.1。系统不是合并后的最终网格或截图替代品，而是保留原生可编辑结构：12 个核心对象、19 个场景对象、2 个程序化材质、1 个生成并打包的贴图、控制器上的 12 个装配参数、未 Apply 的 Geometry Nodes 参数化紧固件阵列（10 节点）、原生 Transform 约束、2 根骨骼的 Armature/Rig、4 个驱动器（12 条驱动曲线），以及 1-120 帧 24 fps 动画。

场景是一台台式龙门装配单元：2.6 x 1.24 m 底座（台面刻有 `GT 23945 PARAMETRIC GANTRY`）、双立柱、1.86 m 横梁、沿立柱在 z=1.62 到 0.78 之间下降的橙色滑板、立式导轴、偏置伺服电机与检修盖；7 颗六角螺栓由 Geometry Nodes 生成在滑板正面，随滑板一起移动。

## 验收标准逐条对应

1. 可打开的 .blend：`package/assembly_params_GT.blend` 通过 `blender -b package/assembly_params_GT.blend --python scripts/verify.py` 打开并检查，PASS。
2. 完整性：`external_resources_loadable` PASS，缺失外部文件数为 0，生成贴图已 Pack；4 张 1920x1080 关键截图与 120 帧 H.264 MP4 均由交付的 .blend 直接渲染得到。
3. 可编辑性：Geometry Nodes 修改器未 Apply；Transform 约束、2 根骨骼 Armature/Rig、4 个驱动器和关键帧动画均保留为原生结构，PASS。
4. 复杂度：控制器含 12 个装配参数；Geometry Nodes、约束、Rig、驱动、动画、空间装配、材质、贴图与三点布光共同构成可编辑系统，PASS。
5. 可出题可验证：README 给出可执行任务——把 `Fastener Count` 从 7 改为 13，评估网格从 56 面变为 104 面并渲染 frame 1；`verify.py` 已实测该参数变化（polys 56 → 104，delta 48），PASS。
6. 来源与授权：全部几何、代码、贴图和动画均为 2026-12-29 针对本单新生成；无生产数据、凭证、个人隐私或第三方受限素材；CC0-1.0 授权覆盖内部 AI 评测、分析、改编造题和二次加工，PASS。

## 可复现验证

在仓库根目录运行：

```bash
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py
```

本次复跑结果为 `TOTAL: 25 PASS / 0 FAIL`，退出码 0。视觉证据同样可量化：4 张截图为 1920x1080，平均亮度 0.389-0.455、对比度 0.201-0.235，两两最小平均亮差 0.021（互不重复）；MP4 为 H.264、1280x720、24 fps、120 帧、5.00 s，首末帧平均亮差 0.021，滑板下降清晰可见。`REPORT.md`、`logs/verify_report.json`、`logs/media_report.json` 和 `SHA256SUMS.txt` 记录完整证据与哈希。

## 交付物

`package/assembly_params_GT.blend`、`scripts/build_scene.py`、`scripts/render_evidence.py`、`scripts/verify.py`、`REPORT.md`、`README.md`、`renders/assembly_params_GT.mp4`（1280x720、24 fps、120 帧）、`renders/01_hero.png`、`02_carriage_travel.png`、`03_fastener_row.png`、`04_front_elevation.png`、生成贴图、机器可读校验报告和 SHA-256 哈希。
