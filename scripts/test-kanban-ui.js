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
      if (url.endsWith('/api/version')) return route.fulfill({ json: { version: current.version } });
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
    check(!errors.length, errors.join('\n'));
    return { tasks: board.tasks.length, missing: true, history: true, errors };
  } finally {
    await test.close();
  }
}
