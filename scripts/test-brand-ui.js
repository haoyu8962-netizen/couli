async page => {
  // Run on the freshly opened preview with playwright-cli run-code --filename scripts/test-brand-ui.js.
  const view = page.locator('#app-view');
  const tabs = page.getByRole('navigation', {name: '示例 App 导航'});
  const click = (root, name) => root.getByRole('button', {name, exact: true}).click();
  const check = (value, reason) => { if (!value) throw new Error(reason); };
  const theme = page.locator('[data-brand-value]');
  for (const colorScheme of ['dark', 'light']) {
    await page.emulateMedia({colorScheme});
    await page.waitForFunction(() => {
      const target = document.querySelector('[data-brand-value]');
      const variable = window.COULI_BRAND.semantics[target.dataset.brandValue].cssVariable;
      return target.textContent === getComputedStyle(target).getPropertyValue(variable).trim();
    }, undefined, {timeout: 2500});
    check(await theme.isVisible(), 'missing color label');
  }

  await click(tabs, '订单');
  await click(view, '找回订单');
  const number = view.locator('[name="orderNumber"]');
  const feedback = view.locator('#find-feedback');
  const neutral = async () => !await feedback.innerText() && await number.getAttribute('aria-invalid') === null;
  await click(view, '预览找回申请');
  check(await number.getAttribute('aria-invalid') === 'true', 'empty number passed');
  await click(view, '填入示例订单');
  check(await neutral(), 'filled example kept a stale error');
  await click(view, '预览找回申请');
  check(await number.getAttribute('aria-invalid') === 'false', 'example failed');
  await number.fill('123');
  check(await neutral(), 'edited order kept stale confirmation');
  await number.fill('DEMO-0812');
  await view.getByRole('combobox').selectOption({label: '京东'});
  await page.locator('#ai-available').uncheck();
  check(await number.inputValue() === 'DEMO-0812' && await view.getByRole('combobox').inputValue() === '京东',
        'setting change lost the order draft');
  await page.locator('#ai-available').check();
  await click(tabs, '首页');
  await click(view, '搜索');
  const search = view.getByRole('searchbox');
  await search.fill('保温杯');
  await click(view, '京东');
  check(await search.inputValue() === '保温杯', 'filter lost unsubmitted search');
  const summary = view.locator('#search-summary');
  check(await view.locator('.product').count() === 1 && /京东.*1 件/.test(await summary.innerText()),
        'filtered count or platform is wrong');
  await click(view, '搜索');
  await click(view, '京东');
  check(await view.locator('.product').count() === 0 && /京东.*保温杯.*0 件/.test(await summary.innerText()),
        'no-match summary is wrong');
  await click(view, '查看全部示例');
  check(await search.inputValue() === '' && await view.locator('.product').count() === 3, 'explicit reset failed');
  return 'PASS theme, order feedback, same-page drafts, filters, empty results and reset';
}
