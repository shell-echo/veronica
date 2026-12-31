import React from 'react';
import type { ArtifactRenderer, StudioPlugin, WorkspaceSkill } from './registry';

function tryParseObject(raw: string): Record<string, unknown> | null {
  try {
    const parsed = JSON.parse(raw.trim()) as unknown;
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

function safeStr(v: unknown): string {
  if (typeof v === 'string') return v;
  if (typeof v === 'number' || typeof v === 'boolean') return String(v);
  return '';
}

function safeObjects(v: unknown): Array<Record<string, unknown>> {
  if (!Array.isArray(v)) return [];
  return v
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object' && !Array.isArray(item));
}

const structuredDocRenderer: ArtifactRenderer = {
  id: 'template.structured-doc-renderer',
  languages: ['structured-doc'],
  label: { en: 'Document Preview', 'zh-CN': '结构化文档预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.title === 'string' && obj.title.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const title = safeStr(data.title);
    const subtitle = safeStr(data.subtitle);
    const summary = safeStr(data.summary);
    const sections = safeObjects(data.sections);
    const actionItems = Array.isArray(data.actionItems)
      ? data.actionItems.map(safeStr).filter(Boolean)
      : [];
    return (
      <article className="space-y-3 p-4 text-xs">
        <header className="border-b pb-3">
          <div className="mb-1 font-mono text-[10px] uppercase tracking-wider text-sky-600 dark:text-sky-400">
            {locale === 'zh-CN' ? '结构化文档' : 'Structured Document'}
          </div>
          <h4 className="text-base font-bold leading-snug text-foreground">{title}</h4>
          {subtitle && <p className="mt-1 text-[11px] text-muted-foreground">{subtitle}</p>}
        </header>
        {summary && (
          <blockquote className="rounded-r-md border-l-2 border-sky-500 bg-muted/40 px-3 py-2 text-[11px] text-foreground">
            {summary}
          </blockquote>
        )}
        <div className="space-y-3">
          {sections.map((sec, idx) => {
            const heading = safeStr(sec.heading);
            const body = safeStr(sec.body);
            return (
              <section key={idx} className="space-y-1">
                <h5 className="font-semibold text-foreground">
                  {String(idx + 1).padStart(2, '0')} · {heading}
                </h5>
                <p className="whitespace-pre-wrap leading-relaxed text-foreground/90">{body}</p>
              </section>
            );
          })}
        </div>
        {actionItems.length > 0 && (
          <div className="rounded-lg border bg-muted/40 p-2.5">
            <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              {locale === 'zh-CN' ? '关键行动项' : 'Action Items'}
            </div>
            <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-foreground">
              {actionItems.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          </div>
        )}
      </article>
    );
  },
};

const researchReportRenderer: ArtifactRenderer = {
  id: 'template.research-report-renderer',
  languages: ['research-report'],
  label: { en: 'Research Synthesis', 'zh-CN': '调研报告预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.title === 'string' && obj.title.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const title = safeStr(data.title);
    const scope = safeStr(data.scope);
    const keyFindings = Array.isArray(data.keyFindings)
      ? data.keyFindings.map(safeStr).filter(Boolean)
      : [];
    const rows = safeObjects(data.comparison);
    const recommendation = safeStr(data.recommendation);
    return (
      <div className="space-y-3 p-3.5 text-xs">
        <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/10 p-3">
          <div className="font-mono text-[10px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
            {locale === 'zh-CN' ? '深度调研摘要' : 'Research Synthesis'}
          </div>
          <h4 className="mt-1 text-sm font-semibold text-foreground">{title}</h4>
          {scope && <p className="mt-1 text-[11px] text-muted-foreground">{scope}</p>}
        </div>

        {keyFindings.length > 0 && (
          <div className="space-y-1 rounded-lg border bg-background p-2.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              {locale === 'zh-CN' ? '核心发现' : 'Key Findings'}
            </div>
            <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-foreground/90">
              {keyFindings.map((f, idx) => (
                <li key={idx}>{f}</li>
              ))}
            </ul>
          </div>
        )}

        {rows.length > 0 && (
          <div className="space-y-1.5">
            {rows.map((row, idx) => (
              <div key={idx} className="rounded-lg border bg-background p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-foreground">{safeStr(row.option) || `#${idx + 1}`}</span>
                  {safeStr(row.verdict) && (
                    <span className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                      {safeStr(row.verdict)}
                    </span>
                  )}
                </div>
                {safeStr(row.notes) && <p className="mt-1 text-[11px] text-muted-foreground">{safeStr(row.notes)}</p>}
              </div>
            ))}
          </div>
        )}

        {recommendation && (
          <div className="rounded-lg border border-emerald-500/25 bg-muted/40 p-2.5 text-[11px] text-foreground">
            <span className="font-semibold">{locale === 'zh-CN' ? '结论建议：' : 'Recommendation: '}</span>
            {recommendation}
          </div>
        )}
      </div>
    );
  },
};

const slideDeckRenderer: ArtifactRenderer = {
  id: 'template.slide-deck-renderer',
  languages: ['slide-deck'],
  label: { en: 'Slide Deck Preview', 'zh-CN': '演示大纲预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.deckTitle === 'string' && obj.deckTitle.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const deckTitle = safeStr(data.deckTitle);
    const audience = safeStr(data.audience);
    const slides = safeObjects(data.slides);
    return (
      <div className="space-y-3 p-3.5 text-xs">
        <div className="rounded-xl border border-indigo-500/25 bg-indigo-500/10 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
              {locale === 'zh-CN' ? '演示文稿大纲' : 'Presentation Deck'}
            </span>
            {audience && <span className="font-mono text-[10px] text-muted-foreground">{audience}</span>}
          </div>
          <h4 className="mt-1 text-sm font-semibold text-foreground">{deckTitle}</h4>
        </div>

        <div className="space-y-2">
          {slides.map((sl, idx) => {
            const slTitle = safeStr(sl.title);
            const bullets = Array.isArray(sl.bullets) ? sl.bullets.map(safeStr).filter(Boolean) : [];
            const note = safeStr(sl.speakerNote);
            return (
              <div key={idx} className="rounded-lg border bg-background p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[10px] text-muted-foreground">SLIDE {idx + 1}</span>
                  <span className="font-medium text-foreground">{slTitle}</span>
                </div>
                {bullets.length > 0 && (
                  <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-[11px] text-muted-foreground">
                    {bullets.map((b, bi) => (
                      <li key={bi}>{b}</li>
                    ))}
                  </ul>
                )}
                {note && (
                  <div className="mt-1.5 border-t pt-1.5 text-[10px] italic text-muted-foreground">{note}</div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    );
  },
};

const workflowSpecRenderer: ArtifactRenderer = {
  id: 'template.workflow-spec-renderer',
  languages: ['workflow-spec'],
  label: { en: 'Workflow Blueprint', 'zh-CN': '工作流蓝图预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.name === 'string' && obj.name.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const name = safeStr(data.name);
    const trigger = safeStr(data.trigger);
    const steps = safeObjects(data.steps);
    return (
      <div className="space-y-3 p-3.5 text-xs">
        <div className="rounded-xl border border-amber-500/25 bg-amber-500/10 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-amber-700 dark:text-amber-300">
              {locale === 'zh-CN' ? '自动化工作流' : 'Automation Workflow'}
            </span>
            {trigger && <span className="font-mono text-[10px] text-muted-foreground">{trigger}</span>}
          </div>
          <h4 className="mt-1 text-sm font-semibold text-foreground">{name}</h4>
        </div>

        <div className="space-y-2">
          {steps.map((st, idx) => (
            <div key={idx} className="rounded-lg border bg-background p-2.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] font-semibold text-foreground">
                  {String(idx + 1).padStart(2, '0')} · {safeStr(st.title)}
                </span>
                {safeStr(st.tool) && (
                  <span className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                    {safeStr(st.tool)}
                  </span>
                )}
              </div>
              {safeStr(st.detail) && <p className="mt-1 text-[11px] text-muted-foreground">{safeStr(st.detail)}</p>}
            </div>
          ))}
        </div>
      </div>
    );
  },
};

const briefSkill: WorkspaceSkill = {
  id: 'skill.template.brief',
  name: { en: 'Structured Document', 'zh-CN': '结构化方案与文档' },
  description: {
    en: 'Draft proposals, specs, or executive briefs with numbered sections, action items, and live document preview.',
    'zh-CN': '通用文档与方案模板：输出摘要、分节论点与行动清单，并在右侧画布实时渲染结构化文档预览。',
  },
  category: 'document',
  slashCommand: '/brief',
  intentKeywords: ['brief', 'document', 'proposal', 'spec', 'report', '方案', '文档', '报告', '企划'],
  routingHint: { taskTag: 'fast_triage', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding'],
  starterPrompts: [
    {
      en: 'Draft a one-page technical RFC proposing a plugin extension architecture for our workspace.',
      'zh-CN': '起草一份一页纸技术方案：如何为企业智能体平台设计可扩展的插件协议。',
    },
    {
      en: 'Create a structured project kickoff brief with milestones, owners, and risk mitigations.',
      'zh-CN': '生成一份结构化项目启动方案，包含阶段里程碑、交付物与风险预案。',
    },
  ],
  intakeQuestions: [
    {
      id: 'style',
      label: { en: 'Writing Style', 'zh-CN': '行文风格' },
      options: [
        { value: 'executive', label: { en: 'Executive', 'zh-CN': '决策汇报' } },
        { value: 'technical', label: { en: 'Technical RFC', 'zh-CN': '技术规格' } },
        { value: 'concise', label: { en: 'Concise Bullet', 'zh-CN': '精简要点' } },
      ],
    },
    {
      id: 'length',
      label: { en: 'Length', 'zh-CN': '篇幅深度' },
      options: [
        { value: 'one-pager', label: { en: '1-Page Brief', 'zh-CN': '一页摘要' } },
        { value: 'detailed', label: { en: 'Detailed Spec', 'zh-CN': '完整详案' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Tighten into an executive 3-bullet summary', 'zh-CN': '精炼为面向管理层的 3 条核心结论' },
    { en: 'Add measurable KPIs and delivery timeline', 'zh-CN': '补充可量化验收指标与时间排期' },
    { en: 'Identify top 3 risks and fallback plans', 'zh-CN': '补充前 3 项关键风险与兜底预案' },
  ],
  outputHint:
    'Output a concise response followed by a structured ```structured-doc JSON block (`{"title","subtitle","summary","sections":[{"heading","body"}],"actionItems":[]}`) and an optional ```veronica-followup JSON block (`{"question","options":[]}`).',
};

const researchSkill: WorkspaceSkill = {
  id: 'skill.template.research',
  name: { en: 'Deep Research & Analysis', 'zh-CN': '深度调研与对比分析' },
  description: {
    en: 'Synthesize multi-dimensional comparisons, trade-offs, and evidence-backed recommendations.',
    'zh-CN': '通用调研分析模板：系统拆解多方案优劣、关键发现与决策建议，支持右侧对比报告预览。',
  },
  category: 'research',
  slashCommand: '/research',
  intentKeywords: ['research', 'analyze', 'analysis', 'compare', 'benchmark', '调研', '分析', '对比', '选型'],
  routingHint: { taskTag: 'deep_analysis', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding', 'browser'],
  starterPrompts: [
    {
      en: 'Compare container-based vs microVM sandboxes for multi-tenant enterprise AI execution.',
      'zh-CN': '从隔离性、启动延迟与运维成本三个维度，对比容器沙箱与轻量虚拟机方案。',
    },
  ],
  intakeQuestions: [
    {
      id: 'format',
      label: { en: 'Output Format', 'zh-CN': '输出结构' },
      options: [
        { value: 'comparison-matrix', label: { en: 'Comparison Matrix', 'zh-CN': '多方案对比矩阵' } },
        { value: 'decision-memo', label: { en: 'Decision Memo', 'zh-CN': '决策备忘录' } },
      ],
    },
    {
      id: 'depth',
      label: { en: 'Depth', 'zh-CN': '分析深度' },
      options: [
        { value: 'rapid', label: { en: 'Rapid Scan', 'zh-CN': '快速扫描' } },
        { value: 'thorough', label: { en: 'Deep Dive', 'zh-CN': '深度剖析' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Deepen quantitative cost & latency trade-offs', 'zh-CN': '补充成本与延迟的量化权衡分析' },
    { en: 'Convert findings into a presentation deck', 'zh-CN': '将调研结论转为结构化汇报大纲' },
  ],
  outputHint:
    'Output a concise analysis followed by a structured ```research-report JSON block (`{"title","scope","keyFindings":[],"comparison":[{"option","verdict","notes"}],"recommendation"}`) and an optional ```veronica-followup JSON block (`{"question","options":[]}`).',
};

const deckSkill: WorkspaceSkill = {
  id: 'skill.template.deck',
  name: { en: 'Presentation Outline', 'zh-CN': '演示大纲与页卡' },
  description: {
    en: 'Structure multi-slide presentations with clear narrative flow, slide bullets, and speaker notes.',
    'zh-CN': '通用演示文稿模板：规划叙事主线、逐页要点与演讲备注，支持右侧页卡式预览。',
  },
  category: 'document',
  slashCommand: '/deck',
  intentKeywords: ['deck', 'slides', 'presentation', 'outline', 'ppt', '演示', '幻灯片', '大纲', '汇报'],
  routingHint: { taskTag: 'fast_triage', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding'],
  starterPrompts: [
    {
      en: 'Build a 6-slide architecture review deck introducing governed multi-tenant agent execution.',
      'zh-CN': '规划一份 6 页架构评审演示大纲：介绍受治理的多租户智能体运行底座。',
    },
  ],
  intakeQuestions: [
    {
      id: 'audience',
      label: { en: 'Audience', 'zh-CN': '受众对象' },
      options: [
        { value: 'executive', label: { en: 'Leadership', 'zh-CN': '管理决策层' } },
        { value: 'engineering', label: { en: 'Engineering', 'zh-CN': '工程团队' } },
        { value: 'customer', label: { en: 'External / Client', 'zh-CN': '外部客户' } },
      ],
    },
    {
      id: 'slides',
      label: { en: 'Slide Count', 'zh-CN': '页数规模' },
      options: [
        { value: '5-slides', label: { en: '5 Slides', 'zh-CN': '5 页精简' } },
        { value: '10-slides', label: { en: '10 Slides', 'zh-CN': '10 页完整' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Add visual diagram prompts for each slide', 'zh-CN': '为每一页补充配图与架构图建议' },
    { en: 'Draft full presenter talking points', 'zh-CN': '为每一页扩写完整口播演讲稿' },
  ],
  outputHint:
    'Output a concise overview plus a structured ```slide-deck JSON block (`{"deckTitle","audience","slides":[{"title","bullets":[],"speakerNote"}]}`) and an optional ```veronica-followup JSON block (`{"question","options":[]}`).',
};

const workflowSkill: WorkspaceSkill = {
  id: 'skill.template.workflow',
  name: { en: 'Automation & Engineering', 'zh-CN': '工程脚本与自动化流' },
  description: {
    en: 'Design executable scripts, data pipelines, and multi-step sandbox workflows with verification steps.',
    'zh-CN': '通用工程自动化模板：编排可执行脚本、数据处理与沙箱多步工作流，并输出蓝图预览。',
  },
  category: 'engineering',
  slashCommand: '/workflow',
  intentKeywords: ['workflow', 'automate', 'automation', 'script', 'pipeline', 'code', '脚本', '自动化', '工作流', '代码'],
  routingHint: { taskTag: 'deep_analysis', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding', 'desktop'],
  starterPrompts: [
    {
      en: 'Design a reproducible Python data-validation pipeline that runs inside the sandbox and exports a JSON report.',
      'zh-CN': '设计一个可在沙箱内运行的 Python 数据校验自动化流程，并输出结构化 JSON 报告。',
    },
  ],
  intakeQuestions: [
    {
      id: 'runtime',
      label: { en: 'Runtime', 'zh-CN': '运行环境' },
      options: [
        { value: 'python', label: 'Python' },
        { value: 'bash', label: 'Shell / Bash' },
        { value: 'typescript', label: 'TypeScript' },
      ],
    },
    {
      id: 'verification',
      label: { en: 'Verification', 'zh-CN': '验收方式' },
      options: [
        { value: 'dry-run', label: { en: 'Dry Run First', 'zh-CN': '先空跑验证' } },
        { value: 'unit-tests', label: { en: 'Include Tests', 'zh-CN': '附带单元测试' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Add error handling, retries, and idempotency checks', 'zh-CN': '补充异常处理、重试与幂等性保障' },
    { en: 'Generate a runnable verification script for the sandbox', 'zh-CN': '生成可直接放入沙箱执行的验收脚本' },
  ],
  outputHint:
    'Output an implementation plan plus a structured ```workflow-spec JSON block (`{"name","trigger","steps":[{"title","tool","detail"}]}`) and an optional ```veronica-followup JSON block (`{"question","options":[]}`).',
};

export const starterTemplatesPlugin: StudioPlugin = {
  id: 'plugin.starter-templates',
  name: { en: 'Starter Workspace Templates', 'zh-CN': '内置工作区技能模板' },
  description: {
    en: 'Domain-neutral reference plugin demonstrating StudioPlugin skills, slash commands, intake clarification, sandbox capability hints, and custom artifact renderers.',
    'zh-CN': '领域中立的参考插件，内置结构化文档、深度调研、演示大纲与工程自动化工作区技能及产物预览器。',
  },
  skills: [briefSkill, researchSkill, deckSkill, workflowSkill],
  artifactRenderers: [structuredDocRenderer, researchReportRenderer, slideDeckRenderer, workflowSpecRenderer],
};
