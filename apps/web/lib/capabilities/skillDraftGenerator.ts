import type { SkillCategory } from '../../plugins/registry.ts';

export interface GeneratedSkillDraft {
  resourceId: string;
  slashCommand: string;
  category: SkillCategory;
  nameZh: string;
  nameEn: string;
  descZh: string;
  descEn: string;
  methodology: string;
  outputHint: string;
  starterZh: string;
  starterEn: string;
  keywords: string;
}

export type SkillPresetKey = 'contract' | 'weekly' | 'arch' | 'competitor';

export const SKILL_DRAFT_PRESETS: Record<SkillPresetKey, GeneratedSkillDraft> = {
  contract: {
    resourceId: 'legal-contract-audit',
    slashCommand: '/legal-audit',
    category: 'governance',
    nameZh: '合同风控审查',
    nameEn: 'Contract Risk Review',
    descZh: '按法务风控清单逐条审查协议风险并给出修改建议。',
    descEn: 'Structured legal clause risk assessment with concrete redline suggestions.',
    methodology:
      '1. 识别合同主体、金额、交付里程碑、违约责任上限、知识产权归属与单方解约条件。\n' +
      '2. 将每项风险按「高 / 中 / 低」分级，并引用原文具体条款位置。\n' +
      '3. 针对每项中高风险给出可直接替换的修订措辞（Redline）。',
    outputHint: '输出《风险分级矩阵表》+《优先修订建议 Top 5》。',
    starterZh: '帮我审查这份采购框架协议的违约金上限与知识产权归属条款。',
    starterEn: 'Review this procurement MSA for liability caps and IP ownership risks.',
    keywords: '合同, 法务, 风控, contract, nda, legal',
  },
  weekly: {
    resourceId: 'exec-weekly-brief',
    slashCommand: '/weekly',
    category: 'document',
    nameZh: '周报与汇报纪要',
    nameEn: 'Weekly Executive Brief',
    descZh: '把零散进展与会议记录整理为结构化高管周报与行动项。',
    descEn: 'Turn scattered progress updates into a crisp executive weekly brief and action list.',
    methodology:
      '1. 提炼本周 3-5 项关键交付成果（用量化结果或业务影响表述，避免流水账）。\n' +
      '2. 明确当前阻塞项、风险等级、责任人与需要协调的资源。\n' +
      '3. 列出下周核心目标（Top 3）与明确验收节点。',
    outputHint: '按「核心进展 / 风险阻塞 / 下周计划」三段式 Markdown 输出。',
    starterZh: '把以下研发与产品同步记录整理成一页面向管理层的周报。',
    starterEn: 'Distill these engineering and product notes into a one-page executive weekly brief.',
    keywords: '周报, 汇报, 纪要, weekly, summary, status',
  },
  arch: {
    resourceId: 'arch-design-review',
    slashCommand: '/arch-review',
    category: 'engineering',
    nameZh: '架构评审助手',
    nameEn: 'Architecture Review',
    descZh: '从可扩展性、安全性、可靠性与长期维护成本多维度评审技术方案。',
    descEn: 'Critique system designs across scalability, security, failure modes, and maintainability.',
    methodology:
      '1. 梳理核心边界、依赖方向与关键不变量，识别隐性耦合或抽象泄漏。\n' +
      '2. 按 P0（阻断）/ P1（上线前必改）/ P2（建议优化）列出安全、并发、故障恢复与演进风险。\n' +
      '3. 给出最小可行改法与清晰验收标准，避免过度设计。',
    outputHint: '输出《总体结论》+《P0/P1/P2 问题清单》+《推荐修订方案》。',
    starterZh: '请对这份微服务拆分与多租户隔离方案做一次严格的架构评审。',
    starterEn: 'Perform a rigorous architecture review of this multi-tenant service design.',
    keywords: '架构, 评审, 设计, architecture, rfc, review',
  },
  competitor: {
    resourceId: 'competitor-matrix',
    slashCommand: '/competitor',
    category: 'research',
    nameZh: '竞品调研分析',
    nameEn: 'Competitor Research',
    descZh: '按产品定位、核心功能、交互亮点与差异化机会输出结构化竞品对比。',
    descEn: 'Structured competitor benchmarking covering positioning, UX strengths, and product gaps.',
    methodology:
      '1. 明确对比维度：目标人群、核心工作流、生态扩展能力、定价与企业治理能力。\n' +
      '2. 严格区分已验证事实与合理推断，避免空泛口号。\n' +
      '3. 总结「值得借鉴的亮点」与「我们可以拉开差距的护城河」并排出 P0/P1/P2 行动项。',
    outputHint: '输出《核心对比矩阵表》+《按优先级排序的落地建议》。',
    starterZh: '对比分析目标竞品的工作区交互与插件体系，给出我们的优化路线。',
    starterEn: 'Benchmark competitor workspace UX and plugin ecosystem with prioritized takeaways.',
    keywords: '竞品, 调研, 对比, competitor, benchmark, market',
  },
};

