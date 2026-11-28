# r36 bp01 required execution-state cases limited C3 reference model

本页记录 CT404 对 bp01 **Required execution-state cases 45 组 150 父**（15×(1 正例+8 负例)+15 special=150）
的 limited C3 reference model：
每个 case 有 exact case id、expected outcome（pass/reject/unresolved）与 observed outcome；outcome 不
匹配拒绝；case 不构成 authority/maturity；unresolved 不得当作 pass。不覆盖 150 父全部要求，也不声明
真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（150 父逐项）

0 encoded / 150 partial / 0 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0808 | BR36-P-0808 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0809 | BR36-P-0809 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0810 | BR36-P-0810 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0811 | BR36-P-0811 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0812 | BR36-P-0812 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0813 | BR36-P-0813 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0814 | BR36-P-0814 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0815 | BR36-P-0815 | Required execution-state cases / WorkOrder.create case requirement | partial | generic precondition only |
| O-01-0816 | BR36-P-0816 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0817 | BR36-P-0817 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0818 | BR36-P-0818 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0819 | BR36-P-0819 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0820 | BR36-P-0820 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0821 | BR36-P-0821 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0822 | BR36-P-0822 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0823 | BR36-P-0823 | Required execution-state cases / WorkOrder.request-cancel case requirement | partial | generic precondition only |
| O-01-0824 | BR36-P-0824 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0825 | BR36-P-0825 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0826 | BR36-P-0826 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0827 | BR36-P-0827 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0828 | BR36-P-0828 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0829 | BR36-P-0829 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0830 | BR36-P-0830 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0831 | BR36-P-0831 | Required execution-state cases / WorkOrder.begin-termination case requirement | partial | generic precondition only |
| O-01-0832 | BR36-P-0832 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0833 | BR36-P-0833 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0834 | BR36-P-0834 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0835 | BR36-P-0835 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0836 | BR36-P-0836 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0837 | BR36-P-0837 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0838 | BR36-P-0838 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0839 | BR36-P-0839 | Required execution-state cases / WorkOrder.record-convergence case requirement | partial | generic precondition only |
| O-01-0840 | BR36-P-0840 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0841 | BR36-P-0841 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0842 | BR36-P-0842 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0843 | BR36-P-0843 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0844 | BR36-P-0844 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0845 | BR36-P-0845 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0846 | BR36-P-0846 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0847 | BR36-P-0847 | Required execution-state cases / WorkOrder.close case requirement | partial | generic precondition only |
| O-01-0848 | BR36-P-0848 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0849 | BR36-P-0849 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0850 | BR36-P-0850 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0851 | BR36-P-0851 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0852 | BR36-P-0852 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0853 | BR36-P-0853 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0854 | BR36-P-0854 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0855 | BR36-P-0855 | Required execution-state cases / AgentRun.create-root case requirement | partial | generic precondition only |
| O-01-0864 | BR36-P-0864 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0865 | BR36-P-0865 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0866 | BR36-P-0866 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0867 | BR36-P-0867 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0868 | BR36-P-0868 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0869 | BR36-P-0869 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0870 | BR36-P-0870 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0871 | BR36-P-0871 | Required execution-state cases / AgentRun.activate case requirement | partial | generic precondition only |
| O-01-0872 | BR36-P-0872 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0873 | BR36-P-0873 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0874 | BR36-P-0874 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0875 | BR36-P-0875 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0876 | BR36-P-0876 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0877 | BR36-P-0877 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0878 | BR36-P-0878 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0879 | BR36-P-0879 | Required execution-state cases / AgentRun.await case requirement | partial | generic precondition only |
| O-01-0880 | BR36-P-0880 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0881 | BR36-P-0881 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0882 | BR36-P-0882 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0883 | BR36-P-0883 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0884 | BR36-P-0884 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0885 | BR36-P-0885 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0886 | BR36-P-0886 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0887 | BR36-P-0887 | Required execution-state cases / AgentRun.continue-wait case requirement | partial | generic precondition only |
| O-01-0888 | BR36-P-0888 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0889 | BR36-P-0889 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0890 | BR36-P-0890 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0891 | BR36-P-0891 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0892 | BR36-P-0892 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0893 | BR36-P-0893 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0894 | BR36-P-0894 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0895 | BR36-P-0895 | Required execution-state cases / AgentRun.record-progress case requirement | partial | generic precondition only |
| O-01-0904 | BR36-P-0904 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0905 | BR36-P-0905 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0906 | BR36-P-0906 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0907 | BR36-P-0907 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0908 | BR36-P-0908 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0909 | BR36-P-0909 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0910 | BR36-P-0910 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0911 | BR36-P-0911 | Required execution-state cases / AgentRun.request-suspend case requirement | partial | generic precondition only |
| O-01-0912 | BR36-P-0912 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0913 | BR36-P-0913 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0914 | BR36-P-0914 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0915 | BR36-P-0915 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0916 | BR36-P-0916 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0917 | BR36-P-0917 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0918 | BR36-P-0918 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0919 | BR36-P-0919 | Required execution-state cases / AgentRun.confirm-suspend case requirement | partial | generic precondition only |
| O-01-0928 | BR36-P-0928 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0929 | BR36-P-0929 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0930 | BR36-P-0930 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0931 | BR36-P-0931 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0932 | BR36-P-0932 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0933 | BR36-P-0933 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0934 | BR36-P-0934 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0935 | BR36-P-0935 | Required execution-state cases / AgentRun.request-stop case requirement | partial | generic precondition only |
| O-01-0936 | BR36-P-0936 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0937 | BR36-P-0937 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0938 | BR36-P-0938 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0939 | BR36-P-0939 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0940 | BR36-P-0940 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0941 | BR36-P-0941 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0942 | BR36-P-0942 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0943 | BR36-P-0943 | Required execution-state cases / AgentRun.record-drain case requirement | partial | generic precondition only |
| O-01-0944 | BR36-P-0944 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0945 | BR36-P-0945 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0946 | BR36-P-0946 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0947 | BR36-P-0947 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0948 | BR36-P-0948 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0949 | BR36-P-0949 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0950 | BR36-P-0950 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0951 | BR36-P-0951 | Required execution-state cases / AgentRun.close case requirement | partial | generic precondition only |
| O-01-0952 | BR36-P-0952 | Required execution-state cases / WorkOrder.create | partial | generic precondition only |
| O-01-0953 | BR36-P-0953 | Required execution-state cases / WorkOrder.request-cancel | partial | generic precondition only |
| O-01-0954 | BR36-P-0954 | Required execution-state cases / WorkOrder.begin-termination | partial | generic precondition only |
| O-01-0955 | BR36-P-0955 | Required execution-state cases / WorkOrder.record-convergence | partial | generic precondition only |
| O-01-0956 | BR36-P-0956 | Required execution-state cases / WorkOrder.close | partial | generic precondition only |
| O-01-0957 | BR36-P-0957 | Required execution-state cases / AgentRun.create-root | partial | generic precondition only |
| O-01-0959 | BR36-P-0959 | Required execution-state cases / AgentRun.activate | partial | generic precondition only |
| O-01-0960 | BR36-P-0960 | Required execution-state cases / AgentRun.await | partial | generic precondition only |
| O-01-0961 | BR36-P-0961 | Required execution-state cases / AgentRun.continue-wait | partial | generic precondition only |
| O-01-0962 | BR36-P-0962 | Required execution-state cases / AgentRun.record-progress | partial | generic precondition only |
| O-01-0964 | BR36-P-0964 | Required execution-state cases / AgentRun.request-suspend | partial | generic precondition only |
| O-01-0965 | BR36-P-0965 | Required execution-state cases / AgentRun.confirm-suspend | partial | generic precondition only |
| O-01-0967 | BR36-P-0967 | Required execution-state cases / AgentRun.request-stop | partial | generic precondition only |
| O-01-0968 | BR36-P-0968 | Required execution-state cases / AgentRun.record-drain | partial | generic precondition only |
| O-01-0969 | BR36-P-0969 | Required execution-state cases / AgentRun.close | partial | generic precondition only |
| O-01-0970 | BR36-P-0970 | Required execution-state cases / one admitted creation/one root case requirement | partial | generic precondition only |
| O-01-0971 | BR36-P-0971 | Required execution-state cases / atomic missing member case requirement | partial | generic precondition only |
| O-01-0972 | BR36-P-0972 | Required execution-state cases / A/B/C separation case requirement | partial | generic precondition only |
| O-01-0973 | BR36-P-0973 | Required execution-state cases / direct-child Handoff relatives case requirement | partial | generic precondition only |
| O-01-0974 | BR36-P-0974 | Required execution-state cases / nonexpanding spawn case requirement | partial | generic precondition only |
| O-01-0975 | BR36-P-0975 | Required execution-state cases / ancestor cancel before descendant dispatch case requirement | partial | generic precondition only |
| O-01-0976 | BR36-P-0976 | Required execution-state cases / independent failure vs inherited cancellation case requirement | partial | generic precondition only |
| O-01-0977 | BR36-P-0977 | Required execution-state cases / unfenced suspend case requirement | partial | generic precondition only |
| O-01-0978 | BR36-P-0978 | Required execution-state cases / resume twice before/after crash claim case requirement | partial | generic precondition only |
| O-01-0979 | BR36-P-0979 | Required execution-state cases / unknown migration/effect recovery case requirement | partial | generic precondition only |
| O-01-0980 | BR36-P-0980 | Required execution-state cases / root/WO close races case requirement | partial | generic precondition only |
| O-01-0981 | BR36-P-0981 | Required execution-state cases / optional vs required result case requirement | partial | generic precondition only |
| O-01-0982 | BR36-P-0982 | Required execution-state cases / cleanup uncertainty case requirement | partial | generic precondition only |
| O-01-0983 | BR36-P-0983 | Required execution-state cases / late usage without execution reopen case requirement | partial | generic precondition only |
| O-01-0984 | BR36-P-0984 | Required execution-state cases / late callback/client nonauthority case requirement | partial | generic precondition only |

## What the model checks (all shallow/partial)

- case：case id/expected/observed 存在且 outcome 匹配。
- no_authority：case 不构成 authority/maturity。
- unresolved_not_pass：unresolved 不得当 pass。

未编码：每个 case 的具体 fixture/输入/预期副作用、case 与 WorkOrder/AgentRun 状态的绑定、case
执行的 harness 与证据、失败收敛的完整判定。

## Tests

test_bp01_cases.py 3 个测试：outcome（含 duplicate/blank）、no authority、unresolved。
运行 python3 spec/contract/reference_models/bp01_cases_v1/test_bp01_cases.py → PASS 3 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；case id/outcome 是 fixture premise。
- 8,600 父 C3 全域 all open；150 父（0 encoded/150 partial）有本片子覆盖；本片未关闭任何父；其中
  5,655 父尚无 matrix 入口（bp01 余 390）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
