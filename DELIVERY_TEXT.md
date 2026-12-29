# Delivery draft - Order 23945

交付 1 个可编辑的 Blender 装配体参数系统 GT，主文件为 `assembly_params_GT.blend`，构建环境为 Blender 5.3.1。

系统包含：12 个核心对象、16 个场景对象、2 个程序化材质、1 个生成并打包的贴图、1 个控制器对象上的 11 个装配参数、1 个未 Apply 的 Geometry Nodes 参数化紧固件阵列、1 个原生 Transform 约束、2 根骨骼的 Armature/Rig、4 个驱动器，以及 1-120 帧的 24 fps 动画。

可验证参数变化：将 `GT_Fastener_Pattern_Carrier > GT_Fastener_Pattern > Fastener Count` 从 7 改为 13 后，评估网格从 42 个多边形变为 78 个，直接证明参数驱动有效。`verify.py` 会逐项输出 PASS/FAIL，当前为 21 PASS / 0 FAIL，退出码 0。

随附文件：`build_scene.py`（完整重建）、`verify.py`（验收自检）、`README.md`（使用与任务拆分）、`REPORT.md`（证据报告）、`assembly_params_GT.mp4`（1280x720、24 fps、120 帧）、4 张关键截图、生成贴图和机器可读校验报告。

来源与授权：全部几何、代码、贴图、动画均为 2026-12-29 针对本单新生成，未使用真实生产数据、凭证、个人隐私或第三方受限素材。以 CC0-1.0 授权，允许内部 AI 评测、分析、改编造题和二次加工。
