import React from 'react';
import type { StudioPlugin, ToolResultRenderer } from './registry';

interface AuditSummaryPayload {
  verified?: boolean;
  format?: string;
  module_count?: number;
  sqlite_store_count?: number;
  [key: string]: unknown;
}

const governedToolResultRenderer: ToolResultRenderer = {
  id: 'builtin.governed-result',
  validate(payload: unknown): boolean {
    return typeof payload === 'object' && payload !== null && !Array.isArray(payload);
  },
  render({ toolName, payload }) {
    const rec = payload as AuditSummaryPayload;
    const entries = Object.entries(rec).slice(0, 8);
    return React.createElement(
      'div',
      { className: 'rounded-lg border bg-card p-3 text-xs shadow-2xs' },
      React.createElement(
        'div',
        { className: 'mb-2 flex items-center justify-between font-mono text-[11px] font-medium text-foreground' },
        React.createElement('span', null, `Governed Tool · ${toolName}`),
        rec.verified === true
          ? React.createElement(
              'span',
              {
                className:
                  'rounded-md border border-emerald-500/25 bg-emerald-500/10 px-1.5 py-0.5 text-[10px] text-emerald-700 dark:text-emerald-300',
              },
              'VERIFIED',
            )
          : null,
      ),
      React.createElement(
        'dl',
        { className: 'grid grid-cols-1 gap-1.5 sm:grid-cols-2' },
        entries.map(([k, v]) =>
          React.createElement(
            'div',
            { key: k, className: 'rounded-md border bg-muted/40 px-2 py-1' },
            React.createElement('dt', { className: 'font-mono text-[10px] text-muted-foreground' }, k),
            React.createElement(
              'dd',
              { className: 'truncate font-mono text-[11px] text-foreground' },
              typeof v === 'string' ? v : JSON.stringify(v),
            ),
          ),
        ),
      ),
    );
  },
};

/**
 * Built-in example plugin showing how downstream developers can extend Veronica Web Studio
 * with custom tool-result renderers and theme tokens without editing core BFF or UI code.
 */
export const builtinGovernancePlugin: StudioPlugin = {
  id: 'builtin.governance',
  name: { en: 'Built-in Governance Renderers', 'zh-CN': '内置治理与审计视图' },
  description: {
    en: 'Structured cards and compliance review skill for Veronica governed module tool outputs.',
    'zh-CN': '为 Veronica 受治理模块工具输出提供结构化结果卡片与合规审查技能。',
  },
  skills: [
    {
      id: 'skill.governance.audit',
      name: { en: 'Compliance & Policy Audit', 'zh-CN': '合规审计与策略核查' },
      description: {
        en: 'Run deterministic compliance checks and summarize governed module audit trails.',
        'zh-CN': '调用受治理合规审计与策略评估模块，输出确定性结构化结论与风险清单。',
      },
      category: 'governance',
      slashCommand: '/audit',
      intentKeywords: ['审计', '合规', '策略', 'audit', 'compliance', 'policy', 'governance'],
      routingHint: { taskTag: 'compliance_eval', preferAutoRoute: true },
      recommendedTools: ['audit_summary_module', 'json_policy_eval_module'],
      starterPrompts: [
        {
          en: 'Evaluate our current tenant policy compliance and summarize open risks.',
          'zh-CN': '对当前租户策略执行一次合规核查，并输出风险摘要。',
        },
      ],
      followUpSuggestions: [
        { en: 'List top remediation steps by priority', 'zh-CN': '按优先级列出具体整改步骤' },
      ],
    },
  ],
  toolResultRenderers: {
    echo_governed_module: governedToolResultRenderer,
    audit_summary_module: governedToolResultRenderer,
    json_policy_eval_module: governedToolResultRenderer,
    workspace_search_module: governedToolResultRenderer,
  },
};
