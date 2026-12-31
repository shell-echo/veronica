<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# 官方可选插件包目录（`apps/web/plugins/packs/`）

本目录用于注册独立于 `corePlugins`（`apps/web/studio.config.ts`）之外的**官方可选垂直插件包**，确保上游默认构建严格保持领域无关，同时允许运维与团队在构建期按需启用官方垂直能力。

## 插件包选择与生效机制（`CAP-01`）

| 文件 | 职责 |
| :--- | :--- |
| [selection.ts](selection.ts) | 零 React/DOM 依赖的 `VITE_VERONICA_PLUGIN_PACKS`（兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）解析器（`OFFICIAL_PLUGIN_PACK_IDS`、`parseOfficialPluginPackSelection`、`resolveEnabledOfficialPluginPackIds`）。遇到未知或非法包名时严格 fail-closed 抛错（`studio-plugin-pack-unknown:<token>`）。 |
| [catalog.ts](catalog.ts) | 静态映射表（`OFFICIAL_PLUGIN_PACK_CATALOG`），将每个已声明的包 ID 绑定到对应的 `StudioPlugin` 模块（`resolveEnabledOfficialPluginPacks`）。 |

- **上游默认关闭**：当 `VITE_VERONICA_PLUGIN_PACKS`（以及兼容回退变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）未设置或为空时，不会向激活的 Studio 注册表打包任何可选插件包。
- **双层治理门禁**：构建期启用仅将插件包注册到 Studio 目录；运行期的界面可见性、技能暴露与执行权限仍严格受 `capabilityUiPolicy` 与 RBAC（`resolveAuthorizedStudioCapabilities`）双重门禁约束。

## 已提供的官方可选插件包

| 插件包 ID | 目录与文档 | 说明 |
| :--- | :--- | :--- |
| `wechat-article` | [apps/web/plugins/wechat/README.zh-CN.md](../wechat/README.zh-CN.md)（[English](../wechat/README.md)） | 受治理的微信公众号 SVG/HTML 排版与实时 CoW 预览工作室，基于 `CAP-01`（插件包与授权）、`CAP-02`（工作区宿主 SDK）、`CAP-04`（结构化流与 CoW 归约）与 `CAP-05`（无脚本安全预览与共享画布套件）构建 |
| `xiaohongshu-note` | [apps/web/plugins/xiaohongshu/README.zh-CN.md](../xiaohongshu/README.zh-CN.md)（[English](../xiaohongshu/README.md)） | 小红书 3:4 图文轮播笔记工作室，提供仿真手机 App 与 PC 网页实时预览、合规校验、无脚本 SVG 导出与本地二维码/ZIP 交接，基于 `CAP-01`（插件包与授权）、`CAP-02`（工作区宿主 SDK）、`CAP-04`（结构化流与 CoW 归约）、`CAP-05`（无脚本安全预览与共享画布套件）与 `CAP-14`（治理型 ZIP 与媒体交接）构建 |

构建期按需启用示例：

```bash
VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm build
```

## 新增官方可选插件包的准入要求

1. 将插件实现收口在 `apps/web/plugins/<pack>/` 目录内，直接消费既有 `CAP-01`–`CAP-14` 底座原语，不得重复实现流式解析、安全预览、权限判定或导出基础设施。
2. 在 [selection.ts](selection.ts) 的 `OFFICIAL_PLUGIN_PACK_IDS` 中声明新包 ID，并在 [catalog.ts](catalog.ts) 中建立静态映射。
3. 必须附带面向人类可读的 `apps/web/plugins/<pack>/README.md`（建议配双语 `README.zh-CN.md`），清晰说明包标识、启用方式、消费的 `CAP-*` 能力、目录结构、验证命令与诚实边界。[test_platform_foundation_sync.py](../../../../tests/integration/test_platform_foundation_sync.py) 会在 CI 中自动校验 `README.md` 存在性、标题章节结构、正文充实度、相对链接有效性及文档整洁规范；领域内容完备性（消费的 `CAP-*` 准确性、目录结构与验证命令）由代码审查把关。

## 相关文档

- [Veronica 平台扩展底座能力台账](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)（[English](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.md)）
- [扩展开发 SDK 指南](../../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md)（[English](../../../../docs/EXTENSION_SDK_GUIDE.md)）
- [下游 Web Studio 扩展区说明](../../extensions/README.md)
