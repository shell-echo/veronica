'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { StudioShell } from '@/components/navigation/StudioShell';
import { WorkspaceClient } from '@/components/workspace/WorkspaceClient';

const SESSION_ID_RE = /^[A-Za-z0-9._-]{1,128}$/;

function sanitizeRouteSessionId(raw: unknown): string {
  if (typeof raw !== 'string') return '';
  try {
    const decoded = decodeURIComponent(raw).trim();
    return SESSION_ID_RE.test(decoded) ? decoded : '';
  } catch {
    return '';
  }
}

export default function ChatSessionPage() {
  const params = useParams<{ sessionId?: string }>();
  const initialSessionId = sanitizeRouteSessionId(params?.sessionId);

  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
          initialSessionId={initialSessionId}
        />
      )}
    </StudioShell>
  );
}
