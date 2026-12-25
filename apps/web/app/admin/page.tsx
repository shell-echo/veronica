'use client';

import React from 'react';
import { StudioShell } from '@/components/navigation/StudioShell';
import { AdminConsoleClient } from '@/components/admin/AdminConsoleClient';

export default function AdminPage() {
  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <AdminConsoleClient
          sessionInfo={sessionInfo}
          refreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}
