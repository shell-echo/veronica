import React from 'react';
import {
  AlertTriangle,
  AppWindow,
  Ban,
  BarChart3,
  Blocks,
  Box,
  Boxes,
  Building2,
  CheckCircle2,
  CircleDashed,
  Clock,
  Cloud,
  Code2,
  Compass,
  Cpu,
  Database,
  Eye,
  FileOutput,
  FileSearch,
  FileText,
  Film,
  Fingerprint,
  FolderArchive,
  FolderKanban,
  FolderOpen,
  Gauge,
  Globe,
  Hand,
  KeyRound,
  LayoutGrid,
  LayoutTemplate,
  Palette,
  PauseCircle,
  Plug,
  Presentation,
  Puzzle,
  Radio,
  Route,
  Scale,
  ScanEye,
  Search,
  Settings2,
  Share2,
  Shield,
  ShieldCheck,
  Sliders,
  Snowflake,
  Sparkles,
  Terminal,
  Video,
  Wand2,
  Workflow,
  Wrench,
  XCircle,
  type LucideIcon,
} from 'lucide-react';
import { cn } from '@/lib/utils';

export type SemanticTone =
  | 'neutral'
  | 'blue'
  | 'emerald'
  | 'amber'
  | 'violet'
  | 'rose'
  | 'cyan'
  | 'indigo';

const NEUTRAL_BADGE_CLASS = 'border-border/70 bg-muted/55 text-foreground/80';

export const SEMANTIC_TONE_BADGE_CLASSES: Readonly<Record<SemanticTone, string>> = {
  neutral: NEUTRAL_BADGE_CLASS,
  blue: NEUTRAL_BADGE_CLASS,
  violet: NEUTRAL_BADGE_CLASS,
  cyan: NEUTRAL_BADGE_CLASS,
  indigo: NEUTRAL_BADGE_CLASS,
  emerald:
    'border-emerald-500/20 bg-emerald-500/8 text-emerald-700/85 dark:border-emerald-400/20 dark:bg-emerald-500/10 dark:text-emerald-400/80',
  amber:
    'border-amber-500/20 bg-amber-500/8 text-amber-700/85 dark:border-amber-400/20 dark:bg-amber-500/10 dark:text-amber-400/80',
  rose: 'border-destructive/20 bg-destructive/8 text-destructive/85 dark:border-destructive/25 dark:bg-destructive/10 dark:text-destructive/85',
};

export const SEMANTIC_TONE_ICON_CLASSES: Readonly<Record<SemanticTone, string>> = {
  neutral: 'text-muted-foreground',
  blue: 'text-muted-foreground',
  violet: 'text-muted-foreground',
  cyan: 'text-muted-foreground',
  indigo: 'text-muted-foreground',
  emerald: 'text-emerald-600/85 dark:text-emerald-400/80',
  amber: 'text-amber-600/85 dark:text-amber-400/80',
  rose: 'text-destructive/85',
};

export interface SemanticVisualDescriptor {
  icon: LucideIcon;
  tone: SemanticTone;
}

export interface SectionIconBadgeProps {
  icon: React.ReactNode;
  tone?: SemanticTone;
  size?: 'sm' | 'md';
  className?: string;
}

/**
 * Monochrome-first rounded icon container for section headings, card headers, and capability tiles,
 * reserving subtle tints strictly for semantic status tones.
 */
export function SectionIconBadge({
  icon,
  tone = 'neutral',
  size = 'md',
  className,
}: SectionIconBadgeProps) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-lg border',
        size === 'sm' ? 'size-7' : 'size-8',
        SEMANTIC_TONE_BADGE_CLASSES[tone],
        className,
      )}
    >
      {icon}
    </span>
  );
}

function renderSemanticIcon(
  visual: SemanticVisualDescriptor,
  options: {
    badged?: boolean;
    size?: 'sm' | 'md';
    className?: string;
  },
): React.ReactElement {
  const Icon = visual.icon;
  if (options.badged) {
    const badgeSize = options.size ?? 'sm';
    return (
      <SectionIconBadge
        tone="neutral"
        size={badgeSize}
        className={options.className}
        icon={<Icon className={badgeSize === 'sm' ? 'size-3.5 shrink-0' : 'size-4 shrink-0'} aria-hidden="true" />}
      />
    );
  }
  return (
    <Icon
      className={cn('size-4 shrink-0 text-muted-foreground', options.className)}
      aria-hidden="true"
    />
  );
}

