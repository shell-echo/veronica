import { webSources, type Source } from './sources.ts';
import {
  normalizeClarificationPrompt,
  type NormalizedClarificationPrompt,
} from './clarification.ts';
import {
  projectTurnStructuredMessages,
  type StructuredStreamArtifact,
} from './structuredStream.ts';
import type { Locale } from '@/lib/i18n';

export interface WorkspaceToolCallRef {
  call_id?: string;
  name?: string;
  arguments_json?: string;
}

export interface WorkspaceSessionMessage {
  role: string;
  content: string;
  optimistic?: boolean;
  entry_id?: string;
  unexecutedCall?: boolean;
  proseBeforeCall?: string;
  parent_entry_id?: string | null;
  model?: string;
  tool_call_id?: string;
  tool_name?: string;
  tool_calls?: WorkspaceToolCallRef[];
}

export type ExecutionStepStatus = 'running' | 'success' | 'error';

export interface ExecutionStepItem {
  id: string;
  callId?: string;
  toolName: string;
  status: ExecutionStepStatus;
  argsPreview: string;
  summary: string;
  detailText?: string;
  narration?: string;
  rawPayload?: unknown;
  plan?: TurnPlanState;
  sources?: Source[];
}

export interface TurnPlanStep {
  id: string;
  title: string;
  status: 'pending' | 'in_progress' | 'done' | 'blocked' | 'skipped';
  note?: string;
  expected_deliverable?: string;
}

export interface TurnPlanRevision {
  revision: number;
  reason: string;
  updated_at?: number;
}

export interface TurnPlanState {
  goal?: string;
  steps: TurnPlanStep[];
  revision?: number;
  revision_reason?: string;
  revisions?: TurnPlanRevision[];
  updated_at?: number;
}

export type GroupedConversationItem =
  | {
      kind: 'user';
      idx: number;
      message: WorkspaceSessionMessage;
    }
  | {
      kind: 'assistant_turn';
      idx: number;
      lastIdx: number;
      steps: ExecutionStepItem[];
      plan: TurnPlanState | null;
      finalMessage: WorkspaceSessionMessage | null;
      projectedFinalProse?: string;
      projectedTurnArtifacts?: readonly StructuredStreamArtifact[];
      hasCrossSegmentStructuredFence?: boolean;
    };

