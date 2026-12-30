import { type FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import {
  createAgentSession,
  fetchAuthSession,
  fetchRuntimeConfig,
  listAgentGrants,
  listAgentSessions,
  loginWithPersona,
  logoutSession,
  streamAgentTurn,
  type AgentSessionSummary,
  type AuthSessionInfo,
  type RuntimeConfig,
} from './veronicaClient.ts';

type Theme = 'light' | 'dark';
type Locale = 'en' | 'zh-CN';
type LoadState = 'loading' | 'error' | 'ready';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
}

const COPY = {
  en: {
    title: 'Veronica Minimal App',
    controlPlane: 'Control Plane',
    signOut: 'Sign Out',
    sessions: 'Sessions',
    newSession: 'New Session',
    noSessions: 'No sessions yet. Create one to start streaming.',
    signInTitle: 'Sign in through Veronica BFF',
    signInDesc: 'Browser traffic stays on same-origin BFF cookies + CSRF; Sig v2 signing stays server-side.',
    oidcButton: 'Continue with OIDC',
    send: 'Send',
    stop: 'Stop',
    placeholder: 'Send a prompt to /api/stream/agent/sessions/:sid/turns/stream...',
    emptyChat: 'Select or create a session, then send a message to stream SSE events.',
    loading: 'Connecting to Veronica BFF...',
    retry: 'Retry',
  },
  'zh-CN': {
    title: 'Veronica 极简应用模板',
    controlPlane: '控制平面',
    signOut: '退出登录',
    sessions: '会话列表',
    newSession: '新建会话',
    noSessions: '暂无会话，点击上方按钮创建并开始流式对话。',
    signInTitle: '通过 Veronica BFF 登录',
    signInDesc: '浏览器仅使用同源 Cookie 与 CSRF 令牌，Sig v2 签名密钥始终保留在服务端。',
    oidcButton: '使用 OIDC 登录',
    send: '发送',
    stop: '停止',
    placeholder: '输入提示词，通过 /api/stream/agent/sessions/:sid/turns/stream 流式执行...',
    emptyChat: '选择或新建一个会话，发送消息即可体验 SSE 流式响应。',
    loading: '正在连接 Veronica BFF...',
    retry: '重试',
  },
} as const;

function readInitialTheme(): Theme {
  return document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
}

function readInitialLocale(): Locale {
  return document.documentElement.dataset.locale === 'zh-CN' ? 'zh-CN' : 'en';
}

