// Turn a local kanban.py --export snapshot into an offline Playwright CLI test.
// The HTML is served from memory. No test route is forwarded to the network.
const fs = require('node:fs');
const [, , snapshot, output] = process.argv;
if (!snapshot || !output) throw new Error('Usage: node scripts/test-kanban-ui.js board.html checks.js');
const raw = fs.readFileSync(snapshot, 'utf8');
const payload = /(<script id="board-data" type="application\/json">)([\s\S]+?)(<\/script>)/;
const board = JSON.parse(raw.match(payload)[2]);
const html = raw.replace(payload, '$1$3');
const run = 'async page => (' + verify.toString() + ')(page, ' + JSON.stringify(html) + ', ' + JSON.stringify(board) + ')';
fs.writeFileSync(output, run, { flag: 'wx', mode: 0o600 });

async function verify(page, html, board) {
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  check(!board.sources.ledger.available, 'Use a snapshot with no code repository');
  const test = await page.context().newPage();
  const errors = [];
  test.on('pageerror', error => errors.push(error.message));
  test.setDefaultTimeout(4000);
  let current = board;
  const open = async name => {
    await test.goto('https://board.invalid/?case=' + name + '#list');
    await test.locator('table.list tbody tr').first().waitFor();
  };
  const row = id => test.locator('table.list tbody tr').filter({ has: test.locator('td:first-child').filter({ hasText: new RegExp('^' + id + '$') }) });
  const csv = async () => {
    // Read the blob the actual export button creates without saving a file.
    await test.evaluate(() => {
      const create = URL.createObjectURL;
      URL.createObjectURL = blob => {
        window.csvText = blob.text();
        URL.createObjectURL = create;
        return create.call(URL, blob);
      };
      document.addEventListener('click', function capture(e) {
        if (e.target.matches('a[download]')) {
          e.preventDefault();
          document.removeEventListener('click', capture, true);
        }
      }, true);
    });
    await test.getByRole('button', { name: '导出 CSV' }).click();
    return test.evaluate(() => window.csvText);
  };
  try {
    await test.route('**/*', route => {
      const url = route.request().url();
      if (url.startsWith('https://board.invalid/?')) return route.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
      if (url.endsWith('/api/version')) return route.fulfill({ json: { version: current.version, fetched_at: current.fetched } });
      if (url.endsWith('/api/board')) return route.fulfill({ json: current });
      return route.abort();
    });
    await open('missing');
    check(await test.locator('table.list tbody tr').count() === board.tasks.length, 'missing tasks');
    for (const [id, label] of [['CT-01', '开发状态未知'], ['CT-12', '常设做法'], ['DSX-01', '规划已结案']]) {
      check(await row(id).locator('td').nth(5).innerText() === label, 'wrong state ' + id);
      check(await row(id).locator('td').nth(6).innerText() === '未知', 'unknown count ' + id);
    }
    const missing = await csv();
    check(missing.includes('"开发状态未知","未知","未知"') && !missing.includes('"未入账"'), 'missing ledger in CSV');
    await row('CT-01').click();
    check((await test.getByRole('dialog').innerText()).includes('无法核实拆分'), 'drawer claims an empty ledger');
    await test.keyboard.press('Escape');
    await test.locator('#tab-tasks').click();
    check(await test.locator('[data-scroll="task-board"] button.card').count() === board.tasks.length, 'unmapped task state');
    await test.locator('#tab-overview').click();
    const fix = test.locator('.dim').filter({ hasText: '规划/05 §3.11' });
    check(await fix.locator('.dim-pct').innerText() === '未知', 'unverified DSX progress');
    check(await fix.locator('.dim-legend .key').count() === 0, 'DSX buckets on a missing ledger');
    const line = test.locator('.dim').filter({ hasText: 'CT 接口与公共规格' });
    check(await line.locator('.dim-pct').innerText() === '未知', 'coverage without ledger');

    current = JSON.parse(JSON.stringify(board));
    const task = current.tasks.find(t => t.id === 'CT-01');
    task.ledger = [
      { id: 'CT-01a', state: 'done', state_label: '已合并', title: '一' },
      { id: 'CT-01b', state: 'void', state_label: '已作废', title: '二' },
    ];
    Object.assign(task, { state: 'merged', split_count: 1, merged_count: 1 });
    current.ledger.entries = task.ledger;
    current.sources.ledger.available = true;
    const summary = current.lines.find(l => l.id === 'CT');
    summary.covered = 1;
    summary.started = 0;
    await open('history');
    check(await row('CT-01').locator('td').nth(6).innerText() === '1 / 1', 'void task counted');
    const history = await csv();
    check(history.includes('"现有拆分都已合并","1","1","CT-01a:已合并 CT-01b:已作废"'), 'CSV lost task history');
    await row('CT-01').click();
    check((await test.getByRole('dialog').innerText()).includes('有效 1，已作废 1'), 'history not explained');
    await test.keyboard.press('Escape');
    await test.locator('#tab-overview').click();
    check(await line.locator('.dim-pct').innerText() === '1/' + summary.total, 'coverage uses started count');
    current = board;
    await open('sort');
    const ids = async () => (await test.locator('table.list tbody tr td:first-child').allTextContents()).filter(id => /^DSX-/.test(id));
    const original = await ids();
    const expected = [...original].sort((a, b) => Number(a.slice(4)) - Number(b.slice(4)));
    const heading = test.locator('table.list th').first();
    const verifyOrder = async (order, keys) => {
      check(await heading.getAttribute('aria-sort') === order, 'heading ' + order);
      check(JSON.stringify(await ids()) === JSON.stringify(keys), 'ID order ' + order);
      const saved = (await csv()).split('\r\n').map(line => line.split('","')[0].slice(1)).filter(id => /^DSX-/.test(id));
      check(JSON.stringify(saved) === JSON.stringify(keys), 'CSV order ' + order);
    };
    await verifyOrder('ascending', expected);
    await heading.locator('button').click();
    await verifyOrder('descending', [...expected].reverse());
    await heading.locator('button').click();
    await verifyOrder('ascending', expected);

    const query = test.locator('#task-query');
    await query.fill('enums/*.yaml、error-codes.yaml');
    check(await row('CT-01').count() === 1 && (await csv()).includes('"CT-01",'), 'visible title filtered out');
    await query.fill('CT-01 `enums/*.yaml');
    check(await row('CT-01').count() === 1, 'raw Markdown or ID search lost');
    await query.fill('gen.py（03');
    check(await row('CT-05').count() === 1 && (await csv()).includes('"CT-05",'), 'visible task deliverable filtered out');
    await test.locator('#tab-tasks').click();
    check(await test.getByText('CT-05', { exact: true }).count() === 1, 'missing task card for deliverable');
    await test.locator('#tab-open').click();
    await test.locator('#item-query').fill('Domains（applinks:');
    check(await test.getByText('Q-C9', { exact: true }).count() === 1, 'visible item title filtered out');

    for (const text of ['新增，docs/changes/20261005-比价说明与界面默认项.md）', 'login.help_entry、no_rebate.price_compare.help']) {
      await test.locator('#item-query').fill(text);
      check(await test.getByText('设计审查 #19', { exact: true }).count() === 1, 'visible item field filtered out: ' + text);
    }

    // Exercise the same highlighter in fields that do not always contain markup in the live plan.
    current = JSON.parse(JSON.stringify(board));
    const marked = current.tasks.find(t => t.id === 'CT-01');
    marked.deps_raw = '取决于**拆分**结果';
    marked.refs = '参照[契约](example.md)原文';
    marked.ledger = [{ id: 'CT-01a', title: '替换~~旧~~输出', state: 'todo' }];
    current.open_items.find(t => t.id === 'Q-C9').due = '截止&amp;确认';
    await open('fields');
    for (const text of ['取决于拆分结果', '参照契约原文', '替换旧输出', 'CT-01a 替换~~旧~~输出']) {
      await query.fill(text);
      check(await row('CT-01').count() === 1, 'missing rendered task field: ' + text);
    }
    await test.locator('#tab-open').click();
    await test.locator('#item-query').fill('截止&确认');
    check(await test.getByText('Q-C9', { exact: true }).count() === 1, 'visible due date filtered out');
    await test.locator('#tab-caps').click();
    const plan = test.locator('section').filter({ has: test.getByRole('heading', { name: /^验证计划/ }) });
    check(await plan.locator('tbody tr button').count() === board.caps.vtasks.length, 'keyboard entry missing');
    const first = plan.getByRole('button', { name: 'V-01', exact: true });
    await first.focus();
    await test.keyboard.press('Tab');
    check(await test.evaluate(() => document.activeElement.textContent === 'V-02'), 'verification tab order');
    await test.keyboard.press('Shift+Tab');
    for (const key of ['Enter', 'Space']) {
      await test.keyboard.press(key);
      check((await test.getByRole('dialog').innerText()).includes('完成标志'), 'missing completion criteria');
      await test.keyboard.press('Escape');
      check(await first.evaluate(button => document.activeElement === button), 'focus not restored');
    }
    await plan.locator('tbody tr').first().locator('td').nth(2).click();
    await test.getByRole('dialog').waitFor();
    await test.keyboard.press('Escape');

    // Hold a board response while refresh signals arrive. The outstanding request
    // must be followed by exactly one fresh read, even after a burst of signals.
    let reads = 0, release;
    const held = new Promise(resolve => { release = resolve; });
    const next = marker => ({
      ...board, version: marker, fetched: marker === 'C-current' ? '20:00:00' : '19:58:00', tasks: [{ ...board.tasks[0], title: marker, content: marker }],
    });
    current = next('A-initial');
    await open('poll');
    const requested = test.waitForRequest('**/api/board');
    await test.route('**/api/board', async route => {
      const n = ++reads;
      if (n === 1) await held;
      return route.fulfill({ json: next(n === 1 ? 'B-slow' : 'C-current') });
    });
    current = next('B-slow');
    const signal = () => test.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
    await signal();
    await requested;
    current = next('C-current');
    for (let i = 0; i < 4; i++) await signal();
    release();
    await test.getByText('C-current', { exact: true }).waitFor();
    check(reads === 2 && (await csv()).includes('"C-current"'), 'overlapping or missed refreshes');
    check((await test.locator('#fetched-at').textContent()).includes('20:00:00'), 'stale fetch stamp');
    await test.route('**/api/version', route => route.fulfill({ status: 503, json: { error: 'unavailable' } }), { times: 1 });
    await signal();
    await test.locator('#live[data-state="stale"]').waitFor();
    check((await csv()).includes('"C-current"'), 'lost latest data on version error');
    await signal();
    await test.locator('#live[data-state="live"]').waitFor();
    check(!errors.length, errors.join('\n'));
    return { tasks: board.tasks.length, missing: true, history: true, sorted: expected.length, keyboard: board.caps.vtasks.length, reads, errors };
  } finally {
    await test.close();
  }
}