function safeJsonParse(raw: string | undefined): Record<string, unknown> | null {
  if (!raw || typeof raw !== 'string') return null;
  const trimmed = raw.trim();
  if (!trimmed.startsWith('{') && !trimmed.startsWith('[')) return null;
  try {
    const parsed = JSON.parse(trimmed);
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

function clipText(text: string, max = 110): string {
  const single = text.replace(/\s+/g, ' ').trim();
  if (single.length <= max) return single;
  return `${single.slice(0, max - 1)}…`;
}

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function getToolDisplayName(toolName: string, locale: Locale): string {
  const isZh = locale === 'zh-CN';
  switch (toolName) {
    case 'spawn_subagent':
      return isZh ? '子代理审查' : 'Subagent review';
    case 'web_search':
      return isZh ? '搜索网页' : 'Search the web';
    case 'web_fetch':
      return isZh ? '阅读网页' : 'Read webpage';
    case 'sandbox_str_replace':
      return isZh ? '编辑文件' : 'Edit file';
    case 'sandbox_exec':
      return isZh ? '沙箱命令' : 'Sandbox Command';
    case 'sandbox_python':
      return isZh ? '运行 Python' : 'Run Python';
    case 'sandbox_write_file':
      return isZh ? '写入文件' : 'Write File';
    case 'sandbox_read_file':
      return isZh ? '读取文件' : 'Read File';
    case 'sandbox_list_files':
      return isZh ? '查看目录' : 'List Directory';
    case 'sandbox_glob':
      return isZh ? '查找文件' : 'Find Files';
    case 'sandbox_grep':
      return isZh ? '检索代码/文本' : 'Search Text';
    case 'sandbox_verify_artifact':
      return isZh ? '自检交付质量' : 'Verify Deliverable';
    case 'sandbox_ensure_capability':
      return isZh ? '挂载沙箱能力' : 'Attach Sandbox Capability';
    case 'sandbox_browser_open':
      return isZh ? '打开沙箱浏览器' : 'Open Sandbox Browser';
    case 'sandbox_browser_snapshot':
      return isZh ? '观察浏览器页面' : 'Inspect Browser Page';
    case 'sandbox_browser_action':
      return isZh ? '操作沙箱浏览器' : 'Interact with Browser';
    case 'sandbox_read_tool_result':
      return isZh ? '读取完整结果' : 'Read Full Output';
    case 'present_files':
      return isZh ? '发布交付文件' : 'Publish Files';
    case 'activate_skill':
      return isZh ? '加载技能规范' : 'Activate Skill';
    case 'artifact_lookup':
      return isZh ? '检索历史产物' : 'Lookup Artifact';
    case 'sandbox_view_image':
      return isZh ? '检查视觉截图' : 'Inspect Screenshot';
    case 'ask_clarification':
      return isZh ? '澄清任务需求' : 'Ask Clarification';
    case 'update_plan':
      return isZh ? '更新执行计划' : 'Update Plan';
    case 'sandbox_takeover':
      return isZh ? '人工接管远程控制' : 'Human Remote Takeover';
    case 'sandbox_web_preview_interact':
      return isZh ? '交互式网页预览操作' : 'Interactive Web Preview';
    case 'workspace_search_module':
      return isZh ? '工作区受控检索' : 'Governed Workspace Search';
    case 'json_policy_eval_module':
      return isZh ? '策略规则求值' : 'JSON Policy Evaluation';
    case 'tool_search':
      return isZh ? '检索外部扩展工具' : 'Search External Tools';
    case 'memory_search':
      return isZh ? '检索长期记忆' : 'Search Long-Term Memory';
    case 'memory_save':
      return isZh ? '保存长期记忆' : 'Save Long-Term Memory';
    case 'memory_delete':
      return isZh ? '删除长期记忆' : 'Delete Long-Term Memory';
    default:
      if (toolName.startsWith('mcp__')) {
        const rest = toolName.slice(5);
        const sep = rest.indexOf('__');
        if (sep > 0) {
          const srv = rest.slice(0, sep);
          const remote = rest.slice(sep + 2);
          return isZh ? `MCP (${srv}) · ${remote}` : `MCP (${srv}): ${remote}`;
        }
      }
      return toolName.replace(/^sandbox_/, '').replace(/_/g, ' ');
  }
}

export function getCapabilityDisplayName(cap: string, locale: Locale): string {
  const isZh = locale === 'zh-CN';
  switch (cap) {
    case 'browser':
      return isZh ? '浏览器 (browser)' : 'Browser';
    case 'desktop':
      return isZh ? '桌面 (desktop)' : 'Desktop';
    case 'coding':
      return isZh ? '编程容器 (coding)' : 'Coding';
    case 'office':
      return isZh ? '办公渲染 (office)' : 'Office Suite (office)';
    case 'full':
      return isZh ? '完整桌面 (full)' : 'Full Desktop (full)';
    case 'jupyter':
      return 'Jupyter';
    case 'vscode':
      return 'VS Code';
    default:
      return cap;
  }
}

export function runningStepIndex(steps: ExecutionStepItem[], name: string, callId: string) {
  return steps.findLastIndex(step => step.status === 'running' && step.toolName === name &&
    (!callId || step.callId === callId));
}

function safePreview(text: string): string {
  // Mirror the runner's telemetry redaction before clipping a persisted argument.
  return clipText(text.replace(/bearer\s+[\w.-]+|(?:sk|pk|sbx|ghp|xox[baprs])-[\w-]{8,}|(?:password|passwd|secret|token|api_key|apikey)\s*[=:]\s*[^\s'";,&]+/gi, '[REDACTED]'), 90);
}

export function summarizeToolArgsFromJson(toolName: string, argumentsJson: string | undefined, locale: Locale): string {
  const obj = safeJsonParse(argumentsJson);
  if (!obj) return '';
  if (toolName === 'spawn_subagent') {
    const mode = typeof obj.mode === 'string' && obj.mode.trim() ? `[${obj.mode.trim()}] ` : '';
    return typeof obj.task === 'string' ? safePreview(`${mode}${obj.task}`) : mode.trim();
  }
  if (toolName === 'tool_search') {
    const q = typeof obj.query === 'string' ? obj.query.trim() : '';
    const ns = typeof obj.namespace === 'string' && obj.namespace.trim() ? `[${obj.namespace.trim()}] ` : '';
    return safePreview(`${ns}${q}`);
  }
  if (toolName === 'memory_search') {
    return typeof obj.query === 'string' ? safePreview(obj.query) : '';
  }
  if (toolName === 'memory_save' || toolName === 'memory_delete') {
    const sc = typeof obj.scope === 'string' && obj.scope.trim() ? `[${obj.scope.trim()}] ` : '';
    const mk = typeof obj.memory_key === 'string' ? obj.memory_key.trim() : '';
    return safePreview(`${sc}${mk}`);
  }
  if (toolName === 'web_search') return typeof obj.query === 'string' ? safePreview(obj.query) : '';
  if (toolName === 'web_fetch') return '';
  if (toolName === 'sandbox_exec') {
    const cap = typeof obj.capability === 'string' && obj.capability.trim() && obj.capability.trim() !== 'coding'
      ? `[${obj.capability.trim()}] `
      : '';
    const cmd = typeof obj.command === 'string' ? obj.command.trim() : '';
    const first = cmd.split('\n').map((s) => s.trim()).find(Boolean) ?? '';
    return clipText(`${cap}${first}`, 90);
  }
  if (toolName === 'sandbox_python') {
    const cap = typeof obj.capability === 'string' && obj.capability.trim() && obj.capability.trim() !== 'coding'
      ? `[${obj.capability.trim()}] `
      : '';
    const code = typeof obj.code === 'string' ? obj.code.trim() : '';
    const lines = code.split('\n').map((s) => s.trim()).filter((s) => s && !s.startsWith('#'));
    const head = lines[0] ?? code.split('\n')[0]?.trim() ?? '';
    const lineCount = code ? code.split('\n').length : 0;
    const suffix = lineCount > 1 ? (locale === 'zh-CN' ? `（${lineCount} 行）` : ` (${lineCount} lines)`) : '';
    return head ? `${cap}${clipText(head, 68)}${suffix}` : `${cap}${suffix.trim()}`.trim();
  }
  if (toolName === 'sandbox_list_files' || toolName === 'sandbox_read_file' || toolName === 'sandbox_write_file' || toolName === 'sandbox_str_replace' || toolName === 'sandbox_verify_artifact') {
    return typeof obj.path === 'string' ? safePreview(obj.path) : '/mnt/user-data/workspace';
  }
  if (toolName === 'sandbox_glob') {
    return typeof obj.pattern === 'string' ? clipText(obj.pattern, 80) : '';
  }
  if (toolName === 'sandbox_grep') {
    return typeof obj.query === 'string' ? clipText(obj.query, 80) : '';
  }
  if (toolName === 'sandbox_ensure_capability') {
    const cap = typeof obj.capability === 'string' ? obj.capability.trim() : '';
    return cap ? getCapabilityDisplayName(cap, locale) : '';
  }
  if (toolName === 'sandbox_browser_open') {
    return typeof obj.url === 'string' ? clipText(obj.url, 90) : '';
  }
  if (toolName === 'sandbox_browser_snapshot') {
    const scope = typeof obj.scope === 'string' ? obj.scope : 'viewport';
    return locale === 'zh-CN' ? `页面快照 (${scope})` : `snapshot (${scope})`;
  }
  if (toolName === 'sandbox_browser_action') {
    const act = obj.action && typeof obj.action === 'object' ? (obj.action as Record<string, unknown>) : obj;
    const kind = typeof act.kind === 'string' ? act.kind : '';
    const ref = typeof act.ref === 'number' ? `#${act.ref}` : '';
    if (kind === 'type') {
      const len = typeof act.text === 'string' ? act.text.length : typeof act.text_length === 'number' ? act.text_length : 0;
      return locale === 'zh-CN' ? `输入文本 ${ref}（${len} 字符）` : `type ${ref} (${len} chars)`;
    }
    if (kind === 'click') return locale === 'zh-CN' ? `点击元素 ${ref}` : `click ${ref}`;
    if (kind === 'scroll') {
      const dir = act.direction === 'up' ? (locale === 'zh-CN' ? '向上' : 'up') : locale === 'zh-CN' ? '向下' : 'down';
      return locale === 'zh-CN' ? `${dir}滚动` : `scroll ${dir}`;
    }
    if (kind === 'press') return locale === 'zh-CN' ? `按键 ${String(act.key ?? '')}` : `press ${String(act.key ?? '')}`;
    if (kind === 'extract') return locale === 'zh-CN' ? '提取页面内容' : 'extract page text';
    if (kind === 'back') return locale === 'zh-CN' ? '返回上一页' : 'navigate back';
    if (kind === 'switch_tab') return locale === 'zh-CN' ? `切换标签 ${String(act.target_tab_id ?? '')}` : `switch tab ${String(act.target_tab_id ?? '')}`;
    return kind;
  }
  if (toolName === 'update_plan') {
    const goal = typeof obj.goal === 'string' ? obj.goal.trim() : '';
    const steps = Array.isArray(obj.steps) ? obj.steps : [];
    if (goal) return clipText(goal, 80);
    if (steps.length > 0) return locale === 'zh-CN' ? `${steps.length} 个步骤` : `${steps.length} steps`;
    return '';
  }
  if (toolName === 'ask_clarification') {
    const normalized = normalizeClarificationPrompt(obj, locale);
    if (normalized && normalized.questions.length > 0) {
      return normalized.questions.length === 1
        ? clipText(normalized.questions[0].prompt, 80)
        : locale === 'zh-CN'
          ? `${normalized.questions.length} 个决策问题`
          : `${normalized.questions.length} questions`;
    }
    return '';
  }
  const pairs: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    if (/secret|token|password|key|auth|cookie/i.test(k)) continue;
    if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') {
      pairs.push(`${k}: ${clipText(String(v), 36)}`);
    }
    if (pairs.length >= 2) break;
  }
  return pairs.join(' · ');
}

function looksLikeOfflineNetworkError(text: string): boolean {
  return /could not resolve host|could not contact dns|temporary failure in name resolution|errno -3|could not connect to server|network is unreachable|failed to establish a new connection/i.test(
    text,
  );
}

export function formatToolResultHuman(
  toolName: string,
  payload: unknown,
  locale: Locale,
): { status: 'success' | 'error'; summary: string; detailText?: string; sources?: Source[] } {
  const isZh = locale === 'zh-CN';
  const obj =
    payload && typeof payload === 'object' && !Array.isArray(payload)
      ? (payload as Record<string, unknown>)
      : typeof payload === 'string'
        ? safeJsonParse(payload)
        : null;

  if (toolName === 'spawn_subagent') {
    // Only the review and aggregate usage belong in the transcript.
    if (obj?.ok === false || obj?.error || obj?.timed_out === true || !obj) {
      return { status: 'error', summary: isZh ? '子代理未能完成审查' : 'Subagent review failed' };
    }
    if (obj.truncated) return { status: 'success', summary: isZh ? '结果已截断' : 'Result truncated' };
    if (obj.ok !== true || typeof obj.review !== 'string' || !obj.review.trim()) {
      return { status: 'error', summary: isZh ? '未收到审查内容' : 'Missing review' };
    }
    const tokens = (obj.usage as { total_tokens?: unknown } | null)?.total_tokens;
    const usage = typeof tokens === 'number' && Number.isSafeInteger(tokens) && tokens >= 0
      ? ` · ${tokens.toLocaleString(locale)} tokens` : '';
    return { status: 'success', summary: (isZh ? '审查完成' : 'Review complete') + usage, detailText: obj.review };
  }

  if (!obj) {
    const text = typeof payload === 'string' ? payload.trim() : '';
    return {
      status: 'success',
      summary: text ? clipText(text, 96) : isZh ? '执行完成' : 'Completed',
      detailText: text && text.length > 96 ? text : undefined,
    };
  }

  const ok = obj.ok !== false && !obj.error && obj.timed_out !== true;
  const status: 'success' | 'error' = ok ? 'success' : 'error';

  if (toolName === 'web_search' || toolName === 'web_fetch') {
    if (!ok) return { status, summary: typeof obj.error === 'string' ? clipText(obj.error) : isZh ? '请求失败' : 'Request failed' };
    const sources = webSources(obj);
    if (!sources.length && obj.truncated) return { status, summary: isZh ? '等待完整结果' : 'Waiting for full results' };
    return { status, sources, summary: isZh ? `共 ${sources.length} 条来源` : `Sources: ${sources.length}` };
  }

  if ((toolName === 'sandbox_exec' || toolName === 'sandbox_python') && obj.error === 'SOURCE_VERIFICATION_REQUIRED') {
    return {
      status: 'error',
      summary: isZh ? '数据源要求验证，已停止请求。可提供数据或允许更换来源。' : 'Source requires verification. Requests stopped. Provide data or allow a different source.',
    };
  }

  if (toolName === 'sandbox_exec') {
    const stdout = typeof obj.stdout === 'string' ? obj.stdout.trim() : '';
    const stderr = typeof obj.stderr === 'string' ? obj.stderr.trim() : '';
    const exitCode = typeof obj.exit_code === 'number' ? obj.exit_code : ok ? 0 : 1;
    const combined = [stdout, stderr].filter(Boolean).join('\n');
    const detailText = combined || undefined;

    if (!ok || looksLikeOfflineNetworkError(combined)) {
      if (looksLikeOfflineNetworkError(combined)) {
        return {
          status: 'error',
          summary: isZh ? '沙箱为离线隔离环境，无法直连外网' : 'Sandbox is air-gapped; outbound network unavailable',
          detailText,
        };
      }
      const errLine = (stderr || stdout || (typeof obj.error === 'string' ? obj.error : '')).split('\n').find(Boolean);
      return {
        status: 'error',
        summary: errLine
          ? clipText(errLine, 92)
          : isZh
            ? `命令退出（退出码 ${exitCode}）`
            : `Command exited with code ${exitCode}`,
        detailText,
      };
    }

    const lines = stdout ? stdout.split('\n').filter((l) => l.trim()) : [];
    if (lines.length === 0) {
      return {
        status: 'success',
        summary: isZh ? '执行成功（无标准输出）' : 'Succeeded (no output)',
        detailText,
      };
    }
    const preview = clipText(lines[0], 78);
    const more = lines.length > 1 ? (isZh ? `（共 ${lines.length} 行）` : ` (${lines.length} lines)`) : '';
    return {
      status: 'success',
      summary: `${preview}${more}`,
      detailText,
    };
  }

  if (toolName === 'sandbox_python') {
    const stdout = typeof obj.stdout === 'string' ? obj.stdout.trim() : '';
    const stderr = typeof obj.stderr === 'string' ? obj.stderr.trim() : '';
    const result = typeof obj.result === 'string' ? obj.result.trim() : '';
    const err = typeof obj.error === 'string' ? obj.error.trim() : '';
    const detailParts = [
      stdout,
      result && result !== stdout ? result : '',
      stderr ? `[stderr]\n${stderr}` : '',
      err ? `[error]\n${err}` : '',
    ].filter(Boolean);
    const detailText = detailParts.join('\n\n') || undefined;

    if (!ok) {
      if (obj.timed_out === true) {
        return {
          status: 'error',
          summary: isZh ? 'Python 执行超时' : 'Python execution timed out',
          detailText,
        };
      }
      const firstErr = (err || stderr || stdout).split('\n').filter(Boolean).pop();
      return {
        status: 'error',
        summary: firstErr ? clipText(firstErr, 92) : isZh ? 'Python 执行失败' : 'Python execution failed',
        detailText,
      };
    }

    const firstOut = (result || stdout).split('\n').find((l) => l.trim());
    return {
      status: 'success',
      summary: firstOut
        ? clipText(firstOut, 92)
        : isZh
          ? 'Python 代码执行完成'
          : 'Python script completed',
      detailText,
    };
  }

  if (toolName === 'sandbox_write_file' || toolName === 'sandbox_str_replace') {
    const path = typeof obj.path === 'string' ? obj.path : '';
    const size = typeof obj.size === 'number' ? obj.size : typeof obj.bytes_written === 'number' ? obj.bytes_written : null;
    if (!ok) {
      return {
        status: 'error',
        summary: typeof obj.error === 'string' ? clipText(obj.error, 92) : isZh ? '文件写入失败' : 'Failed to write file',
      };
    }
    const sizeLabel = size !== null ? `（${formatBytes(size)}）` : '';
    return {
      status: 'success',
      summary: isZh ? `已保存文件${sizeLabel}` : `Saved file${size !== null ? ` (${formatBytes(size)})` : ''}`,
      detailText: path || undefined,
    };
  }

  if (toolName === 'sandbox_read_file') {
    const size = typeof obj.size === 'number' ? obj.size : null;
    const content = typeof obj.content === 'string' ? obj.content : '';
    if (!ok) {
      return {
        status: 'error',
        summary: typeof obj.error === 'string' ? clipText(obj.error, 92) : isZh ? '文件读取失败' : 'Failed to read file',
      };
    }
    return {
      status: 'success',
      summary: isZh
        ? `已读取文件${size !== null ? `（${formatBytes(size)}）` : ''}`
        : `Read file${size !== null ? ` (${formatBytes(size)})` : ''}`,
      detailText: content ? content.slice(0, 4000) : undefined,
    };
  }

  if (toolName === 'sandbox_list_files') {
    const entries = Array.isArray(obj.entries) ? obj.entries : [];
    if (!ok) {
      return {
        status: 'error',
        summary: typeof obj.error === 'string' ? clipText(obj.error, 92) : isZh ? '目录查看失败' : 'Failed to list directory',
      };
    }
    if (entries.length === 0) {
      return {
        status: 'success',
        summary: isZh ? '目录为空' : 'Directory is empty',
      };
    }
    const names = entries
      .map((e) => (e && typeof e === 'object' ? String((e as Record<string, unknown>).name ?? '') : String(e)))
      .filter(Boolean);
    const preview = names.slice(0, 4).join(', ') + (names.length > 4 ? ` …` : '');
    return {
      status: 'success',
      summary: isZh ? `共 ${entries.length} 项：${clipText(preview, 72)}` : `${entries.length} items: ${clipText(preview, 72)}`,
      detailText: names.join('\n') || undefined,
    };
  }

  if (toolName === 'sandbox_browser_open' || toolName === 'sandbox_browser_snapshot' || toolName === 'sandbox_browser_action') {
    const title = typeof obj.title === 'string' ? obj.title.trim() : '';
    const url = typeof obj.url === 'string' ? obj.url.trim() : '';
    const excerpt =
      typeof obj.extracted_text === 'string' && obj.extracted_text.trim()
        ? obj.extracted_text.trim()
        : typeof obj.text_excerpt === 'string'
          ? obj.text_excerpt.trim()
          : typeof obj.visible_text === 'string'
            ? obj.visible_text.trim()
            : '';
    if (!ok) {
      const errCode = typeof obj.error === 'string' ? obj.error : '';
      if (errCode === 'CAPTCHA_REQUIRED' || errCode === 'AUTH_REQUIRED' || obj.human_takeover_required === true) {
        return {
          status: 'error',
          summary: isZh ? '检测到安全验证或登录限制，请点击「接管控制」人工完成' : 'Verification or login required — take over control to continue',
        };
      }
      return {
        status: 'error',
        summary: errCode ? clipText(errCode, 92) : isZh ? '浏览器操作失败' : 'Browser operation failed',
      };
    }
    const elemsCount = Array.isArray(obj.elements) ? obj.elements.length : 0;
    const countSuffix = elemsCount > 0 ? (isZh ? ` · ${elemsCount} 个交互元素` : ` · ${elemsCount} elements`) : '';
    return {
      status: 'success',
      summary: title
        ? `${clipText(title, 52)}${countSuffix}`
        : clipText(url || (isZh ? '页面已更新' : 'Page updated'), 76) + countSuffix,
      detailText: excerpt || undefined,
    };
  }

  if (toolName === 'sandbox_ensure_capability') {
    const cap = typeof obj.capability === 'string' ? obj.capability : '';
    const ensured = obj.ensured && typeof obj.ensured === 'object' ? (obj.ensured as Record<string, unknown>) : null;
    const reused = ensured?.reused === true;
    const capLabel = cap ? getCapabilityDisplayName(cap, locale) : isZh ? '沙箱能力' : 'Sandbox capability';
    if (!ok) {
      return {
        status: 'error',
        summary: typeof obj.error === 'string' ? clipText(obj.error, 92) : isZh ? `${capLabel} 挂载失败` : `Failed to attach ${capLabel}`,
      };
    }
    return {
      status: 'success',
      summary: isZh
        ? `${capLabel} ${reused ? '已就绪（复用现有槽位）' : '已挂载就绪'}`
        : `${capLabel} ${reused ? 'ready (reused)' : 'attached & ready'}`,
    };
  }

  if (toolName === 'update_plan') {
    const plan = obj.plan && typeof obj.plan === 'object' ? (obj.plan as Record<string, unknown>) : null;
    const steps = Array.isArray(plan?.steps) ? plan.steps : [];
    const done = steps.filter((s) => s && typeof s === 'object' && (s as Record<string, unknown>).status === 'done').length;
    const skipped = steps.filter((s) => s && typeof s === 'object' && (s as Record<string, unknown>).status === 'skipped').length;
    const rev = typeof plan?.revision === 'number' ? plan.revision : 1;
    const revReason = typeof plan?.revision_reason === 'string' ? plan.revision_reason.trim() : '';
    if (!ok) {
      return {
        status: 'error',
        summary: typeof obj.error === 'string' ? clipText(obj.error, 92) : isZh ? '计划更新失败' : 'Plan update failed',
      };
    }
    const activeTotal = Math.max(0, steps.length - skipped);
    const reasonSuffix = rev > 1 && revReason ? (isZh ? ` · 调整原因：${clipText(revReason, 64)}` : ` · Adapted: ${clipText(revReason, 64)}`) : '';
    return {
      status: 'success',
      summary: isZh
        ? `${rev > 1 ? `已动态调整计划 v${rev}` : '已更新执行计划'}（已完成 ${done}/${activeTotal || steps.length} 步）${reasonSuffix}`
        : `${rev > 1 ? `Adapted plan v${rev}` : 'Plan updated'} (${done}/${activeTotal || steps.length} done)${reasonSuffix}`,
      detailText: steps
        .map((s, i) => {
          const rec = s as Record<string, unknown>;
          return `${i + 1}. [${String(rec.status ?? 'pending')}] ${String(rec.title ?? '')}`;
        })
        .join('\n'),
    };
  }

  if (toolName === 'ask_clarification') {
    const normalized = normalizeClarificationPrompt(obj, locale);
    if (normalized && normalized.questions.length > 0) {
      const count = normalized.questions.length;
      const summary =
        count === 1
          ? isZh
            ? `等待确认：${clipText(normalized.questions[0].prompt, 64)}`
            : `Awaiting choice: ${clipText(normalized.questions[0].prompt, 64)}`
          : isZh
            ? `等待确认 ${count} 项任务决策`
            : `Awaiting ${count} task decisions`;
      const detailLines: string[] = [];
      for (const q of normalized.questions) {
        detailLines.push(q.prompt);
        for (const opt of q.options) {
          detailLines.push(opt.description ? `  - ${opt.label}: ${opt.description}` : `  - ${opt.label}`);
        }
      }
      return {
        status: 'success',
        summary,
        detailText: detailLines.join('\n') || undefined,
      };
    }
    return {
      status: 'success',
      summary: isZh ? '等待确认任务细节' : 'Waiting to confirm task details',
    };
  }

  if (!ok) {
    const errText = typeof obj.error === 'string' ? obj.error : isZh ? '工具调用失败' : 'Tool call failed';
    return {
      status: 'error',
      summary: clipText(errText, 96),
      detailText: JSON.stringify(obj, null, 2),
    };
  }

  const conciseFields: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    if (k === 'ok' || k === 'truncated') continue;
    if (typeof v === 'string' && v.trim()) {
      conciseFields.push(clipText(v, 70));
    } else if (typeof v === 'number' || typeof v === 'boolean') {
      conciseFields.push(`${k}: ${String(v)}`);
    }
    if (conciseFields.length >= 2) break;
  }
  return {
    status: 'success',
    summary: conciseFields.length > 0 ? conciseFields.join(' · ') : isZh ? '执行完成' : 'Completed',
    detailText: JSON.stringify(obj, null, 2),
  };
}

export type ClarificationPromptState = NormalizedClarificationPrompt;

export function extractClarificationFromSteps(
  steps: ExecutionStepItem[],
  locale: Locale = 'zh-CN',
): NormalizedClarificationPrompt | null {
  for (let i = steps.length - 1; i >= 0; i -= 1) {
    const step = steps[i];
    if (step.toolName !== 'ask_clarification' || step.status === 'error') continue;
    const raw = step.rawPayload;
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) continue;
    const normalized = normalizeClarificationPrompt(raw, locale, {
      requestId: step.callId ? `clar_${step.callId}` : undefined,
      source: 'tool',
    });
    if (normalized) return normalized;
  }
  return null;
}

export function extractPlanFromSteps(steps: ExecutionStepItem[]): TurnPlanState | null {
  for (let i = steps.length - 1; i >= 0; i -= 1) {
    const step = steps[i];
    if (step.toolName !== 'update_plan' || step.status === 'error') continue;
    const raw = step.rawPayload;
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) continue;
    const rec = raw as Record<string, unknown>;
    const planObj =
      rec.plan && typeof rec.plan === 'object' && !Array.isArray(rec.plan)
        ? (rec.plan as Record<string, unknown>)
        : Array.isArray(rec.steps)
          ? rec
          : null;
    if (!planObj || !Array.isArray(planObj.steps) || planObj.steps.length === 0) continue;
    const normalizedSteps: TurnPlanStep[] = [];
    for (let sIdx = 0; sIdx < planObj.steps.length; sIdx += 1) {
      const item = planObj.steps[sIdx];
      if (!item || typeof item !== 'object') continue;
      const sRec = item as Record<string, unknown>;
      const title = typeof sRec.title === 'string' ? sRec.title.trim() : '';
      if (!title) continue;
      const st = String(sRec.status ?? 'pending').toLowerCase();
      const status: TurnPlanStep['status'] =
        st === 'done' || st === 'in_progress' || st === 'blocked' || st === 'skipped' ? st : 'pending';
      normalizedSteps.push({
        id: typeof sRec.id === 'string' && sRec.id ? sRec.id : `s${sIdx + 1}`,
        title,
        status,
        expected_deliverable: typeof sRec.expected_deliverable === 'string' ? sRec.expected_deliverable : undefined,
        note: typeof sRec.note === 'string' && sRec.note ? sRec.note : undefined,
      });
    }
    if (normalizedSteps.length > 0) {
      const revisions = Array.isArray(planObj.revisions)
        ? planObj.revisions
            .filter((r): r is Record<string, unknown> => Boolean(r && typeof r === 'object'))
            .map((r) => ({
              revision: typeof r.revision === 'number' ? r.revision : 1,
              reason: typeof r.reason === 'string' ? r.reason : '',
              updated_at: typeof r.updated_at === 'number' ? r.updated_at : undefined,
            }))
            .filter((r) => r.reason)
        : undefined;
      return {
        goal: typeof planObj.goal === 'string' && planObj.goal ? planObj.goal : undefined,
        steps: normalizedSteps,
        revision: typeof planObj.revision === 'number' ? planObj.revision : undefined,
        revision_reason:
          typeof planObj.revision_reason === 'string' && planObj.revision_reason
            ? planObj.revision_reason
            : undefined,
        revisions: revisions && revisions.length > 0 ? revisions : undefined,
        updated_at: typeof planObj.updated_at === 'number' ? planObj.updated_at : undefined,
      };
    }
  }
  return null;
}