export function App() {
  const [theme, setTheme] = useState<Theme>(readInitialTheme);
  const [locale, setLocale] = useState<Locale>(readInitialLocale);
  const [loadState, setLoadState] = useState<LoadState>('loading');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [config, setConfig] = useState<RuntimeConfig | null>(null);
  const [auth, setAuth] = useState<AuthSessionInfo | null>(null);
  const [sessions, setSessions] = useState<AgentSessionSummary[]>([]);
  const [grantId, setGrantId] = useState<string | undefined>(undefined);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamMode, setStreamMode] = useState<string>('idle');
  const [eventCount, setEventCount] = useState(0);
  const abortRef = useRef<AbortController | null>(null);
  const t = COPY[locale];

  const toggleTheme = () => {
    const next: Theme = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    document.documentElement.dataset.theme = next;
    document.documentElement.classList.toggle('dark', next === 'dark');
    document.documentElement.style.colorScheme = next;
    try {
      localStorage.setItem('veronica.minimal.theme', next);
    } catch {
      // ignore storage failure
    }
  };

  const toggleLocale = () => {
    const next: Locale = locale === 'en' ? 'zh-CN' : 'en';
    setLocale(next);
    document.documentElement.dataset.locale = next;
    document.documentElement.lang = next;
    try {
      localStorage.setItem('veronica.minimal.locale', next);
    } catch {
      // ignore storage failure
    }
  };

  const refreshSessions = useCallback(async () => {
    const [sessRes, grantRes] = await Promise.all([listAgentSessions(), listAgentGrants()]);
    if (grantRes.ok) {
      const firstActive = grantRes.data.grants?.find((g) => g.state !== 'revoked');
      setGrantId(firstActive?.grant_id);
    }
    if (sessRes.ok) {
      const list = sessRes.data.sessions ?? [];
      setSessions(list);
      setActiveSessionId((cur) => cur ?? list[0]?.session_id ?? null);
    }
  }, []);

  const bootstrap = useCallback(async () => {
    setLoadState('loading');
    setErrorMsg(null);
    const [cfgRes, authRes] = await Promise.all([fetchRuntimeConfig(), fetchAuthSession()]);
    if (!authRes.ok) {
      setErrorMsg(authRes.error ?? 'bff-unavailable');
      setLoadState('error');
      return;
    }
    if (cfgRes.ok) setConfig(cfgRes.data);
    setAuth(authRes.data);
    if (authRes.data.authenticated) {
      await refreshSessions();
    }
    setLoadState('ready');
  }, [refreshSessions]);

  useEffect(() => {
    void bootstrap();
    return () => abortRef.current?.abort();
  }, [bootstrap]);

  const handleLogin = async (personaId: string) => {
    setErrorMsg(null);
    const res = await loginWithPersona(personaId);
    if (!res.ok) {
      setErrorMsg(res.error ?? 'login-failed');
      return;
    }
    await bootstrap();
  };

  const handleLogout = async () => {
    abortRef.current?.abort();
    if (auth?.csrfToken) {
      await logoutSession(auth.csrfToken);
    }
    setSessions([]);
    setActiveSessionId(null);
    setMessages([]);
    await bootstrap();
  };

  const handleCreateSession = async () => {
    if (!auth?.csrfToken) return;
    setErrorMsg(null);
    const res = await createAgentSession(auth.csrfToken, grantId);
    if (!res.ok) {
      setErrorMsg(res.error ?? 'create-session-failed');
      return;
    }
    if (res.data.session_id) {
      setActiveSessionId(res.data.session_id);
      setMessages([]);
    }
    await refreshSessions();
  };

  const handleSend = async (ev: FormEvent) => {
    ev.preventDefault();
    const prompt = draft.trim();
    if (!prompt || !auth?.csrfToken || !activeSessionId || streaming) return;
    setDraft('');
    setErrorMsg(null);
    setStreaming(true);
    setStreamMode('connecting');
    setEventCount(0);

    const assistantId = `msg-a-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      { id: `msg-u-${Date.now()}`, role: 'user', content: prompt },
      { id: assistantId, role: 'assistant', content: '' },
    ]);

    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const result = await streamAgentTurn(
      activeSessionId,
      prompt,
      auth.csrfToken,
      (sse) => {
        setEventCount((n) => n + 1);
        if (sse.event === 'turn_start' && typeof sse.payload.stream_mode === 'string') {
          setStreamMode(sse.payload.stream_mode);
        }
        if (sse.event === 'text_delta') {
          const delta =
            typeof sse.payload.delta === 'string'
              ? sse.payload.delta
              : typeof sse.payload.text === 'string'
                ? sse.payload.text
                : '';
          if (delta) {
            setMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + delta } : m)),
            );
          }
        }
        if (sse.event === 'error') {
          setErrorMsg(String(sse.payload.error ?? sse.payload.message ?? 'turn-error'));
        }
      },
      ctrl.signal,
    );
    abortRef.current = null;
    setStreaming(false);
    setStreamMode(result.ok ? 'done' : 'error');
    if (!result.ok && result.error) setErrorMsg(result.error);
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-group min-w-0">
          <strong className="truncate">{t.title}</strong>
          <span className="pill tabular-nums">
            {auth?.health ? 'BFF OK' : 'BFF --'}
          </span>
        </div>
        <div className="header-group">
          {config?.platformApiEnabled && (
            <a className="btn-ghost" href={config.controlPlaneUrl}>
              {t.controlPlane}
            </a>
          )}
          <button type="button" className="btn-ghost" onClick={toggleLocale}>
            {locale === 'en' ? '中文' : 'EN'}
          </button>
          <button type="button" className="btn-ghost" onClick={toggleTheme}>
            {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
          {auth?.authenticated && (
            <button type="button" className="btn-ghost" onClick={handleLogout}>
              {t.signOut}
            </button>
          )}
        </div>
      </header>

      {loadState === 'loading' ? (
        <main className="center-stage">
          <div className="card skeleton-card">{t.loading}</div>
        </main>
      ) : loadState === 'error' ? (
        <main className="center-stage">
          <div className="card">
            <p className="error-text">{errorMsg}</p>
            <button type="button" className="btn-primary" onClick={bootstrap}>
              {t.retry}
            </button>
          </div>
        </main>
      ) : !auth?.authenticated ? (
        <main className="center-stage">
          <section className="card login-card">
            <h1>{t.signInTitle}</h1>
            <p className="muted">{t.signInDesc}</p>
            {errorMsg && <p className="error-text">{errorMsg}</p>}
            {auth?.authProvider?.id === 'oidc' ? (
              <a className="btn-primary" href="/api/auth/oidc/start">
                {t.oidcButton}
              </a>
            ) : (
              <div className="persona-grid">
                {(auth?.authProvider?.personas ?? []).map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    className="persona-btn min-w-0"
                    onClick={() => void handleLogin(p.id)}
                  >
                    <span className="truncate">{p.label}</span>
                    <span className="muted truncate">
                      {p.tenantId}/{p.principalId}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </section>
        </main>
      ) : (
        <div className="workspace-grid">
          <aside className="rail min-w-0">
            <div className="rail-header">
              <span>{t.sessions}</span>
              <button type="button" className="btn-primary" onClick={handleCreateSession}>
                {t.newSession}
              </button>
            </div>
            <div className="scroll-viewport rail-list">
              {sessions.length === 0 ? (
                <p className="muted">{t.noSessions}</p>
              ) : (
                sessions.map((s) => (
                  <button
                    key={s.session_id}
                    type="button"
                    className={`session-item min-w-0${s.session_id === activeSessionId ? ' active' : ''}`}
                    onClick={() => {
                      setActiveSessionId(s.session_id);
                      setMessages([]);
                    }}
                  >
                    <span className="truncate">{s.session_id}</span>
                    <span className="muted tabular-nums">{s.message_count ?? 0}</span>
                  </button>
                ))
              )}
            </div>
          </aside>

          <main className="chat-column min-w-0">
            <div className="status-strip">
              <span className="muted truncate">
                {auth.session?.tenantId}/{auth.session?.principalId}
                {activeSessionId ? ` · ${activeSessionId}` : ''}
              </span>
              <span className="pill tabular-nums">
                {streamMode} · {eventCount}
              </span>
            </div>

            <div className="scroll-viewport-symmetric messages-pane">
              <div className="reading-column min-w-0">
                {errorMsg && <div className="error-text">{errorMsg}</div>}
                {messages.length === 0 ? (
                  <p className="muted">{t.emptyChat}</p>
                ) : (
                  messages.map((m) => (
                    <article key={m.id} className={`bubble ${m.role} min-w-0`}>
                      <div className="bubble-role">{m.role}</div>
                      <pre className="bubble-text">{m.content || (streaming ? '...' : '')}</pre>
                    </article>
                  ))
                )}
              </div>
            </div>

            <form className="composer" onSubmit={handleSend}>
              <input
                className="composer-input min-w-0"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder={t.placeholder}
                disabled={!activeSessionId || streaming}
              />
              {streaming ? (
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => abortRef.current?.abort()}
                >
                  {t.stop}
                </button>
              ) : (
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={!activeSessionId || !draft.trim()}
                >
                  {t.send}
                </button>
              )}
            </form>
          </main>
        </div>
      )}
    </div>
  );
}
