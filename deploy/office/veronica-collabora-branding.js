/* Veronica Studio — Integrator Branding, Doc-Type Dark Canvas, Presentation Checkerboard
 * & Deterministic Live Dark/Light Theme Sync
 *
 * Runs synchronously right after Collabora's global.js and BEFORE bundle.js /
 * WebSocket onopen.
 * 1. In Dark Mode:
 *    - Spreadsheets (XLSX / ODS): enables Collabora's dark zinc sheet canvas
 *      (`darkBackground=true`, `#141417` default grid + `#71717a` gridlines +
 *      sleek `#18181b` scrollbar track) while preserving explicit cell fills/ink.
 *    - Documents & Presentations (DOCX / ODT / PPTX / ODP): keeps true WYSIWYG
 *      paper/slide rendering (`darkBackground=false`) framed by Veronica's dark
 *      desk / dark checkerboard backdrop.
 *    In Light Mode, all formats use crisp `#ffffff` paper/grid (`darkBackground=false`).
 * 2. For Presentations (PPTX / ODP) in both Preview & Edit modes, replaces the flat
 *    outer slide-canvas backdrop with Veronica's 16x16 checkerboard grid (matching
 *    MediaViewer) and frames all 4 slide edges cleanly with zero asymmetric drop-shadow bar.
 * 3. Handles live `Veronica_SetTheme` PostMessages deterministically in-place across
 *    BOTH Preview & Edit modes (zero iframe reload, immune to stale localStorage prefs,
 *    preserving active sheet tabs, scroll offset, cursor, selection, and unsaved edits).
 */