/**
 * Group persisted session messages so intermediate assistant tool calls and their
 * corresponding `role: "tool"` outputs are folded into a single structured execution
 * trace attached to the assistant's response — never dumped as raw JSON chat bubbles.
 */
export function groupConversationMessages(
  messages: WorkspaceSessionMessage[],
  locale: Locale,
  options?: { structuredStreamLanguages?: ReadonlySet<string> },
): GroupedConversationItem[] {
  const consumedToolIndices = new Set<number>();
  const items: GroupedConversationItem[] = [];

  let i = 0;
  while (i < messages.length) {
    const m = messages[i];
    if (m.role === 'user') {
      items.push({ kind: 'user', idx: i, message: m });
      i += 1;
      continue;
    }

    if (m.role === 'tool') {
      if (consumedToolIndices.has(i)) {
        i += 1;
        continue;
      }
      // Orphan tool message (rare): still render cleanly as a collapsed step, never raw JSON bubble
      const toolName = m.tool_name || 'tool';
      const formatted = formatToolResultHuman(toolName, m.content, locale);
      const step: ExecutionStepItem = {
        id: `orphan-tool-${i}`,
        callId: m.tool_call_id,
        toolName,
        status: formatted.status,
        argsPreview: '',
        summary: formatted.summary,
        detailText: formatted.detailText,
        rawPayload: safeJsonParse(m.content) ?? m.content,
      };
      const prev = items[items.length - 1];
      if (prev && prev.kind === 'assistant_turn' && !prev.finalMessage) {
        prev.steps.push(step);
        prev.plan = extractPlanFromSteps(prev.steps);
        prev.lastIdx = i;
      } else {
        items.push({
          kind: 'assistant_turn',
          idx: i,
          lastIdx: i,
          steps: [step],
          plan: extractPlanFromSteps([step]),
          finalMessage: null,
        });
      }
      i += 1;
      continue;
    }

    // Assistant sequence (0+ intermediate tool-calling steps + optional final answer)
    const startIdx = i;
    let lastIdx = i;
    const steps: ExecutionStepItem[] = [];
    let finalMessage: WorkspaceSessionMessage | null = null;

    // Pre-scan assistant messages belonging to this turn so multi-step structured fences
    // maintain exact cross-tool-call continuity when projecting step narrations.
    const turnAssistantIndices: number[] = [];
    const turnAssistantTexts: string[] = [];
    {
      let scan = i;
      while (scan < messages.length && messages[scan].role !== 'user') {
        const mScan = messages[scan];
        if (mScan.role === 'assistant') {
          turnAssistantIndices.push(scan);
          turnAssistantTexts.push(mScan.content || '');
          const scanCalls = Array.isArray(mScan.tool_calls) ? mScan.tool_calls : [];
          if (scanCalls.length === 0) break;
        }
        scan += 1;
      }
    }
    const turnNarrationByMsgIdx = new Map<number, string>();
    let projectedTurnArtifacts: readonly StructuredStreamArtifact[] | undefined;
    let hasCrossSegmentStructuredFence = false;
    if (options?.structuredStreamLanguages && options.structuredStreamLanguages.size > 0 && turnAssistantTexts.length > 0) {
      const projected = projectTurnStructuredMessages(turnAssistantTexts, options.structuredStreamLanguages);
      turnAssistantIndices.forEach((msgIdx, segIdx) => {
        turnNarrationByMsgIdx.set(msgIdx, projected.proseBySegment[segIdx] ?? '');
      });
      if (projected.artifacts.length > 0) {
        projectedTurnArtifacts = projected.artifacts;
      }
      hasCrossSegmentStructuredFence = projected.hasCrossSegmentFence;
    }

    let finalMessageIdx = -1;

    while (i < messages.length && messages[i].role !== 'user') {
      const cur = messages[i];
      if (cur.role === 'tool') {
        consumedToolIndices.add(i);
        lastIdx = i;
        i += 1;
        continue;
      }
      if (cur.role === 'assistant') {
        const calls = Array.isArray(cur.tool_calls) ? cur.tool_calls : [];
        if (calls.length > 0) {
          const toolResultByCallId = new Map<string, WorkspaceSessionMessage>();
          for (let j = i + 1; j < messages.length && messages[j].role === 'tool'; j++) {
            const id = messages[j].tool_call_id;
            if (id) toolResultByCallId.set(id, messages[j]);
          }
          const projectedNarration = turnNarrationByMsgIdx.has(i)
            ? turnNarrationByMsgIdx.get(i)
            : (cur.content?.trim() || '');
          const narration = projectedNarration?.trim() || undefined;
          calls.forEach((tc, tcIdx) => {
            const toolName = tc.name || 'tool';
            const callId = tc.call_id;
            const resMsg = callId ? toolResultByCallId.get(callId) : undefined;
            const formatted = resMsg
              ? formatToolResultHuman(toolName, resMsg.content, locale)
              : {
                  status: 'error' as const,
                  summary: locale === 'zh-CN' ? '未收到执行结果' : 'No result received',
                };
            steps.push({
              id: callId || `step-${i}-${tcIdx}`,
              callId,
              toolName,
              status: formatted.status,
              argsPreview: summarizeToolArgsFromJson(toolName, tc.arguments_json, locale),
              summary: formatted.summary,
              detailText: formatted.detailText,
              sources: formatted.sources,
              narration: tcIdx === 0 ? narration : undefined,
              rawPayload: resMsg ? safeJsonParse(resMsg.content) ?? resMsg.content : undefined,
            });
          });
          lastIdx = i;
          i += 1;
          // Consume immediately following tool result messages for these calls
          while (i < messages.length && messages[i].role === 'tool') {
            consumedToolIndices.add(i);
            lastIdx = i;
            i += 1;
          }
          continue;
        }
        // Final assistant message (no tool calls)
        if ((cur.content || '').trim()) {
          finalMessage = cur;
          finalMessageIdx = i;
          lastIdx = i;
        }
        i += 1;
        break;
      }
      i += 1;
    }

    if (steps.length > 0 || finalMessage) {
      const projectedFinalProse =
        finalMessageIdx >= 0 && turnNarrationByMsgIdx.has(finalMessageIdx)
          ? turnNarrationByMsgIdx.get(finalMessageIdx)
          : undefined;
      items.push({
        kind: 'assistant_turn',
        idx: startIdx,
        lastIdx,
        steps,
        plan: extractPlanFromSteps(steps),
        finalMessage,
        ...(projectedFinalProse !== undefined ? { projectedFinalProse } : {}),
        ...(projectedTurnArtifacts ? { projectedTurnArtifacts } : {}),
        ...(hasCrossSegmentStructuredFence ? { hasCrossSegmentStructuredFence: true } : {}),
      });
    }
  }

  return items;
}

