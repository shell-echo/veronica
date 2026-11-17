# CT318 验证与独立审查

当前为 `accepted`；[计划](../CT318_R36_SCENARIO_WINDOW.md)与
[语义映射](R36_SCENARIO_WINDOW.md)记录有限范围，不缩减全域 C2/C3。

## 作者检查

当前目录28项新标准库合成测试通过：四种新使用、五种历史/在途阶段，窗口内/外/
端点/零宽、required/optional/缺输入、每维 design/use/time 精确绑定、已知冲突不被
未知掩盖、调用 CT317 whole-content/key/claim 拒绝、重放不刷新、不可变及严格类型。
固定 abc/hello 摘要与10/20窗口及9/10/15/20/21坐标预期独立于生产方法。
五文件 no-Git 导出同一新 suite 28项通过；9路径/10本地链接目标、白名单、
UTF8LF/AST/Git 检查通过。当前测试的工具运行输出已保留在会话，无 Git 运行收据
保存在本片私有证据目录；没有把摘要伪作独立重现。

原 CT317 strict accepted 全 r36/60 ADR 与独立 tuple、未变原29项证据继续有效，
不因新分支重复检查。host Python3.9.6 只执行 repository 标准库合成结构模型，
不是 CT01 或真实运行准入；无安装/下载/第三方执行。未迁旧 r34 codec 或工具。

## 独立双审

两名未参与设计实现者先从完整 member10:25–99/S8–20 与同包有效 BP05-001-R2
独立推正常/边界/失败，再审精确实质 candidate 的九文件及实际 CT317 调用。
语义/边界两路 blocker/major/minor 与 P1/P2/P3 均0/0/0，无必要 finding 或修正。

请求配置 default/gpt-6-astra/high/fork_turns=none；两人均只读静态审查，无写入、
联网、改 refs、运行作者代码或再委派。均直接读取作者 VALIDATION 与 TEST_NO_GIT
收据，28项通过仍是作者证据，不能称独立重现；未重新认证原 accepted 包或原29项。
独立后端运行元数据不可见，不能以请求值证明实际型号。最终登记仅 Markdown
同步已返回结论，代码/断言未变，作者定向检查并复用已覆盖实质的测试和双审。

## 交付边界

只实现声明 window/time/use 子关系；所有成功结果仍 unresolved，七项准入 false。
native window/profile 从 bytes 提取、profile 权威、真实 governed time/freshness、
合法读/原 current/actual consumer/注册事务及完整 C2/C3 未闭。没有 S1–S20 或49
架构 case 执行、平台 Gate 或 Application 成熟度提升。accepted 只指该有限交付。
本片暂无交付后返修；正常收尾只清自有可再生无用途产物，保必要证据。
