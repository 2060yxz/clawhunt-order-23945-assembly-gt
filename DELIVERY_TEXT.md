# Delivery - Order 23945

交付 1 个可编辑的 Blender「装配体参数系统」GT。公开仓库（匿名可访问，完整包在仓库内）：

https://github.com/2060yxz/clawhunt-order-23945-assembly-gt

主文件 `package/assembly_params_GT.blend`，构建与验证环境为 Blender 5.3.1。系统不是合并后的最终网格或截图替代品，而是保留原生可编辑结构：12 个核心对象、16 个场景对象、2 个程序化材质、1 个生成并打包的贴图、控制器上的 11 个装配参数、未 Apply 的 Geometry Nodes 参数化紧固件阵列、原生 Transform 约束、2 根骨骼的 Armature/Rig、4 个驱动器，以及 1-120 帧 24 fps 动画。

## 验收标准逐条对应

1. 可打开的 .blend：`package/assembly_params_GT.blend` 通过 `blender -b package/assembly_params_GT.blend --python scripts/verify.py` 打开并检查，PASS。
2. 完整性：`verify.py` 输出 `external_resources_loadable` PASS，缺失外部文件数为 0，生成贴图已 Pack；4 张关键截图与 120 帧 MP4 均在仓库中。
3. 可编辑性：Geometry Nodes 修改器未 Apply，包含 6 个节点；Transform 约束、2 根骨骼 Armature/Rig、4 个驱动器和关键帧动画均保留为原生结构，PASS。
4. 复杂度：控制器含 11 个装配参数；Geometry Nodes、约束、Rig、驱动、动画、空间装配、材质和贴图共同构成可编辑系统；`verify.py` 输出对应 PASS。
5. 可出题可验证：仓库 README 给出可执行任务——把 `Fastener Count` 从 7 改为 13，评估网格从 42 面变为 78 面并渲染 frame 1；`verify.py` 已验证该参数变化，PASS。
6. 来源与授权：全部几何、代码、贴图和动画均为 2026-12-29 针对本单新生成；无生产数据、凭证、个人隐私或第三方受限素材；CC0-1.0 授权覆盖内部 AI 评测、分析、改编造题和二次加工，PASS。

## 可复现验证

在仓库根目录运行：

```bash
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py
```

本次复跑结果为 `TOTAL: 21 PASS / 0 FAIL`，退出码 0。`REPORT.md`、`logs/verify_report.json` 和 `SHA256SUMS.txt` 记录完整证据与哈希。

## 交付物

`package/assembly_params_GT.blend`、`scripts/build_scene.py`、`scripts/verify.py`、`REPORT.md`、`README.md`、`renders/assembly_params_GT.mp4`（1280x720、24 fps、120 帧）、4 张关键截图、生成贴图、机器可读校验报告和 SHA-256 哈希。
