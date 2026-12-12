const expiredPattern = /expired|invalid|already been used|used otp/i;

function readCallbackParams(search = '', hash = '') {
  const query = new URLSearchParams(search);
  const fragment = new URLSearchParams(hash.startsWith('#') ? hash.slice(1) : hash);
  return { query, fragment };
}

function getParam(params, key) {
  return params.get(key);
}

function hasParam(params, key) {
  return params.has(key) && Boolean(params.get(key));
}

function isNativeCallback(hash = '') {
  return readCallbackParams('', hash).fragment.has('native');
}

export function getCallbackState(search = '', hash = '') {
  const { query, fragment } = readCallbackParams(search, hash);
  const params = [query, fragment];
  const get = (key) => params.map((part) => getParam(part, key)).find(Boolean) ?? '';
  const has = (key) => params.some((part) => hasParam(part, key));
  const error = [get('error'), get('error_code'), get('error_description')].filter(Boolean).join(' ');

  if (error) {
    if (expiredPattern.test(error) || get('error_code').toLowerCase() === 'otp_expired') {
      return { kind: 'expired', canOpenApp: false };
    }
    return { kind: 'error', canOpenApp: false };
  }

  const type = get('type').toLowerCase();
  const flow = (query.get('flow') || '').toLowerCase();
  const validCode = has('code');
  const validTokenHash = has('token_hash') && ['email', 'signup', 'recovery', 'magiclink', 'email_change'].includes(type);
  const validTokenPair = has('access_token') && has('refresh_token');
  const canOpenApp = validCode || validTokenHash || validTokenPair;

  // Native exchanges only a one-time PKCE code. Never hand tokens to a
  // Windows protocol URL, where they would be visible in a process command.
  if (isNativeCallback(hash) && !query.get('code')) return { kind: 'error', canOpenApp: false };
  if (!canOpenApp) return { kind: 'error', canOpenApp: false };
  if ((type === 'recovery' || flow === 'recovery') && (validCode || validTokenPair)) {
    return { kind: 'recovery', canOpenApp: true };
  }
  // Only a Supabase return carrying a session/code can show signup success.
  // A token_hash is still unverified and must never be presented as confirmed.
  if (flow === 'signup' && (validCode || validTokenPair)) return { kind: 'confirmed', canOpenApp: true };
  if (validCode) return { kind: 'ready', canOpenApp: true };
  if (validTokenHash || validTokenPair) return { kind: 'ready', canOpenApp: true };
  return { kind: 'error', canOpenApp: false };
}

export function buildAppCallbackUrl(search = '', hash = '') {
  if (isNativeCallback(hash)) {
    const code = new URLSearchParams(search).get('code');
    return `sylviae-native://auth-callback?code=${encodeURIComponent(code || '')}`;
  }
  return `toki://auth-callback${search}${hash}`;
}

export function shouldAutoOpenApp(search = '', hash = '') {
  const { query, fragment } = readCallbackParams(search, hash);
  if (isNativeCallback(hash)) {
    return getCallbackState(search, hash).canOpenApp && Boolean(query.get('code'))
      && query.get('flow') !== 'signup';
  }
  const type = query.get('type') || fragment.get('type');
  // kiss: Google is the only current hosted callback with an untyped PKCE code.
  return getCallbackState(search, hash).kind === 'ready'
    && !type
    && Boolean(query.get('code') || fragment.get('code'));
}

const copy = {
  confirmed: ['Your email is confirmed.', 'Return to Sylviae to finish signing in with your new account.'],
  recovery: ['Your reset link is verified.', 'Open Sylviae to choose a new password. Your password has not changed yet.'],
  ready: ['Your Sylviae link is ready.', 'Open Sylviae to finish this step.'],
  expired: ['This link has expired.', 'Request a new one in Sylviae, then open the fresh link from your email.'],
  error: ['We couldn’t complete this link.', 'Return to Sylviae and request a fresh link. If the problem continues, try opening the newest email.']
};

const statusBadge = {
  confirmed: ['Email verified', 'ok'],
  recovery: ['Reset link verified', 'ok'],
  ready: ['Ready for Sylviae', 'ok'],
  expired: ['Link expired', 'warn'],
  error: ['Fresh link needed', 'warn']
};

if (typeof window !== 'undefined') {
  const state = getCallbackState(window.location.search, window.location.hash);
  const [title, message] = copy[state.kind];
  document.getElementById('title').textContent = title;
  document.getElementById('message').textContent = message;

  const pill = document.getElementById('status-pill');
  if (pill) {
    const [label, tone] = statusBadge[state.kind];
    pill.textContent = label;
    if (typeof pill.setAttribute === 'function') {
      pill.setAttribute('data-tone', tone);
    }
  }

  const openApp = document.getElementById('open-app');
  if (state.canOpenApp) {
    openApp.href = buildAppCallbackUrl(window.location.search, window.location.hash);
    if (isNativeCallback(window.location.hash)) openApp.textContent = 'Open Sylviae on this PC';
    openApp.hidden = false;
    if (shouldAutoOpenApp(window.location.search, window.location.hash)) {
      document.getElementById('hint').textContent = 'If your browser asks, allow Sylviae to open. If nothing happens, use the Open Sylviae button.';
      try {
        window.location.assign(openApp.href);
      } catch {
        // Browser protocol restrictions can block automatic opening; the button remains available.
      }
    }
  }

  if (state.kind === 'expired' || state.kind === 'error') {
    document.getElementById('hint').textContent = 'If Sylviae is unavailable or the link doesn’t open it, return to the app and request a fresh link.';
  }

  // The scene frog's pose follows the state through body[data-state] (CSS picks the sprite).
  if (document.body && typeof document.body.setAttribute === 'function') {
    document.body.setAttribute('data-state', state.kind);
  }

  const reducedMotion = typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mark = document.getElementById('frog-mark');
  if (mark && state.canOpenApp && typeof mark.setAttribute === 'function') {
    mark.setAttribute('data-celebrate', 'true');
  }

  // Irregular organic blink scheduler (2.4s-6.6s jitter + occasional double-blink).
  const blinkGroup = document.getElementById('frog-blink');
  if (!reducedMotion && blinkGroup && typeof window.setTimeout === 'function') {
    const doBlink = (thenDouble) => {
      blinkGroup.classList.add('is-blinking');
      window.setTimeout(() => {
        blinkGroup.classList.remove('is-blinking');
        if (thenDouble) {
          window.setTimeout(() => doBlink(false), 140);
        } else {
          scheduleNextBlink();
        }
      }, 125);
    };
    const scheduleNextBlink = () => {
      const delay = 2400 + Math.random() * 4200;
      const doubleBlink = Math.random() < 0.22;
      window.setTimeout(() => doBlink(doubleBlink), delay);
    };
    window.setTimeout(() => doBlink(false), 1800 + Math.random() * 1400);
  }
}
