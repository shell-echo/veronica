# CT468 r36 Provider Binding 发行前置

`accepted`（有限 C3）。核同一拟发行 Binding 的五组精确前置，
以及 definition-bound basis 与其直接成员的一致性。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member03 第 157–183、223–227 行，
member01 第 22、29 行、member03 第 26–44 行、member09 第 106–133 行及
ADR-BP02-004-R2。接续 CT442、CT444、CT466，
关联 PV-W048、PV-W079–083、PV-W101。只覆盖一个 definition、一个
外部服务投影、一组非空 Profile、一个 scope 和一个 definition-bound basis。
精确引用带 kind、owner、identity、revision、canonical Digest。独立选定和
实际观察必须覆盖同一组当前前置，并与请求的精确 lineage 和 scope 对齐。按 basis 的冻结内容验证其 role、Digest、
前四组引用顺序和限定配置输入，使用当前 head 与 BP02 applicable disposition
观察。单层 basis 的配置输入形状封闭，传递配置证明另行核定。

此片结果仅是内容与合成观察的局部比较。实际发行、各原 source/current、
合法读取、独立 scope 及 lineage 证明、外部配置证明、跨 owner 顺序、持久
事务、激活、dispatch 和 Gate 分别按自己的验收条件。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `binding_prerequisites.py`、
`tests/test_binding_prerequisites.py`、`provider.py` 和 `README.md`。

实跑 Provider 套件。覆盖五组缺失、错版、不同观察、重复与顺序错误、未知或
撤销、错 basis role/内容 Digest、binding 或 runtime 依赖、lineage/scope
漂移及原无权限标志。
核引用、路径、`git diff --check`。两位独立 reviewer 审精确候选。适用输入漂移、
证据不足或 P1/P2 未闭时停止受影响验收，保留差异。回滚用新提交。原工作和
案例状态按原表，偏差和余项随验收记录。

首审补核 Profile 的 PortRevision 复合身份和各原命名空间，封闭 scope
字段，并让此结构化入口依据真实类型识别依赖。修订白名单纳入共享 Provider
载体校验，原有入口的子串检查仍适用。
复审补同一个精确 PortRevision 可由不同 Profile 共享，但对应 Digest 必须一致。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件通过 142/142，含 13 项
定向回归。核九路径、五链接、七个既有工作及 `git diff --check`。

两路复审 P1/P2/P3 均为 0/0/0。校验拒绝外部 namespace owner、
scope 中后继引用、错 PortRevision/Profile 身份和相同 PortRevision 的
冲突 Digest。合法标识可经结构化入口往返。无 P3 或实施偏差。原 C3 父与
案例保 `open` / `not_executed`。正式发行、真实原源与实际消费仍待验。
