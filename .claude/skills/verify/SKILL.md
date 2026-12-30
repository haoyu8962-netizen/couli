---
name: verify
description: 真的把这个仓库的东西跑起来看一眼——看板、品牌展示页、文档站。改了 scripts/kanban.py、scripts/kanban/、design/、brand.config.json、site/ 或规划表格的表头之后，在说「改好了」之前用它；scripts/check.sh 只证明脚本和数据没坏，不证明页面能用。
---

# 把改动真的跑起来看

`bash scripts/check.sh` 通过只说明解析、生成物和单元测试没坏。页面是不是还能用，要打开看。按改到的地方选下面
对应的一节；都没改到就不需要这个技能。

每一节做完，在 PR 说明里写清三件事：打开了哪个地址、操作了什么、浏览器控制台有没有报错。没打开过就写没打开过，
不要把 check.sh 通过说成页面验证过。

## 看板（改了 scripts/kanban.py、scripts/kanban/，或规划表格的表头、章节标题、状态写法）

```sh
python3 scripts/kanban.py --check --local --fetch 0   # 先看有没有 WARN：本仓库的某张表、某节或某列读不到了；NOTE 只是提示
python3 scripts/kanban.py --local --fetch 0 --port 8766
```

打开 http://127.0.0.1:8766/ ，把五页（规划完成度、开发任务看板、待办与未决、平台能力验证、任务清单）各点一遍，
在你改到的那张表对应的页面上核对条目数和状态与文档原文一致。`--local` 读本机文件，不加它看到的是远端主干，
看不到你还没合并的改动。

云端会话里旁边没有代码仓库和客户端仓库：页面会写明读不到台账、开发状态未知，这是正常的，只核对规划这一侧。

要跑离线的页面交互检查：

```sh
python3 scripts/kanban.py --local --fetch 0 --export "$TMPDIR/board.html"   # 快照里有本机路径，导出到仓库外面
node scripts/test-kanban-ui.js "$TMPDIR/board.html" "$TMPDIR/checks.js"     # 生成检查脚本；目标文件已存在会报错
playwright-cli run-code --filename "$TMPDIR/checks.js"
```

## 品牌展示页（改了 design/tokens/、design/brand/、brand.config.json）

```sh
python3 scripts/sync-brand.py          # 重新生成 variables.css 与 brand-config.js，这两份不手改
python3 scripts/sync-brand.py --check
python3 -m http.server 8765 --bind 127.0.0.1 --directory design
```

打开 http://127.0.0.1:8765/brand/index.html ，浅色和深色各看一遍，点你改到的色块、图标或控件。交互检查：
在刚打开的页面上运行 `playwright-cli run-code --filename scripts/test-brand-ui.js`。

## 文档站（改了 site/，或 scripts/sync-oink-docs.py、scripts/sync-dev-lanes.py）

```sh
python3 scripts/sync-oink-docs.py --no-fetch           # 先同步：生成的页面不入库，新检出里没有，直接 --check 会失败
python3 scripts/sync-oink-docs.py --check --no-fetch
python3 scripts/sync-oink-docs.py --serve --no-fetch   # 需要 hugo；没装就只做上面两步并在 PR 里写明没看页面
```

打开 http://127.0.0.1:1313/ ，看你改到的页面和它的菜单入口。`site/content/devlog/now.md`、`lanes.md` 是脚本
生成的，不手改，也不入库。

## 只改了规划文档的正文

不用起服务。运行 `bash scripts/check.sh`，再用 `git diff --stat` 确认只动了打算动的文件。

## 跑不起来的时候

没有浏览器、没有 playwright-cli、没有 hugo、端口被占：不要改检查或绕过去。在 PR 说明里写清哪一步没做、为什么，
让负责人知道这部分没有被看过。