function normalizeToken(raw: string | null | undefined): string {
  return (raw || '').trim().toLowerCase();
}

// ── Sandbox Capability Profiles ─────────────────────────────────────────────

const SANDBOX_PROFILE_VISUALS: Readonly<Record<string, SemanticVisualDescriptor>> = {
  browser: { icon: Globe, tone: 'blue' },
  code_interpreter: { icon: Code2, tone: 'violet' },
  document_render: { icon: FileText, tone: 'amber' },
  exec: { icon: Terminal, tone: 'emerald' },
  files: { icon: FolderOpen, tone: 'cyan' },
  observation: { icon: ScanEye, tone: 'indigo' },
  recording: { icon: Video, tone: 'rose' },
  takeover: { icon: Hand, tone: 'amber' },
  web_preview: { icon: AppWindow, tone: 'blue' },
  workspace: { icon: FolderKanban, tone: 'indigo' },
};

function normalizeSandboxProfileKey(profileId: string | null | undefined): string {
  const raw = normalizeToken(profileId);
  if (!raw) return '';
  if (raw in SANDBOX_PROFILE_VISUALS) return raw;

  // Handle canonical capability reference format such as `veronica.sandbox.browser@1.0.0/...`
  const beforeAt = raw.split('@', 1)[0] ?? raw;
  const lastSegment = beforeAt.includes('.') ? beforeAt.slice(beforeAt.lastIndexOf('.') + 1) : beforeAt;
  const underscored = lastSegment.replace(/-/g, '_');
  if (underscored in SANDBOX_PROFILE_VISUALS) return underscored;
  return raw.replace(/-/g, '_');
}

export function resolveCapabilityProfileVisual(profileId: string | null | undefined): SemanticVisualDescriptor {
  const key = normalizeSandboxProfileKey(profileId);
  return SANDBOX_PROFILE_VISUALS[key] ?? { icon: Box, tone: 'neutral' };
}

export interface CapabilityProfileIconProps {
  profileId: string | null | undefined;
  className?: string;
  badged?: boolean;
  size?: 'sm' | 'md';
}

export function CapabilityProfileIcon({
  profileId,
  className,
  badged = false,
  size = 'sm',
}: CapabilityProfileIconProps) {
  return renderSemanticIcon(resolveCapabilityProfileVisual(profileId), { badged, size, className });
}

// ── Governed Modules & External Tool Projections ────────────────────────────

export function resolveGovernedModuleVisual(
  moduleId: string | null | undefined,
  sourceKind?: string | null,
): SemanticVisualDescriptor {
  const id = normalizeToken(moduleId);
  const kind = normalizeToken(sourceKind);

  // 1. Canonical built-in governed modules
  if (id === 'audit_summary_module') return { icon: FileSearch, tone: 'indigo' };
  if (id === 'echo_governed_module') return { icon: Radio, tone: 'cyan' };
  if (id === 'json_policy_eval_module') return { icon: Scale, tone: 'amber' };
  if (id === 'workspace_search_module') return { icon: Search, tone: 'blue' };

  // 2. MCP / external tool projections take precedence over generic keyword heuristics
  if (
    kind.includes('mcp') ||
    id.startsWith('mcp.') ||
    id.startsWith('mcp_') ||
    id.startsWith('mcp:') ||
    id.startsWith('mcp-') ||
    id === 'mcp'
  ) {
    return { icon: Plug, tone: 'violet' };
  }

  // 3. Domain-neutral functional heuristics for additional governed modules
  if (id.includes('audit')) return { icon: FileSearch, tone: 'indigo' };
  if (id.includes('echo')) return { icon: Radio, tone: 'cyan' };
  if (id.includes('policy')) return { icon: Scale, tone: 'amber' };
  if (id.includes('search')) return { icon: Search, tone: 'blue' };
  if (kind.includes('module') || kind.includes('governed') || id.endsWith('_module')) {
    return { icon: Blocks, tone: 'emerald' };
  }
  return { icon: Wrench, tone: 'neutral' };
}

