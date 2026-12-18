import { builtinGovernancePlugin } from './plugins/builtins';
import { contentCreatorPlugin } from './plugins/contentCreator';
import { mediaCoursewarePlugin } from './plugins/mediaCourseware';
import { defineStudioConfig } from './plugins/registry';
import { DEFAULT_HITL_APPROVAL_TOOLS } from './studio.policy';

/**
 * Single-file developer customization entry point for Veronica Web Studio.
 *
 * Customize branding, theme tokens, navigation tabs, skills, artifact renderers,
 * and custom tool-result renderers here without modifying BFF authentication,
 * Sig v2 signing, or Veronica kernel code.
 */
const studioConfig = defineStudioConfig({
  branding: {
    productName: 'Veronica Studio',
    tagline: 'Governed Multi-Tenant Agent Workspace & Enterprise Control Plane',
    logoText: 'V',
    accentColor: '#10b981',
    accentMuted: 'rgba(16, 185, 129, 0.14)',
  },
  navigation: [
    {
      id: 'workspace',
      href: '/workspace',
      label: 'Workspace',
      description: 'Streaming agent chat, extensible skill hub, branching session tree & budget meter',
      scope: 'workspace',
    },
    {
      id: 'admin',
      href: '/admin',
      label: 'Control Plane',
      description: 'Platform tenant lifecycle, dynamic RBAC, budget recovery & tenant governance',
      scope: 'platform',
    },
  ],
  plugins: [builtinGovernancePlugin, contentCreatorPlugin, mediaCoursewarePlugin],
  hitlApprovalTools: [...DEFAULT_HITL_APPROVAL_TOOLS],
});

export default studioConfig;
