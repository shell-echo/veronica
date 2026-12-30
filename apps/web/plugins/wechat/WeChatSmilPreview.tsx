'use client';

import React, { useMemo } from 'react';
import { CompilerOnlyScriptlessFrame } from '@/components/workspace/CompilerOnlyScriptlessFrame';
import { createCompiledScriptlessFragment } from '@/lib/workspace/compilerOutputGuard';
import {
  WECHAT_AUTHENTIC_FONT_STACK,
  resolveWeChatChromePalette,
  type WeChatViewportMode,
} from './previewChromeModel';
import { WECHAT_TRACK2_POLICY } from './validator';

/**
 * Thin WeChat SMIL preview wrapper built on Veronica's shared Track 2
 * `CompilerOnlyScriptlessFrame` primitive (`CAP-05`).
 */
export function WeChatSmilPreview({
  compiledHtml,
  darkMode,
  viewportWidth,
  title,
  zh,
}: {
  compiledHtml: string;
  darkMode: boolean;
  viewportWidth: number;
  title: string;
  zh: boolean;
}) {
  const viewportMode: WeChatViewportMode = viewportWidth <= 420 ? 'mobile' : 'pc';
  const chrome = useMemo(() => resolveWeChatChromePalette(darkMode), [darkMode]);

  const fragment = useMemo(
    () =>
      createCompiledScriptlessFragment({
        compilerId: 'wechat-article-compiler',
        compilerVersion: '1.0.0',
        html: compiledHtml,
      }),
    [compiledHtml],
  );

  const wrapperCss = useMemo(() => {
    const bg = darkMode ? '#191919' : '#ffffff';
    const fg = darkMode ? '#d6d6d6' : '#191919';
    const pad = viewportMode === 'pc' ? '20px 26px' : '8px 4px';
    const darkCss = darkMode
      ? 'html,body{background:#191919;color:#d6d6d6;}body>section{background-color:#191919;color:#d6d6d6;}'
      : 'html,body{background:#ffffff;color:#191919;}';
    return `html,body{margin:0;padding:${pad};background:${bg};color:${fg};font-size:16px;line-height:1.75;font-family:"mp-quote",${WECHAT_AUTHENTIC_FONT_STACK};}${darkCss}*{box-sizing:border-box;}svg{max-width:100%;height:auto;display:block;}`;
  }, [darkMode, viewportMode]);

  return (
    <div
      style={{
        backgroundColor: viewportMode === 'pc' ? chrome.pcCanvasBg : chrome.mobileStageBg,
      }}
      className="flex flex-col items-center gap-2.5 rounded-xl px-3 py-4 transition-colors duration-200"
    >
      <div
        style={{ color: chrome.mutedColor }}
        className="flex w-full max-w-[677px] min-w-0 items-center justify-between gap-2 px-1 text-[11px]"
      >
        <span className="truncate font-medium tabular-nums">
          {viewportMode === 'mobile'
            ? zh
              ? '手机 375px · Track-2 无脚本 SMIL 终检'
              : 'Mobile 375px · Track-2 Scriptless SMIL Check'
            : zh
              ? 'PC 677px · Track-2 无脚本 SMIL 终检'
              : 'PC 677px · Track-2 Scriptless SMIL Check'}
        </span>
        <span className="shrink-0 font-mono text-[10px]">
          {darkMode ? (zh ? '暗黑 #191919' : 'Dark #191919') : zh ? '浅色 #ffffff' : 'Light #ffffff'}
        </span>
      </div>
      <CompilerOnlyScriptlessFrame
        fragment={fragment}
        policy={WECHAT_TRACK2_POLICY}
        wrapperCss={wrapperCss}
        viewportWidth={viewportWidth}
        title={title || 'WeChat SMIL Preview'}
        blockedTitle={
          zh
            ? 'SMIL 安全门禁拦截：当前编译产物未通过属性白名单校验'
            : 'SMIL safety gate blocked preview: disallowed attribute or scheme'
        }
        disclaimer={
          zh
            ? '无脚本隔离沙箱内直接运行编译后的微信原生 SVG SMIL（点击翻卡/抽屉/选项测试触发；最终效果以微信 iOS/Android 真机预览为准）'
            : 'Zero-script sandboxed iframe rendering compiled WeChat SVG SMIL (click cards to test; verify final behavior on iOS/Android WeChat)'
        }
      />
    </div>
  );
}
