# 单一 artifact key 核验的审查与验证

执行前两名未参与本片设计/实现的reviewer先依据原TUF规范、Sigstore流程与
本片要求建立正常/边界/失败预期，再审精确候选。唯一资源子树P2已修复并
精确双审各0/0/0后才恢复环境；未在前置通过前安装/导入新SDK。

实际恢复CPython3.13.16及六包exact closure、伴随许可复制通过；最终14项
定向测试通过。首轮根过期测试的额外网络时序断言已按规范/实际SDK核正，
要求精确根过期异常及无snapshot/目标；macOS自动CF键导致CLI联网前拒绝，
先更新计划/有限校验，再经双审使用。两项运行期修正的精确差异双审均各
0/0/0，保留首次失败，未把参数/网络失败当密码学反例。

一次真实读取于2026-11-03T08:05:15.674517Z开始、08:05:37.093753Z结束，
root10逐版到16及metadata/目标核验通过，原177-byte key完全同字节；
[报告](TUF_ARTIFACT_KEY_VERIFICATION.md)保留角色version/expiry/hash及bootstrap
假设。实际调用仅公开读/自有缓存，Cosign/OpenBao及原生KV诊断执行0。

执行后精确独立双审尚待；当前不得提前记交付accepted。18路径/1,081本地
链接/2,553保护及32原CSV核对通过；旧50+50/4仅按当前与原无Git导出的33
输入逐字节未变复用，本次未重跑旧suite。沿用已确认的实际model metadata
不可见限制，不称跨模型盲审；仓库检查不等平台验收。

下一步仍需trusted_root.json及完整TLog/SCT/keyless、Cosign许可/安全适用性；
原组织身份/治理/合法source/current未知仍blocked，软件TUF不得产生授权。
