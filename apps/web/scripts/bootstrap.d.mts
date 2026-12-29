export interface BootstrapSandboxImages {
  codingImage: string;
  officeImage?: string;
  browserImage?: string;
  fullImage?: string;
  egressImage?: string;
  uplinkNet?: string;
  hasOfficeImage?: boolean;
  hasBrowserImage?: boolean;
  hasFullImage?: boolean;
}

export interface ValidateComposableSandboxConfigInput {
  workloadUser: string;
  workspaceStorageMode?: string;
  processEuid?: number;
}

export interface ValidatedComposableSandboxConfig {
  workloadUser: string;
  uid: number;
  gid: number;
  workspaceStorageMode: 'posix' | 'docker_volume';
}

export interface BuildSandboxDevTomlInput {
  authPath: string;
  statePath: string;
  wsRoot: string;
  images: BootstrapSandboxImages;
  pluginsDir?: string;
  enableOfficePlugin?: boolean;
  existingEnabledPlugins?: readonly string[];
  workloadUser: string;
  workspaceStorageMode?: string;
  processEuid?: number;
  allowedOrigins?: readonly string[];
  apiPort?: number;
  livePort?: number;
  slotIdleTtlSeconds?: number;
}

export function assertNoSymlinksInPluginsPath(rawPluginsDir: string): string;
export function validateComposableSandboxConfig(
  input: ValidateComposableSandboxConfigInput,
): ValidatedComposableSandboxConfig;
export function appendEnabledPlugins(
  existingPlugins: readonly string[] | undefined,
  pluginId: string,
): string[];
export function buildSandboxDevToml(input: BuildSandboxDevTomlInput): string;
