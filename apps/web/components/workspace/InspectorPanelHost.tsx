import React, { useRef } from 'react';
import { Wrench } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { BranchTreeGraph, type BranchTreeEntry } from '@/components/workspace/BranchTreeGraph';
import { PluginPanelErrorBoundary, PluginPanelRenderer } from '@/components/workspace/PluginPanelHost';
import { type MountedKeepAlivePanel } from '@/lib/workspace/inspectorPanels';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import {
  buildPluginPanelRenderInput,
  type StudioPluginHost,
} from '@/lib/workspace/studioPluginHost';
import { formatToolResultHuman, getToolDisplayName } from '@/lib/workspace/toolPresentation';
import { cn } from '@/lib/utils';
import {
  buildInspectorKeepAliveKey,
  resolveLocalizedText,
  resolveToolResultRenderer,
  type StudioConfig,
  type StudioLocale,
  type WorkspaceInspectorPanel,
  type WorkspaceSkill,
} from '@/plugins/registry';

export interface InspectorToolCard {
  id: string;
  toolName: string;
  status: 'calling' | 'done' | 'ok' | 'error' | 'approved' | 'rejected';
  payload: unknown;
}

export interface InspectorPanelHostProps {
  effectiveInspectorTab: string;
  displayToolCards: InspectorToolCard[];
  authorizedRendererConfig: StudioConfig;
  treeEntries: BranchTreeEntry[];
  activeLeafId: string | null;
  treeVersion: number;
  canExecute: boolean;
  selectedSessionId: string;
  onSwitchBranch: (entryId: string | null) => void;
  authorizedPluginPanels: WorkspaceInspectorPanel[];
  mountedKeepAlivePanels: MountedKeepAlivePanel[];
  tenantId: string;
  principalId: string;
  appId?: string;
  currentBindingRev: number;
  authGen: number;
  currentSessionErased: boolean;
  activeSkill: WorkspaceSkill | null;
  liveArtifacts?: readonly LiveArtifactSnapshot[];
  pluginHost?: StudioPluginHost;
  locale: StudioLocale;
  labels: {
    noTools: string;
    statusCalling: string;
    statusError: string;
    statusSuccess: string;
    viewOutput: string;
    treeMeta: string;
    resetRoot: string;
  };
}

function stabilizePanelArtifacts(
  cache: Map<string, readonly LiveArtifactSnapshot[] | undefined>,
  panelId: string,
  next: readonly LiveArtifactSnapshot[] | undefined,
): readonly LiveArtifactSnapshot[] | undefined {
  const prev = cache.get(panelId);
  if (prev === next) return prev;
  if (
    prev &&
    next &&
    prev.length === next.length &&
    prev.every((item, idx) => item === next[idx])
  ) {
    return prev;
  }
  cache.set(panelId, next);
  return next;
}

/**
 * Cohesive Inspector sub-panel host for Tools, Branch Tree, and Authorized Plugin Panels
 * (extracted from WorkspaceClient — P2-01; preserves Wave 4A `PluginPanelErrorBoundary`
 * and live `bindingRev`/`authGen` keep-alive scope fencing).
 */
