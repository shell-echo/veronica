'use client';

import { useState } from 'react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { formatTokenCount, usageDisplay, type Insight, type LiveUsage, type Usage } from '@/lib/workspace/contextInsights';

const labels = {
  files: ['文件读取', 'File reads'], skills: ['技能结果', 'Skill results'],
  system: ['系统指令', 'System'], schemas: ['工具定义', 'Tool definitions'], user: ['用户消息', 'User'],
  assistant: ['助手回复', 'Assistant'], tool: ['工具输出', 'Tool results'], summary: ['历史摘要', 'Summary'],
  manual: ['手动压缩', 'Manual'], automatic: ['自动压缩', 'Automatic'], overflow: ['溢出恢复', 'Overflow recovery'],
  summarized: ['汇总', 'Summarized'], reduced: ['精简', 'Reduced'], truncated: ['截断', 'Truncated'], retained: ['保留', 'Retained'],
};
const colors = ['bg-indigo-500', 'bg-cyan-500', 'bg-emerald-500', 'bg-amber-500', 'bg-rose-400', 'bg-violet-400', 'bg-blue-500', 'bg-fuchsia-400'];
const fmt = (n: number) => n.toLocaleString('en-US');
type Message = { entry_id?: string; role: string; content: string; tool_name?: string; tool_call_id?: string;
  tool_calls?: Array<{call_id?: string; name?: string}> };

function toolLabel(messages: Message[], index: number) {
  const msg = messages[index];
  if (msg?.role !== 'tool') return '';
  if (msg.tool_name) return msg.tool_name;
  let i = index - 1;
  while (i >= 0 && messages[i].role === 'tool') i--;
  return messages[i]?.tool_calls?.find(tc => tc.call_id === msg.tool_call_id)?.name ?? '';
}

export function TurnMeter({ live, usage }: { live?: LiveUsage; usage?: Usage | null }) {
  const zh = useI18n().locale === 'zh-CN';
  const data = live ? usageDisplay(live) : usage;
  if (!data) return null;
  const estimated = live && 'estimated' in data && data.estimated;
  const calls = live?.settled.calls ?? usage?.calls ?? 0;
  const hint = [
    zh ? `${calls} 次调用已结算` : `${calls} settled calls`,
    estimated ? (zh ? '当前输入与可见输出为估算值' : 'Current input and visible output are estimates') : '',
    live?.status === 'interrupted' ? (zh ? '已中断，仅含已收到的回执' : 'Interrupted, received usage only') : '',
  ].filter(Boolean).join(' · ');
  return (
    <div title={hint} className="mt-1 flex flex-nowrap items-center gap-x-2 overflow-x-auto whitespace-nowrap border-t sm:gap-x-3 border-border/60 pt-2 text-[11px] tabular-nums text-muted-foreground">
      <span className="inline-flex items-center gap-1 font-medium">
        Tokens{estimated ? ' ≈' : ''}
      </span>
      {calls === 0 && !estimated
        ? <span>{live?.status === 'running' ? (zh ? '统计中' : 'Collecting') : (zh ? '未返回用量' : 'Unavailable')}</span>
        : <>
            <span>{zh ? '输入' : 'Input'}: {formatTokenCount(data.input)}</span>
            <span>{zh ? '输出' : 'Output'}: {formatTokenCount(data.output)}</span>
            <span className="font-medium">{zh ? '总计' : 'Total'}: {formatTokenCount(data.total)}</span>
          </>}
    </div>
  );
}

export function Breakdown({ categories, available }: { categories: Record<string, number>; available: number }) {
  const zh = useI18n().locale === 'zh-CN';
  const parts = Object.entries(categories).filter(([, n]) => n > 0);
  const total = parts.reduce((sum, [, n]) => sum + n, 0);
  return <div className="space-y-2 text-[11px] tabular-nums">
    <div className="flex h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
      {parts.map(([k, n], i) => <div key={k} className={colors[i]} style={{width: (100*n/Math.max(total, available))+'%'}} />)}
    </div>
    <div className="grid grid-cols-2 gap-x-4 gap-y-1.5">
      {parts.map(([k,n], i) => <div key={k} className="flex items-center gap-1.5">
        <span className={'size-2 rounded-sm '+colors[i]} />{labels[k as keyof typeof labels]?.[zh ? 0 : 1] ?? k}
        <span className="ml-auto">{fmt(n)}</span>
      </div>)}
    </div>
    <p className="text-muted-foreground">{zh ? '按当前输入估算，未计入未加载的工具定义。可用' : 'Estimated input excluding unloaded tools. Free'} {fmt(Math.max(0,available-total))}</p>
  </div>;
}

export function CompressionDetails({ event, messages, reuse }: {
  event: Insight; messages: Message[]; reuse?: (text: string) => void;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const [open, setOpen] = useState(false);
  const name = (k: string) => labels[k as keyof typeof labels]?.[zh ? 0 : 1] ?? k;
  const changes = event.counts.summarized + event.counts.reduced + event.counts.truncated;
  return <details onToggle={e => setOpen(e.currentTarget.open)} className="rounded-lg border bg-muted/20 p-2 text-[11px] leading-5 tabular-nums">
    <summary className="cursor-pointer font-medium">{name(event.trigger)} · {event.tier.split('_')[0]} · ≈ {fmt(event.before)} → {fmt(event.after)} tokens</summary>
    {event.after >= event.before && <p className="text-amber-600">{zh ? '预计不会节省上下文空间' : 'No estimated space savings'}</p>}
    {open && <>
    <div className="mt-1 flex flex-wrap gap-x-3 text-muted-foreground">
      {Object.entries(event.counts).map(([key,n]) => <span key={key}>{name(key)} {n}</span>)}
    </div>
    <p className="text-muted-foreground">{event.created_at && new Date(event.created_at).toLocaleString(zh ? 'zh-CN' : 'en-US')} · {event.mode === 'llm' ? (zh ? '模型摘要' : 'Model summary') : (zh ? '规则处理' : 'Rule-based')}</p>
    {event.trigger === 'overflow' && <p className="text-amber-600">{zh ? '紧急压缩可能丢失细节' : 'Emergency compression can omit details'}</p>}
    <div className="max-h-56 overflow-auto">
      {event.items.map((item, i) => {
        const refs = item.entries ?? (item.entry_id ? [item.entry_id] : []);
        const indices = refs.map(id => messages.findIndex(m => m.entry_id === id)).filter(n => n >= 0);
        const title = <>
          {indices.map(n => '#' + (n + 1)).join(', ')} {name(item.role)} {toolLabel(messages, indices[0])}
          {' · '}{name(item.action)} · ≈ {fmt(item.before)}{item.after !== null ? ' → ' + fmt(item.after) : ''}
        </>;
        const readable = indices.map(n => messages[n]).filter(msg =>
          ['user', 'assistant'].includes(msg.role) && msg.role === item.role && msg.content);
        return readable.length ? <details key={i}>
          <summary className="cursor-pointer">{title}</summary>
          {readable.map(msg => <div key={msg.entry_id}>
            <pre className="max-h-32 overflow-auto whitespace-pre-wrap break-words rounded bg-background p-2">{msg.content}</pre>
            {reuse && msg.role === 'user' && <button type="button" className="text-primary underline" onClick={() => reuse(msg.content)}>{zh ? '引用到输入框' : 'Quote in composer'}</button>}
          </div>)}
        </details> : <div key={i}>{title}</div>;
      })}
      {changes > event.items.length && <p>{zh ? '另有' : 'Additional changes'} {changes-event.items.length}</p>}
    </div>
    </>}
  </details>;
}
