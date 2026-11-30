# CT466 r36 Provider 外部服务投影发行关系

`accepted`（有限 C3）。验证同一 Provider Lifecycle authority 下单个
外部服务投影 key 的发行、后继与历史恢复。

## 范围与权威

采用 CT312 选定的 accepted r36。依据 member01 第 31 行、member03 第
189–222 行、member09 第 123–131 行和有效 ADR-BP02-004-R2 原事实条款。
承接 CT442 的 PV-W047、PV-W056–062、PV-W070–078。复用 CT444 单 key
SQLite 五成员事务及 CT445/446 的独立原 source、Lineage 关联和 trust/read
比较。新 profile 独立选定投影 key 及固定的原 issuer/服务 identity，按原 scope
和后继约束比较，保存完整投影字节及当次
选定的来源观察 Digest，以历史匹配恢复原回执与待发布义务。

输入为独立提供的合成观察。真实发行认证、合法原读、实际 Lineage 原事实、
跨 owner 排序、物理持久性、实际发布、binding 发行、配置、激活及 Gate 各按
各自计划验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md` 和
`spec/contract/source_inputs/provider_r36/` 下的 `definition_issuance.py`、
`projection_issuance.py`、`tests/test_projection_issuance.py`、`README.md`。

实跑 Provider 套件，核旧 definition 字节和回执兼容性。新投影测试核五成员
同提交和单项失败回滚、来源选择漂移、原 issuer/身份互换及重开冲突、
后继前驱和 revision 的恢复边界、独立 key 及只读历史恢复。
检查路径、链接、原工作及 `git diff --check`，由两位独立 reviewer 审精确候选。
源漂移、旧接口或存储兼容性失败、P1/P2 未闭时保留差异并停止接受。回滚用新
显式提交。原父、工作和 P1–P7 的状态按原表，偏差和余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件通过 129/129，含 9 项
投影定向测试。新旧 DefinitionStore 对同一初发、后继及恢复产生相同完整
SQLite 字节与回执。以旧数据库字节在新接口重新打开，恢复原回执。
核九路径、五链接、17 个既有工作及 `git diff --check`。

首审发现投影能发行无法用于恢复或后继的 revision。发行前统一校验
revision，覆盖 NUL、801 字节拒绝及 800 字节可恢复。补充同 key 的原发行者
与服务身份约束，验证后继和重开时的错配拒绝。独立语义和结构复审各为
P1/P2/P3 0/0/0。无余项或实施偏差。原父和 P1–P7 保持 `open` /
`not_executed`，真实原证据与实际发布继续开放。
