import React from 'react';
import type { ArtifactRenderer, StudioPlugin, WorkspaceSkill } from './registry';

interface CoursewareDeckPayload {
  courseTitle: string;
  audience?: string;
  duration?: string;
  objectives?: string[];
  slides?: Array<{
    title: string;
    keyPoints?: string[];
    activity?: string;
    speakerNote?: string;
  }>;
}

interface DramaStoryboardPayload {
  projectTitle: string;
  genre?: string;
  aspectRatio?: string;
  logline?: string;
  shots?: Array<{
    shot: string | number;
    duration?: string;
    framing?: string;
    visual: string;
    dialogue?: string;
    audio?: string;
  }>;
}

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

function safeObjects(v: unknown, limit: number): Array<Record<string, unknown>> {
  if (!Array.isArray(v)) return [];
  return v
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object' && !Array.isArray(item))
    .slice(0, limit);
}

const coursewareArtifactRenderer: ArtifactRenderer = {
  id: 'media.courseware-deck-renderer',
  languages: ['courseware-deck'],
  label: { en: 'Courseware Deck', 'zh-CN': '课件页卡预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.courseTitle === 'string' && obj.courseTitle.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const courseTitle = safeStr(data.courseTitle);
    const audience = safeStr(data.audience);
    const duration = safeStr(data.duration);
    const objectives = Array.isArray(data.objectives) ? data.objectives.map(safeStr).filter(Boolean).slice(0, 6) : [];
    const slides = safeObjects(data.slides, 20);
    return (
      <div className="space-y-3 p-3.5 text-xs">
        <div className="rounded-xl border border-sky-500/25 bg-sky-500/10 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-sky-700 dark:text-sky-300">
              {locale === 'zh-CN' ? '互动教学课件' : 'Interactive Courseware'}
            </span>
            {(audience || duration) && (
              <span className="font-mono text-[10px] text-muted-foreground">
                {[audience, duration].filter(Boolean).join(' · ')}
              </span>
            )}
          </div>
          <h4 className="mt-1 text-sm font-semibold text-foreground">{courseTitle}</h4>
          {objectives.length > 0 && (
            <ul className="mt-2 list-disc space-y-0.5 pl-4 text-[11px] text-foreground/85">
              {objectives.map((o, idx) => (
                <li key={idx}>{o}</li>
              ))}
            </ul>
          )}
        </div>

        <div className="space-y-2">
          {slides.map((sl, idx) => {
            const slTitle = safeStr(sl.title);
            const keyPoints = Array.isArray(sl.keyPoints) ? sl.keyPoints.map(safeStr).filter(Boolean).slice(0, 6) : [];
            const activity = safeStr(sl.activity);
            return (
              <div key={idx} className="rounded-lg border bg-background p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[10px] text-muted-foreground">SLIDE {idx + 1}</span>
                  <span className="font-medium text-foreground">{slTitle}</span>
                </div>
                {keyPoints.length > 0 && (
                  <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-[11px] text-muted-foreground">
                    {keyPoints.map((kp, ki) => (
                      <li key={ki}>{kp}</li>
                    ))}
                  </ul>
                )}
                {activity && (
                  <div className="mt-2 rounded-md border border-amber-500/25 bg-amber-500/10 px-2 py-1 text-[11px] text-amber-800 dark:text-amber-200">
                    {locale === 'zh-CN' ? '课堂互动：' : 'Activity: '}
                    {activity}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    );
  },
};

const dramaStoryboardRenderer: ArtifactRenderer = {
  id: 'media.drama-storyboard-renderer',
  languages: ['drama-storyboard'],
  label: { en: 'Storyboard Sheet', 'zh-CN': '短剧分镜脚本表' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.projectTitle === 'string' && obj.projectTitle.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const projectTitle = safeStr(data.projectTitle);
    const genre = safeStr(data.genre);
    const aspectRatio = safeStr(data.aspectRatio);
    const logline = safeStr(data.logline);
    const shots = safeObjects(data.shots, 24);
    return (
      <div className="space-y-3 p-3.5 text-xs">
        <div className="rounded-xl border border-violet-500/25 bg-violet-500/10 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-violet-700 dark:text-violet-300">
              {locale === 'zh-CN' ? '短剧分镜脚本' : 'Short-Drama Storyboard'}
            </span>
            <span className="font-mono text-[10px] text-muted-foreground">
              {[genre, aspectRatio].filter(Boolean).join(' · ')}
            </span>
          </div>
          <h4 className="mt-1 text-sm font-semibold text-foreground">{projectTitle}</h4>
          {logline && <p className="mt-1 text-[11px] text-muted-foreground">{logline}</p>}
        </div>

        <div className="space-y-2">
          {shots.map((sh, idx) => {
            const shotLabel = safeStr(sh.shot) || String(idx + 1);
            const framing = safeStr(sh.framing);
            const duration = safeStr(sh.duration);
            const visual = safeStr(sh.visual);
            const dialogue = safeStr(sh.dialogue);
            const audio = safeStr(sh.audio);
            return (
              <div key={idx} className="rounded-lg border bg-background p-2.5">
                <div className="flex flex-wrap items-center justify-between gap-1.5 border-b pb-1.5">
                  <span className="font-mono text-[11px] font-semibold text-foreground">#{shotLabel}</span>
                  <div className="flex flex-wrap gap-1 font-mono text-[10px] text-muted-foreground">
                    {framing && <span className="rounded bg-muted px-1.5 py-0.5">{framing}</span>}
                    {duration && <span className="rounded bg-muted px-1.5 py-0.5">{duration}</span>}
                  </div>
                </div>
                <div className="mt-1.5 text-[11px] text-foreground">{visual}</div>
                {dialogue && (
                  <div className="mt-1 text-[11px] italic text-foreground/85">
                    {locale === 'zh-CN' ? '台词：' : 'VO/Line: '}
                    {dialogue}
                  </div>
                )}
                {audio && <div className="mt-1 font-mono text-[10px] text-muted-foreground">SFX/BGM: {audio}</div>}
              </div>
            );
          })}
        </div>
      </div>
    );
  },
};

const coursewareSkill: WorkspaceSkill = {
  id: 'skill.edu.courseware',
  name: { en: 'Interactive Courseware', 'zh-CN': '互动课件设计' },
  description: {
    en: 'Design structured teaching decks with learning goals, slide outlines, classroom activities, and quizzes.',
    'zh-CN': '系统化设计教学课件大纲、学习目标、逐页知识点与课堂互动题，支持右侧课件页卡预览。',
  },
  category: 'education',
  slashCommand: '/courseware',
  intentKeywords: ['课件', '教案', '讲义', 'ppt', '课程设计', 'slide', 'courseware', 'lesson'],
  routingHint: { taskTag: 'deep_analysis', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding'],
  starterPrompts: [
    {
      en: 'Design a 45-minute interactive lesson deck introducing neural networks to high school students.',
      'zh-CN': '设计一份 45 分钟高中 AI 启蒙互动课件：从生活例子理解大模型原理。',
    },
  ],
  intakeQuestions: [
    {
      id: 'audience',
      label: { en: 'Learner Level', 'zh-CN': '授课对象' },
      options: [
        { value: 'k12', label: { en: 'K-12 / High School', 'zh-CN': '中小学/高中' } },
        { value: 'university', label: { en: 'University', 'zh-CN': '高校/研究生' } },
        { value: 'enterprise', label: { en: 'Enterprise Training', 'zh-CN': '企业内训' } },
      ],
    },
    {
      id: 'interaction',
      label: { en: 'Classroom Activity', 'zh-CN': '互动形式' },
      options: [
        { value: 'quiz', label: { en: 'Quick Quiz', 'zh-CN': '随堂测验' } },
        { value: 'group-lab', label: { en: 'Hands-on Lab', 'zh-CN': '分组演练' } },
        { value: 'case-debate', label: { en: 'Case Discussion', 'zh-CN': '案例讨论' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Add 5 multiple-choice quiz questions with explanations', 'zh-CN': '补充 5 道随堂选择题与解析' },
    { en: 'Generate teacher speaker notes for every slide', 'zh-CN': '为每一页补充讲师逐字稿备注' },
  ],
  outputHint:
    'Provide a concise teaching overview plus a structured ```courseware-deck JSON block (`{"courseTitle","audience","duration","objectives":[],"slides":[{"title","keyPoints":[],"activity","speakerNote"}]}`) and an optional ```veronica-followup JSON block.',
};

const dramaSkill: WorkspaceSkill = {
  id: 'skill.video.drama',
  name: { en: 'Short-Drama Storyboard', 'zh-CN': '短剧分镜与视频脚本' },
  description: {
    en: 'Break down high-retention short drama episodes into paced shot tables with framing, dialogue, and audio cues.',
    'zh-CN': '生成高留存短剧分集剧情与逐镜分镜表（景别、时长、画面动作、台词与音效），支持右侧分镜表预览。',
  },
  category: 'video',
  slashCommand: '/drama',
  intentKeywords: ['短剧', '分镜', '剧本', '视频脚本', '剪辑', 'storyboard', 'video', 'script', 'reel'],
  routingHint: { taskTag: 'deep_analysis', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding', 'desktop'],
  starterPrompts: [
    {
      en: 'Write a 60-second vertical suspense short-drama opening episode with a 3-second hook and 8-shot storyboard.',
      'zh-CN': '创作一集 60 秒竖屏悬疑反转短剧开篇，带前 3 秒黄金钩子与 8 镜完整分镜表。',
    },
  ],
  intakeQuestions: [
    {
      id: 'genre',
      label: { en: 'Genre', 'zh-CN': '短剧题材' },
      options: [
        { value: 'suspense-twist', label: { en: 'Suspense / Twist', 'zh-CN': '悬疑反转' } },
        { value: 'workplace-comedy', label: { en: 'Workplace Comedy', 'zh-CN': '职场轻喜剧' } },
        { value: 'sci-fi', label: { en: 'Near-Future Sci-Fi', 'zh-CN': '近未来科幻' } },
      ],
    },
    {
      id: 'aspect',
      label: { en: 'Aspect Ratio', 'zh-CN': '画幅比例' },
      options: [
        { value: '9:16', label: { en: '9:16 Vertical', 'zh-CN': '9:16 竖屏短剧' } },
        { value: '16:9', label: { en: '16:9 Widescreen', 'zh-CN': '16:9 横屏电影感' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Sharpen the first 3-second opening hook', 'zh-CN': '强化前 3 秒黄金钩子冲突感' },
    { en: 'Export FFmpeg rough-cut timeline script', 'zh-CN': '生成对应的 FFmpeg 粗剪合成脚本' },
  ],
  outputHint:
    'Provide a brief episode beat summary plus a structured ```drama-storyboard JSON block (`{"projectTitle","genre","aspectRatio","logline","shots":[{"shot","duration","framing","visual","dialogue","audio"}]}`) and an optional ```veronica-followup JSON block.',
};

export const mediaCoursewarePlugin: StudioPlugin = {
  id: 'plugin.media-courseware',
  name: 'Courseware & Short-Drama Pack',
  description: 'Interactive courseware decks and short-drama storyboard skills with native preview renderers.',
  skills: [coursewareSkill, dramaSkill],
  artifactRenderers: [coursewareArtifactRenderer, dramaStoryboardRenderer],
};
