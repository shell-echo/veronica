import type { StudioSession } from './session';

export interface LoginInput {
  personaId?: string;
  tenantId?: string;
  principalId?: string;
  password?: string;
  redirectTo?: string;
}

export interface VerifiedIdentity {
  tenantId: string;
  principalId: string;
  displayName: string;
  email: string;
  provider: 'local-dev' | 'oidc';
}

export interface AuthPersonaHint {
  id: string;
  label: string;
  description: string;
  tenantId: string;
  principalId: string;
  badge: string;
}

export interface AuthProvider {
  readonly id: 'local-dev' | 'oidc';
  readonly displayName: string;
  readonly isDevelopmentMode: boolean;
  listPersonas?(): AuthPersonaHint[];
  authenticate(input: LoginInput): Promise<VerifiedIdentity>;
  getAuthorizationUrl?(state: string, nonce: string, codeChallenge?: string): Promise<string>;
  handleOidcCallback?(code: string, expectedNonce: string, codeVerifier?: string): Promise<VerifiedIdentity>;
  logout?(session: StudioSession): Promise<void>;
}
