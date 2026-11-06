# 有限 Repository 来源定位校验

[当前有限映射](../../plans/contract_foundation/BP00_MEMBER00_REANCHOR.md)只把
BP00 member00 原151来源单位定位到已选择r34同名成员，不迁移义务或验签。
入口只读固定两版member00、原bp00_sources.csv、CT215来源表及映射JSON；
无网络、动态原包helper、Git查询或写入，使用已有Python stdlib。

在仓库任意工作目录可用入口绝对路径；仓库根的命令为：

```sh
python3 -I -B tools/source_trace_probe/member00_map.py
python3 -I -B tools/source_trace_probe/test_member00_map.py
```

映射/来源/CT215链接漂移、漏项、重项、行界或身份选择错误会失败。
四个固定输入的字节pin和独立C1选择是Repository输入限制，不提供原始
publisher/current认证，不替代完整包接受协议。需要更新固定输入时另行
审查适用范围，不让请求JSON自行更换摘要或选择另一revision。

测试覆盖的是本只读校验器的真实正常/拒绝行为，不是领域Conformance、
真实producer/环境验证或密码/SDK测试。C2/C3和安装执行状态不由输出提升。
