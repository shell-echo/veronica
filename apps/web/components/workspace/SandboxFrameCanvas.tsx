'use client';

import React from 'react';
import { cn } from '@/lib/utils';
import {
  ComputerLiveViewer,
  type FrameInputAction,
  type FrameSnapshotInfo,
  type LiveConnectionGrant,
} from './ComputerLiveViewer';
import type { ActivityTerminalLogEntry } from './ActivityStageOverlay';
import type { LiveHudAction } from '@/lib/workspace/visualSession';

export interface SandboxFrameCanvasProps {
  visible: boolean;
  sessionId: string | null;
  activeConnection: LiveConnectionGrant | null;
  latestFrame: FrameSnapshotInfo | null;
  autoRefreshFrame: boolean;
  humanControlActive: boolean;
  capturingFrame: boolean;
  hasFrameSlot: boolean;
  surfaceLabel?: string;
  busy: boolean;
  liveAction: LiveHudAction | null;
  liveLogEntries: ActivityTerminalLogEntry[];
  onOpenFile: (filePath: string) => void;
  onOpenTerminal?: () => void;
  onOpenVideo?: () => void;
  onCaptureFrame: () => void;
  onToggleAutoFrame: () => void;
  onDisconnectConnection: () => void;
  onConnectionStateChange: (state: string) => void;
  onFrameInput?: (action: FrameInputAction) => void;
}

/**
 * Interactive Sandbox live frame canvas & stream host (extracted from SandboxPanel — P2-01).
 * Stays mounted via CSS `hidden` while scrubbed into replay to avoid WebSocket/RFB teardown.
 */
export function SandboxFrameCanvas({
  visible,
  sessionId,
  activeConnection,
  latestFrame,
  autoRefreshFrame,
  humanControlActive,
  capturingFrame,
  hasFrameSlot,
  surfaceLabel,
  busy,
  liveAction,
  liveLogEntries,
  onOpenFile,
  onOpenTerminal,
  onOpenVideo,
  onCaptureFrame,
  onToggleAutoFrame,
  onDisconnectConnection,
  onConnectionStateChange,
  onFrameInput,
}: SandboxFrameCanvasProps) {
  return (
    <div className={cn('flex min-h-0 flex-1 flex-col', !visible && 'hidden')}>
      <ComputerLiveViewer
        sessionId={sessionId ?? ''}
        activeConnection={activeConnection}
        latestFrame={latestFrame}
        autoRefreshFrame={autoRefreshFrame}
        humanControlActive={humanControlActive}
        capturingFrame={capturingFrame}
        hasFrameSlot={hasFrameSlot}
        hideHeader={!humanControlActive}
        surfaceLabel={surfaceLabel}
        busy={busy}
        liveAction={liveAction}
        liveLogEntries={liveLogEntries}
        onOpenFile={onOpenFile}
        onOpenTerminal={onOpenTerminal}
        onOpenVideo={onOpenVideo}
        onCaptureFrame={onCaptureFrame}
        onToggleAutoFrame={onToggleAutoFrame}
        onDisconnectConnection={onDisconnectConnection}
        onConnectionStateChange={onConnectionStateChange}
        onFrameInput={onFrameInput}
      />
    </div>
  );
}
