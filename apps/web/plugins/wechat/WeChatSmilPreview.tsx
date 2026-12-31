import React, { useMemo } from 'react';
import { ChevronLeft, MoreHorizontal } from 'lucide-react';
import { CompilerOnlyScriptlessFrame } from '@/components/workspace/CompilerOnlyScriptlessFrame';
import {
  AutoFitDeviceViewport,
  DesktopBrowserFrame,
  PhoneDeviceFrame,
  PreviewDotGridStage,
} from '@/components/workspace/PreviewDeviceFrames';
import { createCompiledScriptlessFragment } from '@/lib/workspace/compilerOutputGuard';
import {
  WECHAT_AUTHENTIC_FONT_STACK,
  resolveWeChatChromePalette,
  type WeChatViewportMode,
} from './previewChromeModel';
import { WECHAT_TRACK2_POLICY } from './validator';

/**
 * Thin WeChat SMIL preview wrapper built on Veronica's shared Track 2
 * `CompilerOnlyScriptlessFrame` + `PreviewDeviceFrames` primitives (`CAP-05`).
 */
export function WeChatSmilPreview({
  compiledHtml,
  darkMode,
  viewportWidth,
  title,
  zh,
  fillViewport = true,
}: {
  compiledHtml: string;
  darkMode: boolean;
  viewportWidth: number;
  title: string;
  zh: boolean;
  fillViewport?: boolean;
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
    const pad = viewportMode === 'pc' ? '24px 36px' : '12px 14px';
    const darkCss = darkMode
      ? 'html,body{background:#191919;color:#d6d6d6;}body>section{background-color:#191919;color:#d6d6d6;}'
      : 'html,body{background:#ffffff;color:#191919;}';
    return `html,body{margin:0;padding:${pad};background:${bg};color:${fg};font-size:15.5px;line-height:1.75;font-family:"mp-quote",${WECHAT_AUTHENTIC_FONT_STACK};}${darkCss}*{box-sizing:border-box;}svg{max-width:100%;height:auto;display:block;}`;
  }, [darkMode, viewportMode]);

  const smilDisclaimer = zh
    ? '浏览器内置安全帧直接运行编译后的微信原生 SVG 互动（无需启动外部代码沙箱；点击翻卡/抽屉/选项即可测试，最终效果以微信 iOS/Android 真机为准）'
    : 'Browser-native zero-script preview of compiled WeChat SVG SMIL (no external code sandbox required; click cards to test; verify final behavior on iOS/Android WeChat)';

  const smilFrame = (
    <CompilerOnlyScriptlessFrame
      fragment={fragment}
      policy={WECHAT_TRACK2_POLICY}
      wrapperCss={wrapperCss}
      viewportWidth={viewportWidth}
      title={title || 'WeChat SMIL Preview'}
      frameless
      fillHeight
      blockedTitle={
        zh
          ? 'SVG 互动安全核验拦截：当前编译产物未通过属性白名单校验'
          : 'SVG safety gate blocked preview: disallowed attribute or scheme'
      }
    />
  );

  return (
    <PreviewDotGridStage
      darkMode={darkMode}
      fillViewport={fillViewport}
      topSlot={
        <div
          style={{ color: chrome.mutedColor }}
          className="flex w-full max-w-[1040px] min-w-0 items-center justify-between gap-2 px-1 text-[11px]"
        >
          <span className="truncate font-medium tabular-nums">
            {viewportMode === 'mobile'
              ? zh
                ? '手机 375px · 微信原生 SVG 互动核验'
                : 'Mobile 375px · WeChat Native SVG Check'
              : zh
                ? 'PC 677px · 微信原生 SVG 互动核验'
                : 'PC 677px · WeChat Native SVG Check'}
          </span>
          <span className="shrink-0 font-mono text-[10px]">
            {darkMode ? (zh ? '暗黑 #191919' : 'Dark #191919') : zh ? '浅色 #ffffff' : 'Light #ffffff'}
          </span>
        </div>
      }
      bottomSlot={
        <p className="max-w-[680px] text-center text-[10.5px] leading-relaxed text-muted-foreground">
          {smilDisclaimer}
        </p>
      }
    >
      {viewportMode === 'mobile' ? (
        <AutoFitDeviceViewport
          naturalWidth={395}
          naturalHeight={760}
          minScale={0.42}
          fitAxis={fillViewport ? 'both' : 'width'}
          locale={zh ? 'zh-CN' : 'en'}
          darkMode={darkMode}
          dataTestId="wechat-smil-mobile-autofit"
        >
          <PhoneDeviceFrame
            darkMode={darkMode}
            screenBg={chrome.sheetBg}
            statusBarFg={chrome.statusBarFg}
            screenWidthPx={375}
            fillContainer
            scrollableBody={false}
            topBar={
              <div
                style={{
                  borderColor: chrome.hairline,
                  color: chrome.statusBarFg,
                  backgroundColor: chrome.sheetBg,
                }}
                className="flex h-[42px] items-center justify-between border-b px-3.5 select-none"
              >
                <ChevronLeft className="size-5 stroke-[2] opacity-85" />
                <span
                  style={{ color: chrome.titleColor }}
                  className="truncate text-[14px] font-semibold"
                >
                  {zh ? '公众号 SVG 互动核验' : 'WeChat SVG Check'}
                </span>
                <MoreHorizontal className="size-5 stroke-[2] opacity-85" />
              </div>
            }
          >
            <div className="flex h-full min-h-0 flex-col">{smilFrame}</div>
          </PhoneDeviceFrame>
        </AutoFitDeviceViewport>
      ) : (
        <AutoFitDeviceViewport
          naturalWidth={980}
          naturalHeight={660}
          minScale={0.38}
          fitAxis={fillViewport ? 'both' : 'width'}
          locale={zh ? 'zh-CN' : 'en'}
          darkMode={darkMode}
          dataTestId="wechat-smil-pc-autofit"
        >
          <DesktopBrowserFrame
            urlLabel="mp.weixin.qq.com"
            darkMode={darkMode}
            fillContainer
          >
            <div
              style={{ backgroundColor: chrome.sheetBg }}
              className="mx-auto flex h-full min-h-0 w-full max-w-[720px] flex-col"
            >
              {smilFrame}
            </div>
          </DesktopBrowserFrame>
        </AutoFitDeviceViewport>
      )}
    </PreviewDotGridStage>
  );
}