export function extractPersistedExecutionSteps(
  messages: WorkspaceSessionMessage[],
  locale: Locale,
): ExecutionStepItem[] {
  const grouped = groupConversationMessages(messages, locale);
  const all: ExecutionStepItem[] = [];
  for (const item of grouped) {
    if (item.kind === 'assistant_turn' && item.steps.length > 0) {
      all.push(...item.steps);
    }
  }
  return all;
}

// The runner emits plan_update directly after the matching tool_result.
// Pair it with the latest unpaired update_plan step in place (even when parallel tool calls exist).
export function attachPlan(steps: ExecutionStepItem[], plan: TurnPlanState, locale: Locale): ExecutionStepItem[] {
  const matchIdx = steps.findLastIndex(
    (step) => step.toolName === 'update_plan' && step.status === 'success' && !step.plan,
  );
  const base =
    matchIdx >= 0
      ? steps[matchIdx]
      : { id: `plan-${steps.length}`, toolName: 'update_plan', argsPreview: '' };
  const updated: ExecutionStepItem = {
    ...base,
    ...formatToolResultHuman('update_plan', { plan }, locale),
    plan,
  };
  if (matchIdx >= 0) {
    return steps.map((step, idx) => (idx === matchIdx ? updated : step));
  }
  return [...steps, updated];
}

