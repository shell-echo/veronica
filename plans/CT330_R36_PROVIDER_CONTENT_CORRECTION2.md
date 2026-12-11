# CT330 correction2：配置 role issuer 固定

`accepted / r36-provider-content-correction2`。

前 correction `885006c60b9739db55796eed97b36d8e440fcad2` 保持 immutable rejected；其
role issuer 仍只做非空检查。此 successor 要求两种 ProviderConfigurationRevision role
的 issuer 精确等于 Provider Lifecycle Authority，并补 foreign issuer 反例。边界复核又
发现 role 的 refs 仍可带未知 kind 或重复同一 exact ref；本 successor 同时把 basis/runtime
的 role kind closure、role identity 的 Provider Lifecycle Authority owner 与 exact-ref
uniqueness 固定，并补未知/重复/foreign-identity 反例；其它已闭合 payload 与 future
边界保持。

Scope：仅修改本片 Provider content candidate、对应测试、计划索引与 STATUS；不发行
source/current、真实 issuer authentication、合法读取、activation/dispatch 或 C2/C3
完成结论。

验证：Provider 定向 unittest、`run.py`、`py_compile`、`git diff --check`；修正后由未
参与实现的边界复核确认 foreign issuer、foreign role identity、unknown role kind 与
duplicate exact ref 均 fail closed。停止条件是 role issuer/identity owner、role kind
closure 或 exact-ref uniqueness 仍可绕过；命中则保留
immutable rejected candidate 并停止下游声明。

此外，前 correction 中误缩进、未被 unittest discovery 收集的 binding payload 与
runtime role 负例已恢复为 class-level tests，避免验证覆盖被静默削弱。
