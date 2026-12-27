// Shared by the page checks. test-pages.py puts this in front of the page's own scripts, and the checks after them.
window.pageErrors = [];
window.addEventListener('error', (event) => window.pageErrors.push(event.message || `读不到 ${event.target.src || event.target.href}`), true);
window.addEventListener('unhandledrejection', (event) => window.pageErrors.push(String(event.reason)));
for (const level of ['error', 'warn']) {
  const write = console[level];
  console[level] = (...args) => { window.pageErrors.push(`console.${level}: ${args.join(' ')}`); write.apply(console, args); };
}

const pause = (ms = 0) => new Promise((done) => setTimeout(done, ms));
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const one = (selector, root = document) => {
  const found = root.querySelector(selector);
  if (!found) throw new Error(`页面上没有 ${selector}`);
  return found;
};
const check = (value, message) => { if (!value) throw new Error(message); };
const same = (got, want, message) => check(JSON.stringify(got) === JSON.stringify(want),
  `${message}：得到 ${JSON.stringify(got).slice(0, 300)}，应为 ${JSON.stringify(want).slice(0, 300)}`);
const type = (field, value) => { field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })); };
const press = (target, key) => target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));

// Text contrast as WCAG counts it, from what the browser computed. Text over an image or a gradient is left out.
const channels = (color) => (color.match(/[\d.]+/g) || []).map(Number);
const luminance = (rgb) => rgb.slice(0, 3).map((v) => v / 255)
  .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  .reduce((total, v, i) => total + v * [0.2126, 0.7152, 0.0722][i], 0);
function backdrop(node) {
  for (let at = node; at; at = at.parentElement) {
    const style = getComputedStyle(at);
    if (style.backgroundImage !== 'none') return null;
    const color = channels(style.backgroundColor);
    if (color.length === 3 || color[3] === 1) return color;
    if (color[3] > 0) return null;
  }
  return [255, 255, 255];
}
function contrast(node) {
  const back = backdrop(node);
  if (!back) return null;
  const [light, dark] = [luminance(channels(getComputedStyle(node).color)), luminance(back)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}
// Below 4.5, or 3 for large text (24px, or 18.66px bold).
const needed = (style) => (parseFloat(style.fontSize) >= (Number(style.fontWeight) >= 700 ? 18.66 : 24) ? 3 : 4.5);
function faint(root = document.body) {
  return all('*', root).filter((node) => [...node.childNodes].some((child) => child.nodeType === 3 && child.data.trim())
    && !['SCRIPT', 'STYLE'].includes(node.tagName) && !node.closest('[disabled], [aria-hidden="true"], svg')
    && node.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
    .map((node) => ({ node, ratio: contrast(node) }))
    .filter(({ node, ratio }) => ratio !== null && ratio < needed(getComputedStyle(node)))
    .map(({ node, ratio }) => `${node.tagName.toLowerCase()}.${node.className}「${node.textContent.trim().slice(0, 12)}」${ratio.toFixed(2)}`);
}

async function runChecks(checks) {
  const result = {};
  for (const [name, body] of Object.entries(checks)) {
    try {
      window.pageErrors.length = 0;
      await body();
      result[name] = window.pageErrors.length ? `页面脚本报错：${window.pageErrors.join('；')}` : 'ok';
    } catch (error) {
      result[name] = `${error.message}${window.pageErrors.length ? `（页面脚本报错：${window.pageErrors.join('；')}）` : ''}`;
    }
  }
  const out = document.createElement('script');
  out.type = 'application/json';
  out.id = 'check-result';
  out.textContent = JSON.stringify(result).replace(/</g, '\\u003c');
  document.body.append(out);
}
