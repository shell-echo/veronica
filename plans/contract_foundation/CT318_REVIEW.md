# CT318 验证与独立审查

当前为 `in_progress`；[计划](../CT318_R36_SCENARIO_WINDOW.md)与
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

待两名未参与设计实现者先按原规范独立推正常/边界/失败，再审精确 candidate。
分别负责语义和边界；default/gpt-6-astra/high/fork_turns=none，只读、不写、不
联网/改 refs/执行作者代码/再委派。显式请求不证明后端实际型号，独立运行元数据
不可见时如实保留该限制。不能将作者运行证据称为审查者独立重现。

## 交付边界

只实现声明 window/time/use 子关系；所有成功结果仍 unresolved，七项准入 false。
native window/profile 从 bytes 提取、profile 权威、真实 governed time/freshness、
合法读/原 current/actual consumer/注册事务及完整 C2/C3 未闭。没有 S1–S20 或49
架构 case 执行、平台 Gate 或 Application 成熟度提升。独立审查完成前不声称 accepted。
本片暂无交付后返修；正常收尾只清自有可再生无用途产物，保必要证据。
