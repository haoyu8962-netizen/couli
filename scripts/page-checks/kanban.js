// The board as the browser runs it. boardData is the snapshot test-pages.py built; the server is played by fetch below.
let served = boardData;
let reads = 0;
let gate = null;
let versionFails = false;
window.fetch = async (path) => {
  const isBoard = String(path).endsWith('api/board');
  if (isBoard) {
    reads += 1;
    const answer = served;
    if (gate) { const wait = gate; gate = null; await wait; }
    return new Response(JSON.stringify(answer));
  }
  if (versionFails) return new Response('{"error":"unavailable"}', { status: 503 });
  return new Response(JSON.stringify({ version: served.version, fetched_at: served.fetched }));
};
const signal = () => document.dispatchEvent(new Event('visibilitychange'));
const until = async (ready, what) => {
  for (let i = 0; i < 200; i += 1) { if (ready()) return; await pause(20); }
  throw new Error(`等不到：${what}`);
};
const tab = async (key) => { one(`#tab-${key}`).click(); await pause(); };
const rows = () => all('table.list tbody tr');
const ids = () => rows().map((row) => row.cells[0].textContent.trim());
const natural = (a, b) => a.localeCompare(b, 'en', { numeric: true });
async function csv() {
  const create = URL.createObjectURL;
  let saved = null;
  URL.createObjectURL = (blob) => { saved = blob; return 'data:,'; };
  const stop = (event) => { if (event.target.matches && event.target.matches('a[download]')) event.preventDefault(); };
  document.addEventListener('click', stop, true);
  all('button').find((button) => button.textContent.trim() === '导出 CSV').click();
  document.removeEventListener('click', stop, true);
  URL.createObjectURL = create;
  check(saved, '导出没有产生文件');
  return (await saved.text()).replace(/^\ufeff/, '').split('\r\n').slice(1).filter(Boolean).map((line) => line.split('","')[0].replace(/^"/, ''));
}

const checks = {
  async '每一页都能打开'() {
    await until(() => all('[role="tab"]').length > 3, '页签');
    for (const key of all('[role="tab"]').map((node) => node.id.replace('tab-', ''))) {
      await tab(key);
      check(one('#main').textContent.trim().length > 80, `${key} 页是空的`);
    }
  },
  async '清单按编号的数字大小排序，导出的次序与页面一致'() {
    await tab('list');
    const heading = one('table.list th button');
    for (const want of ['ascending', 'descending']) {
      if (one('table.list th').getAttribute('aria-sort') !== want) { heading.click(); await pause(); }
      if (one('table.list th').getAttribute('aria-sort') !== want) { one('table.list th button').click(); await pause(); }
      for (const line of ['DSX-', 'CT-', 'B1-']) {
        const shown = ids().filter((id) => id.startsWith(line));
        const sorted = [...shown].sort(natural);
        same(shown, want === 'ascending' ? sorted : sorted.reverse(), `${line} 的次序（${want}）`);
      }
      same(await csv(), ids(), `导出次序（${want}）`);
    }
  },
  async '照着页面上的标题搜得到原任务'() {
    await tab('list');
    const named = rows().map((row) => [row.cells[0].textContent.trim(), row.cells[1].textContent.trim()]);
    const marked = named.filter(([id]) => /[`*~&\[]/.test(served.tasks.find((task) => task.id === id)?.title || ''));
    check(marked.length > 0, '样本里没有带标记的标题，这一项没有查到东西');
    for (const [id, title] of marked.slice(0, 20)) {
      type(one('#task-query'), title);
      await pause(400);
      check(ids().includes(id), `搜「${title.slice(0, 40)}」找不到 ${id}`);
    }
    type(one('#task-query'), '');
    await pause(400);
  },
  async '验证计划可以用键盘打开，关闭后焦点回到原处'() {
    await tab('caps');
    const section = all('section').find((node) => /^验证计划/.test(node.querySelector('h2, h3')?.textContent || ''));
    check(section, '没有「验证计划」一节');
    const buttons = all('tbody tr', section).map((row) => row.querySelector('button'));
    check(buttons.length > 0 && buttons.every(Boolean), '有的行没有按钮，键盘打不开');
    buttons[0].focus();
    buttons[0].click();
    await pause(50);
    check(one('[role="dialog"]').textContent.includes('完成标志'), '详情里没有完成标志');
    press(document.activeElement, 'Escape');
    await pause(50);
    check(!document.querySelector('[role="dialog"]'), 'Esc 没有关掉详情');
    check(document.activeElement === all('tbody tr button', section)[0] || document.activeElement === buttons[0], '焦点没有回到原来的按钮');
  },
  async '读取变慢时旧数据不会盖住新数据'() {
    await tab('list');
    const next = (mark) => ({ ...boardData, version: mark, fetched: mark, tasks: [{ ...boardData.tasks[0], title: mark, content: mark }] });
    let release;
    gate = new Promise((done) => { release = done; });
    served = next('slow');
    reads = 0;
    signal();
    await until(() => reads === 1, '第一次读取');
    served = next('fresh');
    for (let i = 0; i < 4; i += 1) signal();
    await pause(50);
    check(reads === 1, `上一次还没读完又发了 ${reads - 1} 次`);
    release();
    await until(() => rows().length === 1 && rows()[0].textContent.includes('fresh'), '最新数据');
    await pause(100);
    check(reads === 2 && rows()[0].textContent.includes('fresh'), `一共读了 ${reads} 次，应为 2 次`);
  },
  async '读取失败时说明数据停在上次，恢复后继续'() {
    versionFails = true;
    signal();
    await until(() => one('#live').dataset.state === 'stale', '失败提示');
    check(rows().length > 0, '失败时把已有数据清掉了');
    versionFails = false;
    signal();
    await until(() => !one('#live-text').textContent.includes('停在上次'), '恢复');
    served = boardData;
    signal();
    await until(() => rows().length > 1, '完整数据');
  },
  async '来源可能落后时右上角不写「实时」'() {
    const planning = { ...boardData.sources.planning, note: '拉取失败' };
    served = { ...boardData, version: 'lag', sources: { ...boardData.sources, planning } };
    signal();
    await until(() => one('#live-text').textContent.includes('拉取失败'), '落后提示');
    same(one('#live').dataset.state, 'stale', '状态');
    served = boardData;
    signal();
    await until(() => !one('#live-text').textContent.includes('拉取失败'), '恢复');
  },
  async '清单往下滚时表头还看得见'() {
    await tab('list');
    window.scrollTo(0, 3000);
    await pause(50);
    check(window.scrollY > 1000, '清单太短，这一项没有查到东西');
    const heading = one('table.list th').getBoundingClientRect();
    const bar = one('.topbar').getBoundingClientRect();
    check(heading.top >= bar.bottom - 2 && heading.top < bar.bottom + 60, `表头在 ${heading.top}，顶栏底边在 ${bar.bottom}`);
    window.scrollTo(0, 0);
  },
  async '浅色和深色下文字都看得清'() {
    for (const theme of ['light', 'dark']) {
      document.documentElement.dataset.theme = theme;
      one('#toast').hidden = false;
      one('#toast').textContent = '来源有变化';
      for (const key of all('[role="tab"]').map((node) => node.id.replace('tab-', ''))) {
        await tab(key);
        const weak = faint();
        check(!weak.length, `${theme} ${key}：${weak.length} 处对比度不够：${weak.slice(0, 5).join('，')}`);
      }
    }
    delete document.documentElement.dataset.theme;
  },
};
runChecks(checks);
