'use client';

import React from 'react';
import { StudioShell } from '@/components/navigation/StudioShell';
import { CapabilityHubClient } from '@/components/capabilities/CapabilityHubClient';

export default function CapabilitiesPage() {
  return (
    <StudioShell viewportLock hideHeaderAccountMenu>
      {({ sessionInfo, refreshSession, logout }) => (
        <CapabilityHubClient
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}
