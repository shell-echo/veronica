import type { Metadata } from 'next';
import { PublicShareViewer } from '@/components/share/PublicShareViewer';

export const dynamic = 'force-dynamic';

export const metadata: Metadata = {
  title: 'Veronica Shared Preview',
  robots: {
    index: false,
    follow: false,
  },
};

export default async function PublicSharePage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  return <PublicShareViewer token={token} />;
}
