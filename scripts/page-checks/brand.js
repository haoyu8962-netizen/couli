// The interactive brand page (design/brand/index.html): what a visitor did must not leave stale text behind.
const view = one('#app-view');
const button = (name, root = view) => {
  const found = all('button', root).find((node) => (node.getAttribute('aria-label') || node.textContent).trim() === name);
  if (!found) throw new Error(`没有按钮「${name}」`);
  return found;
};
const to = async (screen) => { one(`.tabbar [data-screen="${screen}"]`).click(); await pause(); };
const openSearch = async () => {
  await to('home');
  one('[data-form="search"]', view).requestSubmit();
  await pause();
};
const number = () => one('[name="orderNumber"]', view);
const neutral = () => !one('#find-feedback').textContent && number().getAttribute('aria-invalid') === null;

const checks = {
  async '颜色说明跟着当前主题'() {
    const target = one('[data-brand-value]');
    const variable = COULI_BRAND.semantics[target.dataset.brandValue].cssVariable;
    const shown = [];
    for (const theme of ['dark', 'light']) {
      document.documentElement.dataset.theme = theme;
      window.CouliBrand.applyAssets(document);
      await pause(100);
      const now = getComputedStyle(target).getPropertyValue(variable).trim();
      same(target.textContent.trim(), now, `${theme} 下的色值`);
      shown.push(now);
    }
    check(shown[0] !== shown[1], '两种主题的色值一样，这一项没有查到东西');
    delete document.documentElement.dataset.theme;
  },
  async '来源文字的颜色取自品牌角色'() {
    await openSearch();
    document.documentElement.style.setProperty('--brand-source-text', 'rgb(1, 2, 3)');
    same(getComputedStyle(one('.source', view)).color, 'rgb(1, 2, 3)', '改了角色之后的来源文字颜色');
    document.documentElement.style.removeProperty('--brand-source-text');
  },
  async '改了单号就不再显示上一个号码的校验结果'() {
    await to('orders');
    button('找回订单').click();
    await pause();
    button('预览找回申请').click();
    same(number().getAttribute('aria-invalid'), 'true', '空单号');
    button('填入示例订单').click();
    check(neutral(), '填入示例后还留着上次的错误');
    button('预览找回申请').click();
    same(number().getAttribute('aria-invalid'), 'false', '示例单号');
    type(number(), '123');
    check(neutral(), '改了号码后还显示通过');
  },
  async '同一页里改设置不丢没提交的内容'() {
    type(number(), 'DEMO-0812');
    const platform = one('select', view);
    platform.value = '京东';
    platform.dispatchEvent(new Event('change', { bubbles: true }));
    one('#ai-available').click();
    await pause();
    same([number().value, one('select', view).value], ['DEMO-0812', '京东'], '草稿');
    one('#ai-available').click();
    await pause();
  },
  async '筛选后的说明写的是实际的平台和件数'() {
    await openSearch();
    const summary = () => one('#search-summary').textContent;
    const cards = () => all('.product', view).length;
    const total = cards();
    type(one('#search-input'), '保温杯');
    button('京东').click();
    await pause();
    same(one('#search-input').value, '保温杯', '没提交的搜索词');
    check(summary().includes('京东') && summary().includes(`${cards()} 件`), `说明是「${summary()}」，页面上有 ${cards()} 件`);
    one('[data-form="search"]', view).requestSubmit();
    await pause();
    button('京东').click();
    await pause();
    check(cards() === 0 && /京东.*保温杯.*0 件/.test(summary()), `没有结果时的说明：「${summary()}」`);
    one('[data-action="reset-search"]', view).click();
    await pause();
    same([one('#search-input').value, cards()], ['', total], '重置后');
  },
  async '浅色和深色下文字都看得清'() {
    for (const theme of ['light', 'dark']) {
      document.documentElement.dataset.theme = theme;
      for (const screen of ['home', 'orders', 'me']) {
        await to(screen);
        const weak = faint();
        check(!weak.length, `${theme} ${screen}：${weak.length} 处对比度不够：${weak.slice(0, 5).join('，')}`);
      }
    }
  },
};
runChecks(checks);
