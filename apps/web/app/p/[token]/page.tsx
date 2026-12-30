import type { Metadata } from 'next';
import { PublicHandoffClient } from './PublicHandoffClient';

export const dynamic = 'force-dynamic';

export const metadata: Metadata = {
  title: 'Veronica Media Handoff',
  robots: { index: false, follow: false },
  referrer: 'no-referrer',
};

type PageProps = {
  params: Promise<{ token: string }>;
};

export default async function PublicHandoffPage({ params }: PageProps) {
  const { token } = await params;
  return <PublicHandoffClient token={token} />;
}