export interface GovernedModuleIconProps {
  moduleId: string | null | undefined;
  sourceKind?: string | null;
  className?: string;
  badged?: boolean;
  size?: 'sm' | 'md';
}

export function GovernedModuleIcon({
  moduleId,
  sourceKind,
  className,
  badged = false,
  size = 'sm',
}: GovernedModuleIconProps) {
  return renderSemanticIcon(resolveGovernedModuleVisual(moduleId, sourceKind), { badged, size, className });
}

// ── Skill Packages & Workspace Skill Categories ─────────────────────────────

const SKILL_ID_VISUALS: Readonly<Record<string, SemanticVisualDescriptor>> = {
  'data-analysis-viz': { icon: BarChart3, tone: 'cyan' },
  'deep-research': { icon: Compass, tone: 'blue' },
  'document-export': { icon: FileOutput, tone: 'amber' },
  'frontend-design': { icon: Palette, tone: 'violet' },
  'ppt-generation': { icon: Presentation, tone: 'rose' },
  'skill.governance.audit': { icon: ShieldCheck, tone: 'emerald' },
  'skill.template.research': { icon: Compass, tone: 'blue' },
  'skill.template.workflow': { icon: Workflow, tone: 'indigo' },
  'skill.template.deck': { icon: Presentation, tone: 'rose' },
  'skill.template.brief': { icon: FileText, tone: 'amber' },
};

const SKILL_CATEGORY_VISUALS: Readonly<Record<string, SemanticVisualDescriptor>> = {
  governance: { icon: ShieldCheck, tone: 'emerald' },
  document: { icon: FileText, tone: 'amber' },
  research: { icon: Compass, tone: 'blue' },
  analysis: { icon: BarChart3, tone: 'cyan' },
  data: { icon: BarChart3, tone: 'cyan' },
  automation: { icon: Workflow, tone: 'indigo' },
  workflow: { icon: Workflow, tone: 'indigo' },
  coding: { icon: Code2, tone: 'violet' },
  engineering: { icon: Code2, tone: 'violet' },
  creative: { icon: Wand2, tone: 'rose' },
  media: { icon: Film, tone: 'rose' },
  general: { icon: Sparkles, tone: 'indigo' },
  custom: { icon: Sparkles, tone: 'neutral' },
};

export function resolveSkillVisual(
  skillId?: string | null,
  category?: string | null,
): SemanticVisualDescriptor {
  const id = normalizeToken(skillId);
  if (id && id in SKILL_ID_VISUALS) {
    return SKILL_ID_VISUALS[id];
  }
  if (id) {
    if (id.includes('research') || id.includes('search')) return { icon: Compass, tone: 'blue' };
    if (id.includes('data') || id.includes('chart') || id.includes('viz') || id.includes('analysis')) {
      return { icon: BarChart3, tone: 'cyan' };
    }
    if (id.includes('ppt') || id.includes('slide') || id.includes('deck')) {
      return { icon: Presentation, tone: 'rose' };
    }
    if (id.includes('note') || id.includes('card') || id.includes('canvas')) {
      return { icon: LayoutGrid, tone: 'neutral' };
    }
    if (id.includes('export') || id.includes('pdf') || id.includes('report')) {
      return { icon: FileOutput, tone: 'amber' };
    }
    if (id.includes('brief') || id.includes('article') || id.includes('document') || id.includes('doc')) {
      return { icon: FileText, tone: 'amber' };
    }
    if (id.includes('design') || id.includes('ui') || id.includes('frontend')) {
      return { icon: Palette, tone: 'violet' };
    }
    if (id.includes('audit') || id.includes('governance') || id.includes('policy')) {
      return { icon: ShieldCheck, tone: 'emerald' };
    }
    if (id.includes('auto') || id.includes('workflow')) {
      return { icon: Workflow, tone: 'indigo' };
    }
    if (id.includes('code') || id.includes('dev') || id.includes('engineer')) {
      return { icon: Code2, tone: 'violet' };
    }
  }
  const cat = normalizeToken(category);
  if (cat && cat in SKILL_CATEGORY_VISUALS) {
    return SKILL_CATEGORY_VISUALS[cat];
  }
  return { icon: Sparkles, tone: 'neutral' };
}

