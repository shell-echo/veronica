# `shared_store_r36` — 共享受控 SQLite 事务与规范 JSON/摘要层

本目录承载 CT578（阶段 C / C4 结构收债）抽取的全仓共享底层存储基础设施，用于消除多个 `r36` SQLite 本地存储实现中重复拷贝的事务、隔离、耐久、容错回滚与标准三表初始化/加载代码（对应独立审查结构债 `F-12`）。

## 模块职责

- `sqlite_tx.py`：
  - `canonical_json(value)` / `sha256_digest(data)`：确定性 ASCII JSON 序列化与 `sha256:<hex>` 摘要；
  - `open_uri_transaction(...)`：URI 模式 SQLite 连接封装，强制 `isolation_level=None`、`PRAGMA read_uncommitted == (0,)`、写事务 `BEGIN IMMEDIATE`、耐久日志模式（`delete`/`truncate`/`persist`/`wal`）与 `synchronous IN (2, 3)` 核验、异常容错 `ROLLBACK` 及连接关闭；
  - `existing_conn_transaction(...)`：面向调用方传入的已有连接（如 `ContentSafetyStore`、`ArtifactResultStore`）的事务封装；
  - `init_event_outbox_tables(...)` / `load_event_outbox_rows(...)`：标准 `main.binding` / `main.events` / `main.outbox` 三表创建与完整性预检。
- `test_sqlite_tx.py`：覆盖 CPython 3.9 与 3.13 的共享层直接单测。
- `test_c4_selection_integrity.py`：CT579 机器自检套件，双向核验 110 个旧候选目录、27 个 `source_inputs/` 分层清单、跨包依赖隔离与 18 个规范 `*_r36` 包的双版本 Python 语法基线。

## 边界说明

- 本模块仅提供通用底层 SQLite 事务与规范编码工具，不定义任何领域语义、错误码契约或平台 Gate 结论；具体错误码仍由各调用方存储模块按自身契约显式传入并保持不变。
