'use client';

import React from 'react';
import { StudioShell } from '@/components/navigation/StudioShell';
import { WorkspaceClient } from '@/components/workspace/WorkspaceClient';

export default function WorkspacePage() {
  return (
    <StudioShell viewportLock>
      {({ sessionInfo }) => <WorkspaceClient sessionInfo={sessionInfo} />}
    </StudioShell>
  );
}
