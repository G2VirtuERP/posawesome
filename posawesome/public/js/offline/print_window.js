// Print in the same window.
//
// Every print in the POS opens /printview?...&trigger_print=1 with
// window.open(). In a browser tab that is a new tab; in the installed app (PWA)
// it is a second app window. With POS Profile "Print in the Same Window"
// (posa_print_same_window), and always when the POS runs as an installed app,
// those calls load the print view in a hidden frame of the POS page and open
// the print dialog over the POS instead.
//
// Only /printview addresses opened from the POS screens (rmsapp, waiterapp)
// are caught; every other window.open is left alone. QZ Tray silent printing
// (qz_print.js) is installed after this and still takes its documents first;
// when QZ cannot print, its fallback comes back here.

const POS_PAGE = /\/(rmsapp|waiterapp)(\/|$)/;
const truthy = (v) => v === true || v === 1 || v === '1' || v === 'true';

let profile = null;
let installed = false;
let nativeOpen = null;
let frame = null;
let cleanup = null;

export function standalone() {
  try {
    if (window.navigator && window.navigator.standalone) return true;
    return ['standalone', 'fullscreen', 'minimal-ui', 'window-controls-overlay'].some(
      (m) => window.matchMedia && window.matchMedia(`(display-mode: ${m})`).matches
    );
  } catch (e) {
    return false;
  }
}

export function enabled(p = profile) {
  return (!!p && truthy(p.posa_print_same_window)) || standalone();
}

function onPosPage() {
  try {
    return POS_PAGE.test(window.location.pathname);
  } catch (e) {
    return false;
  }
}

// The /printview address with trigger_print removed (we print it ourselves), or
// null when the address is not a print view of this site.
export function printviewUrl(url) {
  try {
    const u = new URL(String(url), window.location.href);
    if (u.origin !== window.location.origin) return null;
    if (!/\/printview\/?$/.test(u.pathname)) return null;
    u.searchParams.delete('trigger_print');
    return u.toString();
  } catch (e) {
    return null;
  }
}

// A stand-in for the print window, so callers that add a load listener or
// call print()/close() on it keep working (the frame prints by itself).
function fakeWindow() {
  const noop = () => {};
  return {
    addEventListener: noop,
    removeEventListener: noop,
    print: noop,
    close: noop,
    focus: noop,
    closed: false,
    document: { write: noop, open: noop, close: noop },
  };
}

function removeFrame() {
  if (cleanup) clearTimeout(cleanup);
  cleanup = null;
  if (frame && frame.parentNode) frame.parentNode.removeChild(frame);
  frame = null;
}

// Load the print view in a hidden frame and open the print dialog for it.
// `onFail` runs when the frame cannot be printed (then the old window opens).
export function printInFrame(url, onFail) {
  const src = printviewUrl(url);
  if (!src) return false;
  removeFrame();
  const f = document.createElement('iframe');
  f.setAttribute('aria-hidden', 'true');
  f.setAttribute('tabindex', '-1');
  f.title = 'print';
  // not display:none: a hidden frame must still lay out to print
  f.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0;opacity:0;pointer-events:none';
  frame = f;
  let done = false;
  f.addEventListener('load', () => {
    if (done || frame !== f) return;
    done = true;
    let w;
    try {
      w = f.contentWindow;
      // throws when the frame shows a browser error page (server not reachable)
      void w.document.readyState;
    } catch (e) {
      removeFrame();
      if (onFail) onFail(e);
      return;
    }
    const go = () => {
      if (frame !== f) return;
      try {
        w.focus();
        w.print();
      } catch (e) {
        removeFrame();
        if (onFail) onFail(e);
        return;
      }
      // keep the frame until the dialog is closed (Chrome needs it while printing)
      try {
        w.addEventListener('afterprint', () => {
          if (frame === f) cleanup = setTimeout(removeFrame, 1000);
        });
      } catch (e) {
        // ignore
      }
      cleanup = setTimeout(() => frame === f && removeFrame(), 120000);
    };
    // wait for web fonts of the print format, then a moment for images / QR codes
    let ready = Promise.resolve();
    try {
      if (w.document.fonts && w.document.fonts.ready) ready = w.document.fonts.ready;
    } catch (e) {
      // ignore
    }
    Promise.race([ready, new Promise((r) => setTimeout(r, 1500))]).then(() => setTimeout(go, 150));
  });
  f.src = src;
  document.body.appendChild(f);
  return true;
}

function install() {
  if (installed || typeof window === 'undefined') return;
  installed = true;
  nativeOpen = window.open.bind(window);
  window.open = function (url, ...rest) {
    if (url && enabled() && onPosPage() && printviewUrl(url)) {
      const opened = printInFrame(url, () => nativeOpen(url, ...rest));
      if (opened) return fakeWindow();
    }
    return nativeOpen(url, ...rest);
  };
}

// Called with the POS Profile when the POS loads, before qz_print.init().
export function init(posProfile) {
  profile = posProfile || null;
  install();
}