export const InspectorPanelHost = React.memo(function InspectorPanelHost({
  effectiveInspectorTab,
  displayToolCards,
  authorizedRendererConfig,
  treeEntries,
  activeLeafId,
  canExecute,
  selectedSessionId,
  onSwitchBranch,
  authorizedPluginPanels,
  mountedKeepAlivePanels,
  tenantId,
  principalId,
  appId = '',
  currentBindingRev,
  authGen,
  currentSessionErased,
  activeSkill,
  liveArtifacts = [],
  pluginHost,
  locale,
  labels,
}: InspectorPanelHostProps) {
  const stablePanelArtifactsRef = useRef<Map<string, readonly LiveArtifactSnapshot[] | undefined>>(
    new Map(),
  );
  return (
    <>
      {effectiveInspectorTab === 'tools' && (
        <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden p-3">
          <div className="space-y-2">
            {displayToolCards.length === 0 ? (
              <div className="rounded-lg border border-dashed p-5 text-center text-xs text-muted-foreground">
                {labels.noTools}
              </div>
            ) : (
              displayToolCards.map((card) => {
                const customRenderer = resolveToolResultRenderer(authorizedRendererConfig, card.toolName, card.payload);
                const human = formatToolResultHuman(card.toolName, card.payload, locale);
                const badgeText =
                  card.status === 'calling'
                    ? labels.statusCalling
                    : card.status === 'rejected' || card.status === 'error'
                      ? labels.statusError
                      : labels.statusSuccess;
                return (
                  <div key={card.id}>
                    {customRenderer ? (
                      customRenderer.render({ toolName: card.toolName, payload: card.payload })
                    ) : (
                      <div className="rounded-lg border border-border/75 bg-card/85 p-2.5 text-xs">
                        <div className="mb-1 flex items-center justify-between gap-2">
                          <span className="inline-flex min-w-0 items-center gap-1.5 font-medium text-foreground">
                            <Wrench className="size-3 shrink-0 text-muted-foreground" />
                            <span className="truncate">{getToolDisplayName(card.toolName, locale)}</span>
                          </span>
                          <Badge
                            variant={
                              card.status === 'rejected' || card.status === 'error'
                                ? 'destructive'
                                : card.status === 'calling'
                                  ? 'default'
                                  : 'success'
                            }
                            className="shrink-0 text-[10px]"
                          >
                            {badgeText}
                          </Badge>
                        </div>
                        <p className="text-[11px] leading-snug text-muted-foreground">{human.summary}</p>
                        {human.detailText && (
                          <details className="mt-1.5">
                            <summary className="cursor-pointer select-none text-[10px] text-muted-foreground hover:text-foreground">
                              {labels.viewOutput}
                            </summary>
                            <pre className="mt-1 max-h-28 overflow-auto rounded border bg-background/80 p-1.5 font-mono text-[10px] text-muted-foreground whitespace-pre-wrap break-words">
                              {human.detailText}
                            </pre>
                          </details>
                        )}
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {effectiveInspectorTab === 'tree' && (
        <div className="flex min-h-0 flex-1 flex-col gap-2.5 overflow-hidden p-3">
          <div className="flex shrink-0 items-center justify-between">
            <span className="font-mono text-[11px] text-muted-foreground">{labels.treeMeta}</span>
            {canExecute && selectedSessionId && treeEntries.length > 0 && (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-6 text-[10px]"
                onClick={() => onSwitchBranch(null)}
              >
                {labels.resetRoot}
              </Button>
            )}
          </div>
          <BranchTreeGraph
            entries={treeEntries}
            activeLeafId={activeLeafId}
            canSwitch={canExecute}
            onSwitchBranch={onSwitchBranch}
          />
        </div>
      )}

      {authorizedPluginPanels.map((panel) => {
        const isActive = effectiveInspectorTab === `panel:${panel.id}`;
        const rawRenderInput = buildPluginPanelRenderInput({
          panel,
          sessionId: selectedSessionId,
          activeSkill,
          locale,
          liveArtifacts,
          host: pluginHost,
        });
        const renderInput = {
          ...rawRenderInput,
          liveArtifacts: stabilizePanelArtifacts(
            stablePanelArtifactsRef.current,
            panel.id,
            rawRenderInput.liveArtifacts,
          ),
        };
        if (panel.keepAlive) {
          const keepAliveEntry = mountedKeepAlivePanels.find((m) => m.panelId === panel.id);
          // Synchronously verify exact scope key (including live bindingRev) before rendering
          // so stale instances NEVER see a new sessionId or bindingRev
          const expectedScopePrefix = buildInspectorKeepAliveKey({
            tenantId,
            principalId,
            appId,
            sessionId: selectedSessionId,
            bindingRev: currentBindingRev,
            authGen,
            panelId: panel.id,
          });
          if (!keepAliveEntry || currentSessionErased || keepAliveEntry.keepAliveKey !== expectedScopePrefix) {
            if (isActive && !currentSessionErased && !selectedSessionId) {
              const panelTitle = resolveLocalizedText(panel.label, locale);
              return (
                <div
                  key={`no-session:${panel.id}`}
                  data-testid={`plugin-panel-no-session-${panel.id}`}
                  className="app-scroll-viewport flex min-h-0 flex-1 items-center justify-center overflow-y-auto overflow-x-hidden p-6"
                >
                  <div className="max-w-xs min-w-0 rounded-xl border border-dashed border-border/80 bg-card/50 px-5 py-6 text-center">
                    <p className="text-xs font-medium text-foreground">
                      {locale === 'zh-CN' ? `${panelTitle}已就绪` : `${panelTitle} Ready`}
                    </p>
                    <p className="mt-1.5 text-[11px] leading-relaxed text-muted-foreground">
                      {locale === 'zh-CN'
                        ? '请先在左侧新建或选择一个会话并发送指令，生成内容后将在此处实时预览。'
                        : 'Start or select a conversation on the left to activate live preview in this panel.'}
                    </p>
                  </div>
                </div>
              );
            }
            return null;
          }
          return (
            <div
              key={keepAliveEntry.keepAliveKey}
              className={cn(
                'app-scroll-viewport min-h-0 flex-1 flex-col overflow-y-auto overflow-x-hidden p-3',
                isActive ? 'flex' : 'hidden',
              )}
            >
              <PluginPanelErrorBoundary
                panelId={panel.id}
                resetKey={keepAliveEntry.keepAliveKey}
                locale={locale}
              >
                <PluginPanelRenderer panel={panel} {...renderInput} />
              </PluginPanelErrorBoundary>
            </div>
          );
        }
        const ephemKey = `${appId || '__tenant__'}:${selectedSessionId}:${currentBindingRev}:${authGen}:${panel.id}`;
        return isActive && !currentSessionErased ? (
          <div key={ephemKey} className="app-scroll-viewport flex min-h-0 flex-1 flex-col overflow-y-auto overflow-x-hidden p-3">
            <PluginPanelErrorBoundary
              panelId={panel.id}
              resetKey={ephemKey}
              locale={locale}
            >
              <PluginPanelRenderer panel={panel} {...renderInput} />
            </PluginPanelErrorBoundary>
          </div>
        ) : null;
      })}
    </>
  );
});
