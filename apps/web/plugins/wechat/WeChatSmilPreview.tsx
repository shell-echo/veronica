'use client';

import React, { useMemo } from 'react';
import { CompilerOnlyScriptlessFrame } from '@/components/workspace/CompilerOnlyScriptlessFrame';
import { createCompiledScriptlessFragment } from '@/lib/workspace/compilerOutputGuard';
import { WECHAT_TRACK2_POLICY } from './validator';

/**
 * Thin WeChat SMIL preview wrapper built on Veronica's shared Track 2
 * `CompilerOnlyScriptlessFrame` primitive.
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
    const fg = darkMode ? '#e5e5e5' : '#191919';
    const darkCss = darkMode
      ? 'html,body{background:#191919;color:#e5e5e5;}body>section{background-color:#191919;color:#e5e5e5;}'
      : 'html,body{background:#ffffff;color:#191919;}';
    return `html,body{margin:0;padding:0;background:${bg};color:${fg};font-family:"mp-quote","PingFang SC",system-ui,-apple-system,BlinkMacSystemFont,"Helvetica Neue","Hiragino Sans GB","Microsoft YaHei UI","Microsoft YaHei",Arial,sans-serif;}${darkCss}*{box-sizing:border-box;}svg{max-width:100%;height:auto;display:block;}`;
  }, [darkMode]);

  return (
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
  );
}
