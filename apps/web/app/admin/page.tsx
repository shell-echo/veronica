'use client';

import React from 'react';
import { StudioShell } from '@/components/navigation/StudioShell';
import { AdminConsoleClient } from '@/components/admin/AdminConsoleClient';

export default function AdminPage() {
  return (
    <StudioShell>
      {({ sessionInfo, refreshSession }) => (
        <AdminConsoleClient sessionInfo={sessionInfo} refreshSession={refreshSession} />
      )}
    </StudioShell>
  );
}