const RESERVED_SLASH = new Set([
  '/audit', '/brief', '/research', '/deck', '/data', '/workflow',
  '/help', '/clear', '/reset', '/settings', '/admin', '/system', '/new',
]);

function inferCategory(text: string): SkillCategory {
  const lower = text.toLowerCase();
  if (/合同|法务|合规|审计|风控|policy|legal|contract|compliance|audit/.test(lower)) return 'governance';
  if (/代码|架构|研发|接口|bug|api|code|arch|deploy|test|engineering/.test(lower)) return 'engineering';
  if (/数据|报表|指标|sql|csv|chart|metric|data|analytics/.test(lower)) return 'data';
  if (/调研|竞品|研究|检索|research|competitor|market|benchmark/.test(lower)) return 'research';
  if (/周报|文档|纪要|方案|邮件|写作|doc|brief|report|summary|memo/.test(lower)) return 'document';
  return 'custom';
}

function slugifyScenario(text: string): string {
  const ascii = text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 28);
  if (ascii && ascii.length >= 3 && /^[a-z0-9]/.test(ascii)) {
    return ascii;
  }
  const cat = inferCategory(text);
  const hash = Array.from(text).reduce((acc, ch) => ((acc * 31 + ch.charCodeAt(0)) >>> 0), 7)
    .toString(36)
    .slice(0, 5);
  return `${cat}-skill-${hash}`;
}

/**
 * Deterministically generate a clean, policy-compliant `TenantSkillSpec` draft from
 * a single-sentence business scenario description (zero external LLM dependency or risk).
 */
export function generateSkillDraftFromScenario(rawPrompt: string): GeneratedSkillDraft {
  const cleaned = rawPrompt.trim();
  const category = inferCategory(cleaned);
  const slug = slugifyScenario(cleaned);
  let slash = `/${slug.slice(0, 24)}`;
  if (RESERVED_SLASH.has(slash)) {
    slash = `/custom-${slug.slice(0, 16)}`;
  }
  const shortTitle = cleaned.length > 24 ? `${cleaned.slice(0, 24)}…` : cleaned;
  return {
    resourceId: slug,
    slashCommand: slash,
    category,
    nameZh: shortTitle || '自定义业务技能',
    nameEn: shortTitle || 'Custom Workflow Skill',
    descZh: `围绕「${cleaned}」沉淀的标准化租户执行工作流。`,
    descEn: `Standardized tenant workflow for: ${cleaned}`,
    methodology:
      `1. 理解并拆解用户围绕「${cleaned}」的核心目标、输入上下文与约束条件。\n` +
      '2. 若关键输入缺失，先用简明要点向用户确认，再按结构化步骤分析与产出。\n' +
      '3. 严格区分已确认事实与推断建议，确保结论可执行、边界清晰。',
    outputHint: '按「核心结论 / 分点分析 / 下一步行动建议」结构化输出，必要时使用 Markdown 表格。',
    starterZh: `请按标准流程帮我完成：${cleaned}`,
    starterEn: `Run this workflow for: ${cleaned}`,
    keywords: [category, slug.replace(/-/g, ', ')].join(', '),
  };
}