function extractUrlHost(text: string): string | null {
  const m = text.match(/https?:\/\/([a-z0-9.-]+\.[a-z]{2,})(?::\d+)?/i);
  if (!m?.[1]) return null;
  return m[1].replace(/^www\./i, '');
}

function extractBasenameFromPath(rawPath: string): string {
  const clean = rawPath.trim().replace(/['"`]+$/g, '').replace(/^['"`]+/g, '');
  if (!clean) return '';
  const parts = clean.split('/').filter(Boolean);
  return parts[parts.length - 1] ?? clean;
}

function inferPythonPurpose(snippet: string, isZh: boolean): string | null {
  const low = snippet.toLowerCase();
  if (/openpyxl|xlsxwriter|\.xlsx\b|workbook\(/i.test(low)) {
    return isZh ? '生成 Excel 工作簿' : 'Generate Excel workbook';
  }
  if (/matplotlib|pyplot|plt\.|seaborn|savefig\(/i.test(low)) {
    return isZh ? '绘制数据可视化图表' : 'Render data chart';
  }
  if (/python-docx|from docx|document\(/i.test(low)) {
    return isZh ? '生成 Word 文档' : 'Generate Word document';
  }
  if (/python-pptx|from pptx|presentation\(/i.test(low)) {
    return isZh ? '生成演示文稿' : 'Generate presentation deck';
  }
  if (/reportlab|weasyprint|pypdf|\.pdf\b/i.test(low)) {
    return isZh ? '生成或解析 PDF 文档' : 'Generate or inspect PDF';
  }
  if (/<!doctype\s+html|<html\b|\.html\b/i.test(low)) {
    return isZh ? '构建交互式 HTML 页面' : 'Build HTML deliverable';
  }
  if (/urllib|requests\.|httpx|fetch|api\.github\.com|pypi\.org/i.test(low)) {
    const host = extractUrlHost(snippet);
    if (host) return isZh ? `抓取 ${host} 数据` : `Fetch ${host} data`;
    return isZh ? '抓取并解析网络数据' : 'Fetch & parse remote data';
  }
  if (/pandas|csv\.|statistics|json\.loads|dataframe/i.test(low)) {
    return isZh ? '处理与分析结构化数据' : 'Analyze structured data';
  }
  return null;
}

/**
 * Derive a concise, human-readable semantic title for a tool execution step instead of
 * repeating generic labels like "沙箱命令" across multi-step autonomous runs.
 */
export function getSemanticStepTitle(
  step: Pick<ExecutionStepItem, 'toolName' | 'argsPreview' | 'summary' | 'rawPayload'>,
  locale: Locale,
): string {
  const isZh = locale === 'zh-CN';
  const args = (step.argsPreview || '').trim();
  const payloadObj =
    step.rawPayload && typeof step.rawPayload === 'object' && !Array.isArray(step.rawPayload)
      ? (step.rawPayload as Record<string, unknown>)
      : null;

  if (step.toolName === 'sandbox_exec') {
    const cmd = args;
    if (!cmd) return getToolDisplayName(step.toolName, locale);
    const low = cmd.toLowerCase();

    // Package installation / venv setup
    if (/\b(?:pip3?|uv\s+pip)\s+install\b/i.test(cmd)) {
      const afterInstall = cmd.replace(/^.*?\binstall\b\s*/i, '');
      const installSegment = afterInstall.split(/(?:&&|\|\||[;|]|2?>)/)[0] ?? '';
      const rawTokens = installSegment.trim().split(/\s+/).filter(Boolean);
      const VALUE_FLAGS = new Set([
        '-r',
        '-c',
        '-i',
        '-f',
        '-t',
        '-e',
        '--requirement',
        '--constraint',
        '--index-url',
        '--extra-index-url',
        '--find-links',
        '--target',
        '--prefix',
        '--cache-dir',
        '--python',
      ]);
      const pkgs: string[] = [];
      for (let i = 0; i < rawTokens.length && pkgs.length < 3; i += 1) {
        const tok = rawTokens[i].replace(/^['"]|['"]$/g, '');
        if (!tok) continue;
        if (tok.startsWith('-')) {
          if (!tok.includes('=') && VALUE_FLAGS.has(tok.toLowerCase())) {
            i += 1;
          }
          continue;
        }
        if (tok.startsWith('/') || tok.startsWith('.')) continue;
        const cleanPkg = tok.replace(/\[.*$/, '').replace(/[<>=!~].*$/, '').replace(/[^a-z0-9._-]/gi, '');
        if (cleanPkg) pkgs.push(cleanPkg);
      }
      if (pkgs.length > 0) {
        return isZh ? `安装 Python 依赖（${pkgs.join(', ')}）` : `Install Python packages (${pkgs.join(', ')})`;
      }
      return isZh ? '安装 Python 依赖包' : 'Install Python dependencies';
    }
    if (/\bvenv\b/.test(low) && /python/.test(low)) {
      return isZh ? '准备独立 Python 环境' : 'Prepare Python virtual environment';
    }
    // Syntax / test verification
    if (/\bnode\s+--check\b/.test(low) || /\b(?:tsc|eslint|py_compile)\b/.test(low)) {
      return isZh ? '校验代码语法' : 'Verify code syntax';
    }
    if (/\b(?:pytest|unittest|go\s+test|pnpm\s+test|npm\s+test)\b/.test(low)) {
      return isZh ? '运行自动化验证测试' : 'Run verification tests';
    }
    // Network fetch
    if (/^\s*(?:curl|wget)\b/i.test(cmd) || /\bcurl\s+/i.test(cmd)) {
      const host = extractUrlHost(cmd);
      if (host) return isZh ? `拉取 ${host} 数据` : `Fetch ${host}`;
      return isZh ? '请求外部接口数据' : 'Fetch remote endpoint';
    }
    // Python script invocation
    const pyFileMatch = cmd.match(/\bpython3?\s+(?:-[a-zA-Z]+\s+)*([^\s'"`;&|]+\.py)\b/);
    if (pyFileMatch?.[1]) {
      const base = extractBasenameFromPath(pyFileMatch[1]);
      return isZh ? `执行脚本 ${base}` : `Run ${base}`;
    }
    if (/\bpython3?\s+-c\b/i.test(cmd) || /\bpython3?\s+<<\s*['"]?[A-Z_]+/i.test(cmd)) {
      const purpose = inferPythonPurpose(cmd, isZh);
      if (purpose) return purpose;
      return isZh ? '运行 Python 处理任务' : 'Run inline Python task';
    }
    // Directory / file inspection
    if (/^\s*(?:ls|find|tree|du|df)\b/i.test(cmd)) {
      if (cmd.includes('/outputs')) return isZh ? '检查 /outputs 产物目录' : 'Inspect /outputs directory';
      if (cmd.includes('/uploads')) return isZh ? '检查 /uploads 上传目录' : 'Inspect /uploads directory';
      return isZh ? '检查工作区目录与空间' : 'Inspect workspace directory';
    }
    if (/^\s*(?:cat|head|tail|wc|grep|rg|sed|awk)\b/i.test(cmd)) {
      const pathMatch = cmd.match(/\/mnt\/user-data\/[^\s'"`;&|]+/);
      if (pathMatch?.[0]) {
        const base = extractBasenameFromPath(pathMatch[0]);
        return isZh ? `查看 ${base}` : `Inspect ${base}`;
      }
      return isZh ? '检索文件内容' : 'Inspect file contents';
    }
    if (/^\s*(?:mkdir|cp|mv|rm|chmod|touch)\b/i.test(cmd)) {
      return isZh ? '整理工作区文件' : 'Organize workspace files';
    }
    const purpose = inferPythonPurpose(cmd, isZh);
    if (purpose) return purpose;
    return isZh ? `执行命令：${clipText(cmd, 42)}` : `Run: ${clipText(cmd, 46)}`;
  }

  if (step.toolName === 'sandbox_python') {
    const purpose = inferPythonPurpose(args, isZh);
    if (purpose) return purpose;
    return isZh ? '运行 Python 脚本' : 'Run Python script';
  }

  if (step.toolName === 'sandbox_write_file') {
    const target = args || (typeof payloadObj?.path === 'string' ? payloadObj.path : '');
    const base = extractBasenameFromPath(target);
    if (base) return isZh ? `写入 ${base}` : `Write ${base}`;
    return getToolDisplayName(step.toolName, locale);
  }

  if (step.toolName === 'sandbox_str_replace') {
    const target = args || (typeof payloadObj?.path === 'string' ? payloadObj.path : '');
    const base = extractBasenameFromPath(target);
    if (base) return isZh ? `编辑 ${base}` : `Edit ${base}`;
    return getToolDisplayName(step.toolName, locale);
  }

  if (step.toolName === 'sandbox_read_file') {
    const target = args || (typeof payloadObj?.path === 'string' ? payloadObj.path : '');
    const base = extractBasenameFromPath(target);
    if (base) return isZh ? `读取 ${base}` : `Read ${base}`;
    return getToolDisplayName(step.toolName, locale);
  }

  if (step.toolName === 'sandbox_list_files') {
    const shortDir = args.replace(/^\/mnt\/user-data/, '') || '/workspace';
    return isZh ? `查看目录 ${shortDir}` : `List ${shortDir}`;
  }

  if (step.toolName === 'sandbox_browser_open') {
    const host = extractUrlHost(args);
    if (host) return isZh ? `浏览器打开 ${host}` : `Open ${host} in browser`;
    return getToolDisplayName(step.toolName, locale);
  }

  if (step.toolName === 'web_search' && args) {
    return isZh ? `检索：${clipText(args, 36)}` : `Search: ${clipText(args, 42)}`;
  }

  if (step.toolName === 'present_files') {
    const files = Array.isArray(payloadObj?.files) ? payloadObj.files : [];
    const avail = files.filter(
      (f): f is Record<string, unknown> => Boolean(f && typeof f === 'object' && (f as Record<string, unknown>).status === 'available'),
    );
    if (avail.length === 1 && typeof avail[0].filename === 'string') {
      return isZh ? `发布交付物 ${avail[0].filename}` : `Publish ${avail[0].filename}`;
    }
    if (avail.length > 1) {
      return isZh ? `发布 ${avail.length} 个交付文件` : `Publish ${avail.length} deliverables`;
    }
    return getToolDisplayName(step.toolName, locale);
  }

  return getToolDisplayName(step.toolName, locale);
}

export interface FormattedTerminalStdout {
  display: string;
  isJson: boolean;
  compactSummary?: string;
  prefixLine?: string;
}

/**
 * Format dense/escaped JSON terminal stdout cleanly and summarize oversized JSON payloads
 * so terminal views stay readable instead of scrolling walls of escaped JSON text.
 */
export function formatTerminalStdout(raw: string, locale: Locale, maxPrettyChars = 2400): FormattedTerminalStdout {
  const isZh = locale === 'zh-CN';
  const trimmed = (raw || '').trim();
  if (!trimmed) return { display: '', isJson: false };

  let prefixLine: string | undefined;
  let candidate = trimmed;
  const isJsonEnvelope = (s: string) =>
    (s.startsWith('{') && s.endsWith('}')) || (s.startsWith('[') && s.endsWith(']'));

  if (!isJsonEnvelope(candidate)) {
    // Support outputs where a single status/summary line precedes a raw JSON payload
    const firstNl = trimmed.indexOf('\n');
    if (firstNl > 0) {
      const head = trimmed.slice(0, firstNl).trim();
      const tail = trimmed.slice(firstNl + 1).trim();
      if (isJsonEnvelope(tail)) {
        prefixLine = head;
        candidate = tail;
      } else {
        return { display: raw, isJson: false };
      }
    } else {
      return { display: raw, isJson: false };
    }
  }

  try {
    const parsed: unknown = JSON.parse(candidate);
    const pretty = JSON.stringify(parsed, null, 2);
    const sizeLabel = formatBytes(candidate.length);
    let compactSummary: string;
    if (Array.isArray(parsed)) {
      compactSummary = isZh
        ? `JSON 数组 · ${parsed.length} 项 · ${sizeLabel}`
        : `JSON array · ${parsed.length} items · ${sizeLabel}`;
    } else if (parsed && typeof parsed === 'object') {
      const keys = Object.keys(parsed as Record<string, unknown>);
      const keyPreview = keys.slice(0, 4).join(', ');
      compactSummary = isZh
        ? `JSON 对象 · ${keys.length} 个字段${keyPreview ? ` (${keyPreview}${keys.length > 4 ? ', …' : ''})` : ''} · ${sizeLabel}`
        : `JSON object · ${keys.length} keys${keyPreview ? ` (${keyPreview}${keys.length > 4 ? ', …' : ''})` : ''} · ${sizeLabel}`;
    } else {
      compactSummary = `JSON · ${sizeLabel}`;
    }

    const display =
      pretty.length > maxPrettyChars
        ? `${pretty.slice(0, maxPrettyChars)}\n… (${isZh ? '已折叠其余内容，完整长度' : 'truncated, full size'} ${sizeLabel})`
        : pretty;
    return { display, isJson: true, compactSummary, prefixLine };
  } catch {
    return { display: raw, isJson: false };
  }
}

export type TraceSummaryTone = 'running' | 'completed' | 'interrupted' | 'warning';

export interface TraceSummaryState {
  tone: TraceSummaryTone;
  label: string;
  stepCountLabel: string;
  failedCount: number;
  failedLabel: string | null;
}

/**
 * Derive collapsed trace header status & tone so interrupted or failed turns
 * never display a green "Completed" badge above an interruption banner.
 */
export function resolveTraceSummaryState(options: {
  steps: ReadonlyArray<Pick<ExecutionStepItem, 'status'>>;
  live?: boolean;
  interrupted?: boolean;
  locale: Locale;
}): TraceSummaryState {
  const { steps, live = false, interrupted = false, locale } = options;
  const zh = locale === 'zh-CN';
  const count = steps.length;
  const failedCount = steps.filter((step) => step.status === 'error').length;
  const hasUnfinishedStep = !live && steps.some((step) => step.status === 'running');
  const allFailed = count > 0 && failedCount === count;
  const stepCountLabel = zh ? `${count} 步` : count === 1 ? '1 step' : `${count} steps`;
  const failedLabel = failedCount > 0
    ? (zh ? `${failedCount} 项未成功` : `${failedCount} failed`)
    : null;

  if (live) {
    return {
      tone: 'running',
      label: zh ? '执行过程' : 'Running steps',
      stepCountLabel,
      failedCount,
      failedLabel,
    };
  }
  if (interrupted || hasUnfinishedStep) {
    return {
      tone: 'interrupted',
      label: zh ? '已中断' : 'Interrupted',
      stepCountLabel,
      failedCount,
      failedLabel,
    };
  }
  if (allFailed) {
    return {
      tone: 'interrupted',
      label: zh ? '执行失败' : 'Failed',
      stepCountLabel,
      failedCount,
      failedLabel,
    };
  }
  if (failedCount > 0) {
    return {
      tone: 'warning',
      label: zh ? '已完成' : 'Completed',
      stepCountLabel,
      failedCount,
      failedLabel,
    };
  }
  return {
    tone: 'completed',
    label: zh ? '已完成' : 'Completed',
    stepCountLabel,
    failedCount,
    failedLabel,
  };
}
