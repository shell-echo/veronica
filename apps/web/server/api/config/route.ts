import { buildRuntimeConfigResponse } from '../../standalone/runtimeConfig.ts';

export async function GET(): Promise<Response> {
  return buildRuntimeConfigResponse();
}
