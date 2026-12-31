<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 极简自定义应用模板

这是一个独立、可直接复制使用的 Vite 8 + React 19 + TypeScript 单页应用（SPA）起步模板，直接基于 Veronica BFF（Backend-for-Frontend）的 HTTP 与 SSE 协议构建。

当您希望在完整 Studio 工作台之外构建定制前端界面，同时完整保留 Veronica 安全边界（服务端 Sig v2 签名、`HttpOnly` 会话 Cookie、CSRF 校验与运行时配置发现）时，可直接从此模板起步。

## 快速开始

1. 将本目录复制到您的独立项目工作区：
   ```bash
   cp -r apps/web/templates/minimal-app my-veronica-app
   cd my-veronica-app
   ```
2. 使用 Node.js 26 与 pnpm 12 安装依赖：
   ```bash
   pnpm install
   ```
3. 启动 Veronica 后端与独立 BFF（例如监听在 `http://127.0.0.1:3000`），再启动 Vite 开发服务器：
   ```bash
   VERONICA_BFF_URL=http://127.0.0.1:3000 pnpm dev
   ```
4. 运行 TypeScript 严格类型检查并构建生产静态产物：
   ```bash
   pnpm typecheck
   pnpm build
   ```
   将构建生成的 `dist/` 目录挂载到 Veronica 独立 BFF（`studioDir`）或同源反向代理后，由同源路径转发 `/api/*` 与 `/healthz`。

## 复用的 BFF 协议端点

所有浏览器请求均通过同源 BFF 发起（`credentials: 'same-origin'`），服务端签名密钥（`X-Veronica-Sig-Version: 2`）绝不暴露给浏览器代码。

| 端点 | 方法 | 用途 |
| :--- | :--- | :--- |
| `/api/config` | `GET` | 读取非敏感运行时配置（`tenantConsoleUrl`、`controlPlaneUrl`、`platformApiEnabled`、`isolatedPreviewOrigin`） |
| `/api/auth/session` | `GET` | 查询登录状态、当前认证提供方/本地角色、`csrfToken` 与 BFF 健康状态 |
| `/api/auth/login` | `POST` | 本地开发模式角色登录（OIDC 模式跳转 `/api/auth/oidc/start`） |
| `/api/auth/logout` | `POST` | 吊销当前 BFF 会话（需携带 `X-Studio-Csrf-Token`） |
| `/api/tenant/agent/grants` | `GET` | 获取当前租户可用预算授权（`grant_id`） |
| `/api/tenant/agent/sessions` | `GET`、`POST` | 列出或创建受治理 Agent 会话（`POST` 需携带 `X-Studio-Csrf-Token`） |
| `/api/stream/agent/sessions/:sid/turns/stream` | `POST` | 流式消费 SSE 对话事件（`turn_start`、`text_delta`、`error`），支持 `AbortController` 协作取消 |

> **开发代理说明**：`vite.config.ts` 在将 `/api` 代理至 `VERONICA_BFF_URL` 时显式设置 `changeOrigin: false`，使上游收到的 `Host` 与浏览器 `Origin` 保持一致，从而在不弱化安全校验的前提下通过 BFF 的 `verifySameOrigin` 保护。

## 内置结构化 UI 稳定性基线

本模板内置遵循 [Web 应用开发指南](../../../../docs/WEB_DEVELOPER_GUIDE.zh-CN.md) 的布局稳定约束：

- **挂载前同步解析主题与语言**：`index.html` 在 React 挂载前同步写入主题（`light`/`dark`）与语言（`en`/`zh-CN`），消除冷启动闪烁与文本宽度回流。
- **固定滚动槽位预留**：`.scroll-viewport`（`scrollbar-gutter: stable`）与居中对话流 `.scroll-viewport-symmetric`（`scrollbar-gutter: stable both-edges`）防止溢出切换引起水平位移。
- **受约束网格与等宽数字**：采用 `minmax(0, ...)` 轨道、`min-w-0` + `overflow: hidden` 容器、`tabular-nums` 实时计数、显式 `loading | error | ready` 状态及窄属性过渡（禁用 `transition-all`）。

## 目录结构

- `index.html` — 含挂载前同步主题与语言初始化脚本的 HTML 入口
- `vite.config.ts` — 基于 Vite 8 原生 Oxc JSX 与同源 BFF 开发代理的配置
- `tsconfig.json` — 严格 TypeScript 配置（`noEmit: true`、`moduleResolution: "bundler"`）
- `src/veronicaClient.ts` — 零框架依赖的 Web Fetch 与增量 SSE BFF 客户端
- `src/App.tsx` — 极简双语会话与流式对话界面
- `src/styles.css` — 明暗 OKLCH 语义色板与布局稳定性样式
- `src/main.tsx` — React 19 挂载入口

## 相关文档

- [Web 应用开发指南](../../../../docs/WEB_DEVELOPER_GUIDE.zh-CN.md)（[English](../../../../docs/WEB_DEVELOPER_GUIDE.md)）
- [扩展 SDK 开发指南](../../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md)（[English](../../../../docs/EXTENSION_SDK_GUIDE.md)）
- [统一双模式浏览器与本地浏览器连接器架构](../../../../docs/BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md)（[English](../../../../docs/BROWSER_CONNECTOR_ARCHITECTURE.md)）