export interface SkillVisualIconProps {
  skillId?: string | null;
  category?: string | null;
  className?: string;
  badged?: boolean;
  size?: 'sm' | 'md';
}

export function SkillVisualIcon({
  skillId,
  category,
  className,
  badged = false,
  size = 'sm',
}: SkillVisualIconProps) {
  return renderSemanticIcon(resolveSkillVisual(skillId, category), { badged, size, className });
}

// ── Strictly Domain-Neutral Extensions & Plugin Visuals ─────────────────────

const EXTENSION_CATEGORY_VISUALS: Readonly<Record<string, SemanticVisualDescriptor>> = {
  governance: { icon: ShieldCheck, tone: 'emerald' },
  security: { icon: ShieldCheck, tone: 'emerald' },
  compliance: { icon: ShieldCheck, tone: 'emerald' },
  template: { icon: LayoutTemplate, tone: 'indigo' },
  templates: { icon: LayoutTemplate, tone: 'indigo' },
  starter: { icon: LayoutTemplate, tone: 'indigo' },
  document: { icon: FileText, tone: 'blue' },
  article: { icon: FileText, tone: 'blue' },
  editorial: { icon: FileText, tone: 'blue' },
  publishing: { icon: FileText, tone: 'blue' },
  note: { icon: LayoutGrid, tone: 'violet' },
  card: { icon: LayoutGrid, tone: 'violet' },
  canvas: { icon: LayoutGrid, tone: 'violet' },
  layout: { icon: LayoutGrid, tone: 'violet' },
  presentation: { icon: Presentation, tone: 'rose' },
  data: { icon: BarChart3, tone: 'cyan' },
  media: { icon: Film, tone: 'rose' },
  automation: { icon: Workflow, tone: 'amber' },
  integration: { icon: Plug, tone: 'cyan' },
};

export function resolveExtensionVisual(
  extensionId?: string | null,
  category?: string | null,
): SemanticVisualDescriptor {
  const id = normalizeToken(extensionId);
  if (id === 'builtin.governance') return { icon: ShieldCheck, tone: 'emerald' };
  if (id === 'plugin.starter-templates') return { icon: LayoutTemplate, tone: 'indigo' };

  const cat = normalizeToken(category);
  if (cat && cat in EXTENSION_CATEGORY_VISUALS) {
    return EXTENSION_CATEGORY_VISUALS[cat];
  }

  if (id) {
    if (id.includes('governance') || id.includes('audit') || id.includes('policy')) {
      return { icon: ShieldCheck, tone: 'emerald' };
    }
    if (id.includes('template') || id.includes('starter')) {
      return { icon: LayoutTemplate, tone: 'indigo' };
    }
    if (id.includes('article') || id.includes('document') || id.includes('editorial') || id.includes('doc')) {
      return { icon: FileText, tone: 'blue' };
    }
    if (id.includes('note') || id.includes('card') || id.includes('canvas') || id.includes('board')) {
      return { icon: LayoutGrid, tone: 'violet' };
    }
    if (id.includes('deck') || id.includes('slide') || id.includes('presentation')) {
      return { icon: Presentation, tone: 'rose' };
    }
    if (id.includes('connector') || id.includes('mcp') || id.includes('bridge')) {
      return { icon: Plug, tone: 'cyan' };
    }
  }
  return { icon: Puzzle, tone: 'neutral' };
}

export interface ExtensionVisualIconProps {
  extensionId?: string | null;
  category?: string | null;
  className?: string;
  badged?: boolean;
  size?: 'sm' | 'md';
}

export function ExtensionVisualIcon({
  extensionId,
  category,
  className,
  badged = false,
  size = 'sm',
}: ExtensionVisualIconProps) {
  return renderSemanticIcon(resolveExtensionVisual(extensionId, category), { badged, size, className });
}

// ── Semantic Status Indicators ──────────────────────────────────────────────

