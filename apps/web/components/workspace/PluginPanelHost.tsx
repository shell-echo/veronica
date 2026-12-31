import React, { Component, type ErrorInfo, type ReactNode } from 'react';
import { AlertTriangle, RotateCcw } from 'lucide-react';
import type { StudioLocale, WorkspaceInspectorPanel, WorkspaceSkill } from '@/plugins/registry';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import type { StudioPluginHost } from '@/lib/workspace/studioPluginHost';

interface PluginPanelRendererProps {
  panel: WorkspaceInspectorPanel;
  sessionId: string;
  activeSkill: WorkspaceSkill | null;
  locale: StudioLocale;
  liveArtifacts?: readonly LiveArtifactSnapshot[];
  host?: StudioPluginHost;
}

/**
 * Dedicated child component invoking `panel.render(...)` inside its own render scope
 * so a surrounding React Error Boundary catches render-time exceptions per panel (P2-09).
 * Memoized so unrelated streaming text deltas in WorkspaceClient never force plugin
 * preview panels to re-render when their filtered `liveArtifacts` and `host` are unchanged.
 */
export const PluginPanelRenderer = React.memo(function PluginPanelRenderer({
  panel,
  sessionId,
  activeSkill,
  locale,
  liveArtifacts,
  host,
}: PluginPanelRendererProps) {
  return <>{panel.render({ sessionId, activeSkill, locale, liveArtifacts, host })}</>;
});

export interface PluginPanelErrorBoundaryProps {
  panelId: string;
  resetKey: string;
  locale: StudioLocale;
  children: ReactNode;
}

interface PluginPanelErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

export class PluginPanelErrorBoundary extends Component<
  PluginPanelErrorBoundaryProps,
  PluginPanelErrorBoundaryState
> {
  state: PluginPanelErrorBoundaryState = { hasError: false, errorMessage: '' };

  static getDerivedStateFromError(error: unknown): PluginPanelErrorBoundaryState {
    const msg = error instanceof Error && error.message ? error.message : 'panel-render-error';
    return { hasError: true, errorMessage: msg };
  }

  componentDidCatch(_error: unknown, _info: ErrorInfo): void {
    // Isolated per-panel fault boundary; prevent bubbling to WorkspaceClient
  }

  componentDidUpdate(prevProps: PluginPanelErrorBoundaryProps): void {
    if (this.state.hasError && prevProps.resetKey !== this.props.resetKey) {
      this.setState({ hasError: false, errorMessage: '' });
    }
  }

  private handleRetry = (): void => {
    this.setState({ hasError: false, errorMessage: '' });
  };

  render(): ReactNode {
    if (this.state.hasError) {
      const zh = this.props.locale === 'zh-CN';
      return (
        <div
          role="alert"
          data-testid={`plugin-panel-error-${this.props.panelId}`}
          className="rounded-lg border border-destructive/35 bg-destructive/5 p-3 text-xs text-destructive"
        >
          <div className="flex items-center gap-1.5 font-medium">
            <AlertTriangle className="size-3.5 shrink-0" />
            <span>
              {zh
                ? `扩展面板「${this.props.panelId}」渲染异常`
                : `Extension panel "${this.props.panelId}" failed to render`}
            </span>
          </div>
          {this.state.errorMessage && (
            <p className="mt-1 break-words font-mono text-[10.5px] opacity-80">
              {this.state.errorMessage}
            </p>
          )}
          <button
            type="button"
            onClick={this.handleRetry}
            className="mt-2 inline-flex h-7 items-center gap-1 rounded border border-destructive/40 bg-background px-2 text-[11px] font-medium text-foreground hover:bg-accent"
          >
            <RotateCcw className="size-3" />
            {zh ? '重试渲染' : 'Retry'}
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
