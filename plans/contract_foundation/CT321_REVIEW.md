# CT321 审查结果与边界

有限注册/恢复关系交付accepted。精确修正candidate的语义/边界双独立审查各
blocker/major/minor及P1/P2/P3=0/0/0，首轮同一P2已关闭，无新增finding。两人均
未参与设计实现，从完整accepted r36 member10:25–48/89–99/S1–7、member01:35/39/
93–122及有效BP05-001-R2先推正常/边界/失败，再审10路径及实际native调用链。
主会话唯一writer。暂无首次用户交付后的返修轮次；本次为交付前独立复核修正。

首轮双审同报持久预算P2：非STRICT SQLite可把TEXT放入BLOB列，length(TEXT)在
NUL处提前结束，metadata checkpoint/INTEGER等列也未完整受检。新增反例确实复现；
复现suite的10 failures与1项ordinal更新唯一约束测试设置错误分开保留，后者已限定
ordinal=0，没有放宽成功/拒绝断言。修正全部实际读取字段先验storage class，TEXT/
BLOB按CAST AS BLOB字节限额，INTEGER精确类型/非负界，所有检查先于取回持久值。
200字符text给800 UTF8 bytes，新增Unicode正例保持边界。两位原审查者增量复核关闭P2。

修正current及38文件noGit各22项通过，10路径/6链接目标、UTF8LF/AST/白名单/Git、
完整工具与accepted输入pre/post通过。原19项证据只保原candidate范围；最终22项替代
受影响内容，未变旧suite按原scope复用。两人直接读作者收据，仅静态审查，未执行
作者/supplier代码、独立重跑、写文件、联网、改refs或再委派。显式请求default/
gpt-6-astra/high/fork_turns=none；独立后端运行型号metadata不可见，请求不能证明型号。
最终六Markdown仅登记返回结论，代码/断言不变，不循环suite或review-of-review。

七表同事务绑定完整native内容/永久claim/独立request/publication unsent/expected-audit
pending，历史retry不刷新权限，双版本不造current/head。recovery必须独立checkpoint，
空库不能满足非空checkpoint。真实authority、唯一实际writer、checkpoint真实性/外部
锚定、防全库与锚点一起回滚、合法读取及物理持久性未证明；所有准入flags仍false。
普通Handling/finalOAD/A-B/disclosure、原current/actualconsumer及完整C2/C3继续；不算
S1–20真实执行，不写AuditRecord、不外发，不开安装执行，人工最终合并。