export function resolveStatusVisual(status: string | null | undefined): SemanticVisualDescriptor {
  const s = normalizeToken(status);
  switch (s) {
    case 'ready':
    case 'active':
    case 'enabled':
    case 'healthy':
    case 'dependencies_satisfied':
    case 'approved':
    case 'completed':
    case 'verified':
    case 'ok':
      return { icon: CheckCircle2, tone: 'emerald' };

    case 'pending':
    case 'draft':
    case 'awaiting_approval':
    case 'allocating':
    case 'hydrating':
    case 'hibernating':
    case 'hibernated':
      return { icon: Clock, tone: 'amber' };

    case 'requires_config_or_approval':
    case 'degraded':
    case 'draining':
    case 'stale':
    case 'warning':
      return { icon: AlertTriangle, tone: 'amber' };

    case 'discoverable':
    case 'available':
    case 'info':
      return { icon: CircleDashed, tone: 'blue' };

    case 'frozen':
    case 'budget_frozen':
      return { icon: Snowflake, tone: 'cyan' };

    case 'suspended':
    case 'paused':
      return { icon: PauseCircle, tone: 'rose' };

    case 'revoked':
    case 'disabled':
    case 'archived':
    case 'rejected':
    case 'cancelled':
      return { icon: Ban, tone: 'rose' };

    case 'unavailable':
    case 'temporarily_unavailable':
    case 'error':
    case 'failed':
    case 'unhealthy':
    case 'workspace_lost':
      return { icon: XCircle, tone: 'rose' };

    default:
      return { icon: CircleDashed, tone: 'neutral' };
  }
}

export interface StatusBadgeIconProps {
  status: string | null | undefined;
  className?: string;
}

export function StatusBadgeIcon({ status, className }: StatusBadgeIconProps) {
  const visual = resolveStatusVisual(status);
  const Icon = visual.icon;
  return (
    <Icon
      className={cn('size-3.5 shrink-0', SEMANTIC_TONE_ICON_CLASSES[visual.tone], className)}
      aria-hidden="true"
    />
  );
}

// ── Control Plane & Studio Section Icons ────────────────────────────────────

export type AdminSectionKey =
  | 'tenants'
  | 'capabilities'
  | 'providers'
  | 'models'
  | 'routing'
  | 'rbac'
  | 'budget'
  | 'audit'
  | 'grants'
  | 'modules'
  | 'sandboxes'
  | 'preview'
  | 'storage'
  | 'mcp'
  | 'applications'
  | 'projects'
  | 'library'
  | 'security'
  | 'watermark'
  | 'share';

const ADMIN_SECTION_VISUALS: Readonly<Record<AdminSectionKey, SemanticVisualDescriptor>> = {
  tenants: { icon: Building2, tone: 'blue' },
  capabilities: { icon: Sliders, tone: 'indigo' },
  providers: { icon: Cloud, tone: 'cyan' },
  models: { icon: Cpu, tone: 'violet' },
  routing: { icon: Route, tone: 'blue' },
  rbac: { icon: Shield, tone: 'emerald' },
  budget: { icon: Gauge, tone: 'amber' },
  audit: { icon: FileSearch, tone: 'indigo' },
  grants: { icon: KeyRound, tone: 'amber' },
  modules: { icon: Blocks, tone: 'emerald' },
  sandboxes: { icon: Boxes, tone: 'violet' },
  preview: { icon: Eye, tone: 'blue' },
  storage: { icon: Database, tone: 'cyan' },
  mcp: { icon: Plug, tone: 'violet' },
  applications: { icon: AppWindow, tone: 'blue' },
  projects: { icon: FolderKanban, tone: 'indigo' },
  library: { icon: FolderArchive, tone: 'amber' },
  security: { icon: ShieldCheck, tone: 'emerald' },
  watermark: { icon: Fingerprint, tone: 'rose' },
  share: { icon: Share2, tone: 'cyan' },
};

export function resolveAdminSectionVisual(section: string | null | undefined): SemanticVisualDescriptor {
  const key = normalizeToken(section) as AdminSectionKey;
  return ADMIN_SECTION_VISUALS[key] ?? { icon: Settings2, tone: 'neutral' };
}

export interface AdminSectionIconProps {
  section: AdminSectionKey | (string & {});
  className?: string;
  badged?: boolean;
  size?: 'sm' | 'md';
}

export function AdminSectionIcon({
  section,
  className,
  badged = false,
  size = 'md',
}: AdminSectionIconProps) {
  return renderSemanticIcon(resolveAdminSectionVisual(section), { badged, size, className });
}
