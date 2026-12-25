'use client';

import React from 'react';
import { StudioShell } from '@/components/navigation/StudioShell';
import { WorkspaceClient } from '@/components/workspace/WorkspaceClient';

export default function ProjectsPage() {
  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          initialView="projects"
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}
