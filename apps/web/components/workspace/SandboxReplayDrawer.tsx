'use client';

import React from 'react';
import {
  VideoReplayPlayer,
  type ComputerReplayManifest,
  type VideoReplayHeaderMeta,
  type VideoReplayRange,
  type VideoReplaySeekRequest,
} from './VideoReplayPlayer';
import type { ReplaySpeed } from '@/lib/workspace/visualSession';
import type { TaskTimelineMarker } from '@/lib/workspace/turnScope';

export interface SandboxReplayDrawerProps {
  manifest: ComputerReplayManifest;
  autoPlay: boolean;
  initialSpeed: ReplaySpeed;
  seekRequest: VideoReplaySeekRequest | null;
  playbackRange: VideoReplayRange | null;
  taskMarkers: TaskTimelineMarker[];
  snapshotAssetByEventId: Record<string, string>;
  onHeaderMetaChange: (meta: VideoReplayHeaderMeta | null) => void;
  onClearPlaybackRange: () => void;
  onOpenFile: (filePath: string) => void;
  onReturnToLive: () => void;
}

/**
 * Continuous seekable video replay drawer/stage with chapter & task markers (P2-01).
 */
export function SandboxReplayDrawer({
  manifest,
  autoPlay,
  initialSpeed,
  seekRequest,
  playbackRange,
  taskMarkers,
  snapshotAssetByEventId,
  onHeaderMetaChange,
  onClearPlaybackRange,
  onOpenFile,
  onReturnToLive,
}: SandboxReplayDrawerProps) {
  return (
    <VideoReplayPlayer
      manifest={manifest}
      autoPlay={autoPlay}
      initialSpeed={initialSpeed}
      hideHeader
      onHeaderMetaChange={onHeaderMetaChange}
      seekRequest={seekRequest}
      playbackRange={playbackRange}
      onClearPlaybackRange={onClearPlaybackRange}
      taskMarkers={taskMarkers}
      snapshotAssetByEventId={snapshotAssetByEventId}
      onOpenFile={onOpenFile}
      onReturnToLive={onReturnToLive}
    />
  );
}
