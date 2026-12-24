'use client';

import { Download, Eye, FileCheck2 } from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { deliveryPath, deliveryReceipt, deliveryStates, type Delivery } from '@/lib/workspace/artifacts';

export function ArtifactDeliveryCard({ file, session, onPreview }: {
  file: Delivery; session: string; onPreview: () => void;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const proof = deliveryReceipt(file);
  const state = deliveryStates(file);
  const available = state.downloadable;
  const labels = [
    zh ? '已生成' : 'Generated',
    zh ? (state.structural ? '结构验收通过' : '结构验收失败') : 'Structure · ' + file.acceptance,
    zh ? (state.visual === null ? '视觉未验收' : state.visual ? '视觉验收通过' : '视觉待修正')
       : (state.visual === null ? 'Visual unchecked' : state.visual ? 'Visual passed' : 'Visual issues'),
    zh ? (available ? '当前允许下载' : '当前无法下载') : (available ? 'Download allowed' : 'Download unavailable'),
  ];
  return (
    <article className="flex flex-wrap items-center gap-3 rounded-xl border bg-background px-3 py-3 shadow-sm">
      <FileCheck2 className="size-4 shrink-0 text-muted-foreground" />
      <div className="min-w-0 flex-1 basis-40">
        <p className="truncate font-medium" title={file.filename}>{file.filename} {file.alias && <code>{file.alias}</code>}</p>
        {file.description && <p className="line-clamp-2 text-xs">{file.description}</p>}
        <p className="break-words text-xs text-muted-foreground">
          {file.media_type} · {file.byte_length.toLocaleString()} B
        </p>
        <ul className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs">
          {labels.map((label, i) => <li key={i}>{label}</li>)}
        </ul>
        {proof && <details className="break-all text-xs">
          <summary className="cursor-pointer">{proof.alias} {zh ? '文件读取凭据' : 'File read receipt'}</summary>
          <p>{proof.operation} · {proof.rule_version} · {zh ? '退出码' : 'Exit code'} {proof.exit_code}</p>
          <p>{proof.execution_id} / {proof.tool_call_id}</p>
          <p>{proof.revision_id}</p>
          <p>{proof.input_digest} → {proof.output_digest}</p>
        </details>}
      </div>
      {available && <div className="flex gap-3 text-xs">
        <button className="inline-flex items-center gap-1 hover:underline" onClick={onPreview}>
          <Eye className="size-3.5" />{zh ? '预览' : 'Preview'}
        </button>
        <a className="inline-flex items-center gap-1 font-medium hover:underline"
           href={deliveryPath(session, file.revision_id, 'content')} download={file.filename}>
          <Download className="size-3.5" />{zh ? '完整下载' : 'Download file'}
        </a>
      </div>}
    </article>
  );
}
