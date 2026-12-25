'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { StudioShell } from '@/components/navigation/StudioShell';
import { WorkspaceClient } from '@/components/workspace/WorkspaceClient';

const PROJECT_ID_RE = /^[A-Za-z0-9._:-]{1,96}$/;

function sanitizeProjectId(raw: unknown): string {
  if (typeof raw !== 'string') return '';
  try {
    const decoded = decodeURIComponent(raw).trim();
    return PROJECT_ID_RE.test(decoded) ? decoded : '';
  } catch {
    return '';
  }
}

export default function ProjectDetailPage() {
  const params = useParams<{ projectId?: string }>();
  const initialProjectId = sanitizeProjectId(params?.projectId);

  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          initialView="projects"
          initialProjectId={initialProjectId}
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}
