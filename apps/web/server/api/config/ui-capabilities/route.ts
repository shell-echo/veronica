import { buildUiCapabilitiesManifestResponse } from '../../../standalone/runtimeConfig.ts';

export async function GET(): Promise<Response> {
  return buildUiCapabilitiesManifestResponse();
}
