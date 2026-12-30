import { buildRuntimeConfigResponse } from '../../../server/standalone/runtimeConfig.ts';

export const dynamic = 'force-dynamic';

export async function GET(): Promise<Response> {
  return buildRuntimeConfigResponse();
}