(function () {
  window.brandProductName = 'Veronica Office';
  window.brandProductURL = '';
  window.brandProductFAQURL = '';

  // Tag readonly Preview frames synchronously so CSS suppresses blinking text carets cleanly
  try {
    var initPerm = (new URLSearchParams(window.location.search || '').get('permission') || '').trim().toLowerCase();
    if (initPerm === 'readonly') {
      document.documentElement.setAttribute('data-veronica-readonly', 'true');
    } else {
      document.documentElement.removeAttribute('data-veronica-readonly');
    }
  } catch (_permErr) {
    // non-fatal
  }

  function getQueryDocType() {
    try {
      var params = new URLSearchParams(window.location.search || '');
      return (params.get('v_doctype') || '').trim().toLowerCase();
    } catch (_err) {
      return '';
    }
  }

  function resolveDocType(docLayer) {
    try {
      var dl = docLayer || (window.app && window.app.map && window.app.map._docLayer);
      if (dl && dl._docType) return String(dl._docType).toLowerCase();
    } catch (_err) {
      // fall through
    }
    try {
      var bodyDt = document.body && document.body.getAttribute('data-doctype');
      if (bodyDt) return String(bodyDt).toLowerCase();
    } catch (_err2) {
      // fall through
    }
    return getQueryDocType();
  }

  function isSpreadsheetDoc(docLayer) {
    return resolveDocType(docLayer) === 'spreadsheet';
  }

  function isPresentationDoc(docLayer) {
    var dt = resolveDocType(docLayer);
    return dt === 'presentation' || dt === 'drawing';
  }

  function isTextDoc(docLayer) {
    return resolveDocType(docLayer) === 'text';
  }

  function hasCheckerboardBackdrop(docLayer) {
    return isPresentationDoc(docLayer) || isTextDoc(docLayer);
  }

  function isDarkTheme() {
    return document.documentElement.getAttribute('data-theme') === 'dark';
  }

  function syncDarkBackgroundDefaults(docLayer) {
    var spreadsheetDarkBg = isSpreadsheetDoc(docLayer);
    var darkVal = spreadsheetDarkBg ? 'true' : 'false';
    try {
      if (window.uiDefaults) {
        if (
          !window.uiDefaults.darkBackgroundForTheme ||
          typeof window.uiDefaults.darkBackgroundForTheme !== 'object'
        ) {
          window.uiDefaults.darkBackgroundForTheme = {};
        }
        window.uiDefaults.darkBackgroundForTheme.dark = darkVal;
        window.uiDefaults.darkBackgroundForTheme.light = 'false';
      }
      if (window.prefs) {
        if (typeof window.prefs.set === 'function' && window.bundlejsLoaded) {
          window.prefs.set('darkBackgroundForTheme.dark', spreadsheetDarkBg);
          window.prefs.set('darkBackgroundForTheme.light', false);
        }
        if (window.prefs._localStorageCache) {
          window.prefs._localStorageCache['darkBackgroundForTheme.dark'] = darkVal;
          window.prefs._localStorageCache['darkBackgroundForTheme.light'] = 'false';
        }
      }
    } catch (_err) {
      // Non-fatal: fall back cleanly to Collabora defaults
    }
    return spreadsheetDarkBg;
  }

  // Apply doc-type dark-background default synchronously BEFORE global.socket.onopen
  syncDarkBackgroundDefaults(null);

  // ── Canvas Hooks: Spreadsheet Scrollbar Theme + Presentation Checkerboard ──
  var cachedPatternKey = '';
  var cachedPattern = null;

  function syncSpreadsheetScrollbar(sc, docLayer) {
    try {
      if (!isSpreadsheetDoc(docLayer)) return;
      var container = sc || (window.app && window.app.sectionContainer);
      if (!container || typeof container.getSectionWithName !== 'function') return;
      var scrollName =
        (window.L && window.L.CSections && window.L.CSections.Scroll && window.L.CSections.Scroll.name) ||
        'scroll';
      var scrollSec = container.getSectionWithName(scrollName);
      if (scrollSec && scrollSec.sectionProperties) {
        scrollSec.sectionProperties.scrollBarRailwayColor = isDarkTheme() ? '#18181b' : '#f4f4f5';
      }
    } catch (_err) {
      // non-fatal
    }
  }

  function getCheckerboardPattern(ctx) {
    var dark = isDarkTheme();
    var dpr = Math.max(1, Math.round(window.devicePixelRatio || 1));
    var key = (dark ? 'd' : 'l') + '@' + dpr;
    if (cachedPattern && cachedPatternKey === key) {
      return cachedPattern;
    }
    var cell = 8 * dpr;
    var size = cell * 2;
    var tile = document.createElement('canvas');
    tile.width = size;
    tile.height = size;
    var tctx = tile.getContext('2d');
    if (!tctx) return null;
    tctx.fillStyle = dark ? '#09090b' : '#f4f4f5';
    tctx.fillRect(0, 0, size, size);
    tctx.fillStyle = 'rgba(128, 128, 128, 0.12)';
    tctx.fillRect(0, 0, cell, cell);
    tctx.fillRect(cell, cell, cell, cell);
    cachedPattern = ctx.createPattern(tile, 'repeat');
    cachedPatternKey = key;
    return cachedPattern;
  }

  function computeDocumentRects(tilesSection, docLayer, paintCtx) {
    if (!docLayer || !paintCtx || !paintCtx.viewBounds) return [];
    var twipsToPx = window.app && window.app.twipsToPixels;
    if (!twipsToPx) return [];

    var minX = Math.round(paintCtx.viewBounds.min.x);
    var minY = Math.round(paintCtx.viewBounds.min.y);
    var ox = (tilesSection.myTopLeft && tilesSection.myTopLeft[0]) || 0;
    var oy = (tilesSection.myTopLeft && tilesSection.myTopLeft[1]) || 0;
    var viewH = (tilesSection.size && tilesSection.size[1]) || 0;
    var rects = [];

    if (isTextDoc(docLayer)) {
      var pageList =
        window.app &&
        window.app.file &&
        window.app.file.writer &&
        Array.isArray(window.app.file.writer.pageRectangleList)
          ? window.app.file.writer.pageRectangleList
          : [];
      for (var p = 0; p < pageList.length; p += 1) {
        var pr = pageList[p];
        if (!Array.isArray(pr) || pr.length < 4) continue;
        var pw = Math.round(pr[2] * twipsToPx);
        var ph = Math.round(pr[3] * twipsToPx);
        if (pw <= 0 || ph <= 0) continue;
        var px = ox + Math.round(pr[0] * twipsToPx) - minX;
        var py = oy + Math.round(pr[1] * twipsToPx) - minY;
        if (viewH > 0 && (py + ph < oy - 64 || py > oy + viewH + 64)) continue;
        rects.push({ x: px, y: py, w: pw, h: ph });
      }
      return rects;
    }

    var partWTwips = docLayer._partWidthTwips;
    var partHTwips = docLayer._partHeightTwips;
    if (!partWTwips || !partHTwips) return [];

    var partW = Math.round(partWTwips * twipsToPx);
    var partH = Math.round(partHTwips * twipsToPx);
    if (partW <= 0 || partH <= 0) return [];

    if (window.app && window.app.file && window.app.file.fileBasedView) {
      var gap = Math.round((docLayer._spaceBetweenParts || 300) * twipsToPx);
      var count = Math.max(1, docLayer._parts || 1);
      var stride = partH + gap;
      for (var i = 0; i < count; i += 1) {
        var y = oy + i * stride - minY;
        if (viewH > 0 && (y + partH < oy - 64 || y > oy + viewH + 64)) continue;
        rects.push({ x: ox - minX, y: y, w: partW, h: partH });
      }
    } else {
      rects.push({ x: ox - minX, y: oy - minY, w: partW, h: partH });
    }
    return rects;
  }

  function paintDocumentBackdrop(sc, tilesSection, paintCtx) {
    var docLayer = tilesSection && tilesSection.sectionProperties && tilesSection.sectionProperties.docLayer;
    if (!hasCheckerboardBackdrop(docLayer)) return;
    var ctx = sc && sc.context;
    var canvas = sc && sc.canvas;
    if (!ctx || !canvas) return;
    var pat = getCheckerboardPattern(ctx);
    if (!pat) return;

    var ox = (tilesSection.myTopLeft && tilesSection.myTopLeft[0]) || 0;
    var oy = (tilesSection.myTopLeft && tilesSection.myTopLeft[1]) || 0;
    var sw = (tilesSection.size && tilesSection.size[0]) || canvas.width;
    var sh = (tilesSection.size && tilesSection.size[1]) || canvas.height;
    var pctx =
      paintCtx ||
      (tilesSection.sectionProperties.tsManager &&
        tilesSection.sectionProperties.tsManager._paintContext &&
        tilesSection.sectionProperties.tsManager._paintContext());
    var rects = computeDocumentRects(tilesSection, docLayer, pctx);

    try {
      document.documentElement.dataset.veronicaSlideRects = JSON.stringify({
        ox: ox,
        oy: oy,
        sw: sw,
        sh: sh,
        docType: resolveDocType(docLayer),
        fileBased: Boolean(window.app && window.app.file && window.app.file.fileBasedView),
        rects: rects,
      });
    } catch (_e) {
      // ignore telemetry failures
    }

    // For Writer documents, never mask TilesSection until page rectangles are known
    if (isTextDoc(docLayer) && rects.length === 0) return;

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    // Restrict strictly to the TilesSection viewport so scrollbars/headers/comments are never touched
    ctx.beginPath();
    ctx.rect(ox, oy, sw, sh);
    ctx.clip();

    // Fill exterior (everything outside the exact page/slide rectangle(s)) with the checkerboard grid.
    // Using evenodd cleanly paints over LibreOffice's opaque tile margin & right/bottom page shadow.
    ctx.beginPath();
    ctx.rect(ox, oy, sw, sh);
    for (var i = 0; i < rects.length; i += 1) {
      var r = rects[i];
      ctx.rect(r.x, r.y, r.w, r.h);
    }
    ctx.save();
    ctx.clip('evenodd');
    ctx.fillStyle = pat;
    ctx.fillRect(ox, oy, sw, sh);
    ctx.restore();

    // Crisp symmetric 4-sided page/slide frame so dark and light pages both stand out cleanly
    var dpr = Math.max(1, window.devicePixelRatio || 1);
    ctx.lineWidth = Math.max(1, Math.round(dpr));
    ctx.strokeStyle = isDarkTheme() ? 'rgba(255, 255, 255, 0.16)' : 'rgba(0, 0, 0, 0.14)';
    for (var j = 0; j < rects.length; j += 1) {
      var sr = rects[j];
      ctx.strokeRect(sr.x + 0.5, sr.y + 0.5, Math.max(0, sr.w - 1), Math.max(0, sr.h - 1));
    }
    ctx.restore();
  }

  function tryInstallCanvasHooks() {
    try {
      var appObj = window.app;
      var sc = appObj && appObj.sectionContainer;
      var map = appObj && appObj.map;
      var docLayer = map && map._docLayer;
      if (!sc || !docLayer) return false;
      if (sc.__veronicaCanvasHooksInstalled) return true;

      var tilesSection = sc.getSectionWithName && sc.getSectionWithName('tiles');
      if (!tilesSection) return false;

      sc.__veronicaCanvasHooksInstalled = true;

      // Sync spreadsheet scrollbar track to Veronica Light/Dark theme
      if (isSpreadsheetDoc(docLayer)) {
        syncSpreadsheetScrollbar(sc, docLayer);
        if (typeof MutationObserver !== 'undefined') {
          var sheetObs = new MutationObserver(function () {
            syncSpreadsheetScrollbar(sc, docLayer);
            if (typeof sc.requestReDraw === 'function') {
              sc.requestReDraw();
            }
          });
          sheetObs.observe(document.documentElement, {
            attributes: true,
            attributeFilter: ['data-theme', 'data-bg-theme'],
          });
        }
        if (typeof sc.requestReDraw === 'function') {
          sc.requestReDraw();
        }
        return true;
      }

      if (!hasCheckerboardBackdrop(docLayer)) {
        return true;
      }

      // Silence Collabora's legacy lightgrey page wireframe in presentation file-based view
      if (tilesSection.sectionProperties) {
        tilesSection.sectionProperties.pageBackgroundBorderColor = 'transparent';
        tilesSection.sectionProperties.pageBackgroundTextColor = 'transparent';
      }

      // 1. Replace flat solid clearCanvas with Veronica's 16x16 checkerboard
      var origClear = sc.clearCanvas;
      if (typeof origClear === 'function') {
        sc.clearCanvas = function () {
          if (hasCheckerboardBackdrop(docLayer) && this.context && this.canvas) {
            var pat = getCheckerboardPattern(this.context);
            if (pat) {
              this.context.save();
              this.context.setTransform(1, 0, 0, 1, 0, 0);
              this.context.clearRect(0, 0, this.canvas.width, this.canvas.height);
              this.context.fillStyle = pat;
              this.context.fillRect(0, 0, this.canvas.width, this.canvas.height);
              this.context.restore();
              return;
            }
          }
          return origClear.apply(this, arguments);
        };
      }

      // 2. Mask exterior tile margins + right/bottom shadow and paint clean 4-sided page/slide frame
      var origOnDraw = tilesSection.onDraw;
      if (typeof origOnDraw === 'function') {
        tilesSection.onDraw = function () {
          var res = origOnDraw.apply(this, arguments);
          paintDocumentBackdrop(sc, this, null);
          return res;
        };
      }

      var origPaintSimple = tilesSection.paintSimple;
      if (typeof origPaintSimple === 'function') {
        tilesSection.paintSimple = function (tile, ctx, asyncFlag, now) {
          var res = origPaintSimple.apply(this, arguments);
          if (asyncFlag) {
            paintDocumentBackdrop(sc, this, ctx);
          }
          return res;
        };
      }

      // Rebuild checkerboard cleanly if theme attribute flips
      if (typeof MutationObserver !== 'undefined') {
        var obs = new MutationObserver(function () {
          cachedPattern = null;
          cachedPatternKey = '';
          if (typeof sc.requestReDraw === 'function') {
            sc.requestReDraw();
          }
        });
        obs.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
      }

      if (typeof sc.requestReDraw === 'function') {
        sc.requestReDraw();
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  var attempts = 0;
  function pollInstall() {
    if (tryInstallCanvasHooks()) return;
    attempts += 1;
    if (attempts < 400) {
      window.requestAnimationFrame(pollInstall);
    }
  }
  if (typeof window.requestAnimationFrame === 'function') {
    window.requestAnimationFrame(pollInstall);
  }

  // ── Live In-Place Dark/Light Theme Sync (Zero Iframe Reload, Preserves Edits & State) ──
  var pendingTheme = null;

  function resolveTrustedHostOrigin() {
    try {
      var wopiOrigin = window.app && window.app.map && window.app.map.wopi && window.app.map.wopi.PostMessageOrigin;
      if (typeof wopiOrigin === 'string' && wopiOrigin && wopiOrigin !== '*') {
        return new URL(wopiOrigin).origin;
      }
    } catch (_e) {
      // fall through to referrer origin
    }
    try {
      if (document.referrer) {
        return new URL(document.referrer).origin;
      }
    } catch (_e2) {
      // ignore
    }
    return null;
  }

  function applyLiveTheme(targetTheme) {
    if (targetTheme !== 'dark' && targetTheme !== 'light') return false;
    var map = window.app && window.app.map;
    var uiMgr = map && map.uiManager;
    var docLayer = map && map._docLayer;
    if (!uiMgr || !docLayer) {
      pendingTheme = targetTheme;
      return false;
    }
    pendingTheme = null;

    var wantDark = targetTheme === 'dark';
    var spreadsheetDarkBg = syncDarkBackgroundDefaults(docLayer);
    var wantDarkBg = wantDark && spreadsheetDarkBg;
    var targetBgAttr = wantDarkBg ? 'dark' : 'light';

    var curThemeAttr = document.documentElement.getAttribute('data-theme');
    var curBgAttr = document.documentElement.getAttribute('data-bg-theme');
    var prefDark =
      window.prefs && typeof window.prefs.getBoolean === 'function'
        ? window.prefs.getBoolean('darkTheme')
        : curThemeAttr === 'dark';

    var needThemeSync = curThemeAttr !== targetTheme || prefDark !== wantDark;
    var needBgSync = curBgAttr !== targetBgAttr;

    if (needThemeSync || needBgSync) {
      try {
        // Deterministically drive Collabora's exact target theme & document background
        // (never rely on blind toggleDarkMode() flipping against potentially stale prefs).
        if (window.prefs && typeof window.prefs.set === 'function') {
          window.prefs.set('darkTheme', wantDark);
        }
        if (wantDark && typeof uiMgr.loadDarkMode === 'function') {
          uiMgr.loadDarkMode();
        } else if (!wantDark && typeof uiMgr.loadLightMode === 'function') {
          uiMgr.loadLightMode();
        } else {
          document.documentElement.setAttribute('data-theme', targetTheme);
        }
        if (typeof uiMgr.activateDarkModeInCore === 'function') {
          // Only switch LibreOffice core's document theme to Dark for formats that use a dark canvas
          // (spreadsheets); keep Writer/Impress core in Light WYSIWYG paper/slide mode so dark text
          // on white paper never turns unreadable dark-on-dark during in-place Light -> Dark switches.
          uiMgr.activateDarkModeInCore(wantDarkBg);
        }
        if (typeof uiMgr.setDarkBackground === 'function') {
          uiMgr.setDarkBackground(wantDarkBg);
        } else if (typeof uiMgr.applyInvert === 'function') {
          uiMgr.applyInvert();
        }
        if (typeof uiMgr.setCanvasColorAfterModeChange === 'function') {
          uiMgr.setCanvasColorAfterModeChange();
        }
        if (
          window.mode &&
          typeof window.mode.isMobile === 'function' &&
          !window.mode.isMobile() &&
          typeof uiMgr.refreshAfterThemeChange === 'function'
        ) {
          uiMgr.refreshAfterThemeChange();
        }
        if (isSpreadsheetDoc(docLayer)) {
          var scCalc = window.app && window.app.sectionContainer;
          var gridName =
            (window.L && window.L.CSections && window.L.CSections.CalcGrid && window.L.CSections.CalcGrid.name) ||
            'calc grid';
          var calcGridSection =
            scCalc && typeof scCalc.getSectionWithName === 'function'
              ? scCalc.getSectionWithName(gridName)
              : null;
          if (calcGridSection && typeof calcGridSection.resetStrokeStyle === 'function') {
            calcGridSection.resetStrokeStyle();
          }
          syncSpreadsheetScrollbar(scCalc, docLayer);
        }
        if (typeof map.fire === 'function') {
          map.fire('themechanged');
        }
      } catch (_err) {
        document.documentElement.setAttribute('data-theme', targetTheme);
        document.documentElement.setAttribute('data-bg-theme', targetBgAttr);
      }
    }

    // Re-sync presentation checkerboard, spreadsheet scrollbar & canvas immediately
    cachedPattern = null;
    cachedPatternKey = '';
    try {
      var sc = window.app && window.app.sectionContainer;
      syncSpreadsheetScrollbar(sc, docLayer);
      if (sc && typeof sc.requestReDraw === 'function') {
        sc.requestReDraw();
      }
    } catch (_e) {
      // ignore
    }
    return true;
  }

  var flushScheduled = false;
  function schedulePendingThemeFlush() {
    if (flushScheduled || typeof window.requestAnimationFrame !== 'function') return;
    flushScheduled = true;
    var tries = 0;
    function step() {
      if (!pendingTheme || applyLiveTheme(pendingTheme)) {
        flushScheduled = false;
        return;
      }
      tries += 1;
      if (tries < 400) {
        window.requestAnimationFrame(step);
      } else {
        flushScheduled = false;
      }
    }
    window.requestAnimationFrame(step);
  }

  window.addEventListener('message', function (event) {
    if (event.source !== window.parent) return;
    var expectedOrigin = resolveTrustedHostOrigin();
    if (!expectedOrigin || event.origin !== expectedOrigin) return;
    if (typeof event.data !== 'string') return;
    var parsed;
    try {
      parsed = JSON.parse(event.data);
    } catch (_err) {
      return;
    }
    if (!parsed || parsed.MessageId !== 'Veronica_SetTheme') return;
    var nextTheme = parsed.Values && parsed.Values.Theme;
    if (nextTheme === 'dark' || nextTheme === 'light') {
      if (!applyLiveTheme(nextTheme)) {
        schedulePendingThemeFlush();
      }
    }
  });
})();
