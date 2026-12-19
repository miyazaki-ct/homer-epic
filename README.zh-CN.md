# 荷马史诗 · 中英对照重译站

[English](README.md)

《伊利亚特》与《奥德赛》共 48 卷的静态双语阅读站。中文为散文体重译，逐段保留 Murray 英译的行号区间、可一键切换英文原文对照；人名与场景术语由统一译名表约束。

> 本站已完成 **《伊利亚特》24 卷 +《奥德赛》24 卷 = 48 卷全本**的中文重译（共 1,724 段 / 491,533 字），并通过全站独立审计（build 硬校验 PASS、审计硬残留 0）与全卷通读校对。

**线上地址**：以 Cloudflare Workers 静态资源部署（此处不写具体地址，避免把托管账号标识写进公开仓库）。

## 这个项目是什么

- **1,724 段 / 491,533 中文字**，覆盖《伊利亚特》24 卷与《奥德赛》24 卷全部。
- **1,178 条术语 + 24 个定语**。每个专名只有一个 canonical 形，废弃变体登记在案并由 build 强制拦截，因此译名不会在卷与卷之间漂移。
- **逐段对照英文**。每段都附 Murray 原文；读者可在页面内切换英文栏。
- **保留行号**。每卷记录其在 Murray 底本中的行号区间与段落数。
- **阅读端零安装**。纯 HTML / CSS / JavaScript，hash 路由，无框架、无打包器、无运行时依赖、无统计脚本。

## 为什么做这个

Murray 的 Loeb 译本（《奥德赛》1919、《伊利亚特》1924）已进入公有领域，但与现代中文译本对照阅读并不方便；而通行的中文全译本（罗念生、王焕生、陈中梅等）仍处版权保护期。本项目**只从 Murray 英译重译**，因此中文是新作、来源为公有领域文本，且任何一句都可与对照英文核查。它是阅读与研习的辅助，不替代学术校勘本。

## 目录结构

```
content/{iliad,odyssey}/NN.json     译文（唯一事实源）
sources/{iliad,odyssey}/NN.json     Murray 扫描件的 OCR 见证文本（用于覆盖度比对）
data/site.json                      站名、体例说明、两部 metadata
data/glossary.json                  统一译名表（canonical 与禁用变体）
data/books.json、data/books/*.json  生成的站点数据（构建产物，为便于直接使用而入库）
scripts/                            取源、抽取、切单元、编译、构建、审计、预览
assets/                             样式与前端渲染器
docs/screenshots/                   README 配图（线上站实拍）
```

## 构建与校验

```bash
# 校验内容并重建 data/books/*.json（失败以非零码退出）
python3 scripts/build.py

# 独立审计：引号平衡、英文残留、重复标点、长度比异常
python3 scripts/audit.py

# 生成单文件预览 dist/homer-preview.html
python3 scripts/build_preview.py

# 本地预览
python3 -m http.server 8901 --bind 127.0.0.1
```

`build.py` 会强制术语表：译文里出现禁用变体，或卷首提要、译者说明里出现，都会直接构建失败。`audit.py` 把硬性问题与软提示（长度比、上游 OCR 痕迹）分开报告，所以「无硬性问题」是明确结论。

## 部署

纯静态资源：无服务端代码、无数据库、无 KV、无对象存储。静态请求不执行 Worker 脚本，不消耗 Workers 请求额度。

```bash
# 1. 构建白名单发布目录 site-dist/（只含 index.html、assets/、data/）
python3 - <<'PY'
import shutil
from pathlib import Path
out = Path('site-dist')
if out.exists():
    shutil.rmtree(out)
out.mkdir()
shutil.copy2('index.html', out / 'index.html')
shutil.copytree('assets', out / 'assets')
(out / 'data').mkdir()
shutil.copy2('data/site.json', out / 'data/site.json')
shutil.copy2('data/books.json', out / 'data/books.json')
shutil.copytree('data/books', out / 'data/books')
PY

# 2. 部署（wrangler.toml 已设 assets.directory = ./site-dist）
npx wrangler@4 deploy
```

`wrangler.toml` 设 `upload_source_maps = false` 并关闭 `observability`，因此不发布 source map、不记录请求元数据。CSP、`nosniff`、拒绝内嵌框架、Referrer-Policy 与 `no-transform` 由发布目录里的 `_headers` 下发，同时阻止 CDN 注入分析脚本。

凭证不写入仓库，部署时从环境变量 `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` 读取。

## 底本、版权与署名

- 古希腊原文与 Loeb 版 A. T. Murray 英译（*Iliad* 1924 / *Odyssey* 1919）均属**公有领域**，可自由使用。
- 底本采用 Internet Archive 与 Perseus 数字图书馆所藏 Murray 初版原始扫描；刻意回避 20 世纪 90 年代 Dimock/Wyatt 等修订版（修订文字另有编辑权利）。
- `sources/` 下的英文是上述扫描件的 OCR 结果，用于覆盖度比对；其中的 OCR 讹误不算译文缺陷。
- **中文译文是新作**，由 AI 辅助生成并逐段对照 Murray 英文复核，以 CC BY 4.0 发布；未使用任何受版权保护的中文译本文字。
- 行号指 Murray 的 Loeb 文本，不是希腊原文行号。

## 许可

- **代码**（脚本、样式、渲染器）：MIT，见 [LICENSE](LICENSE)。
- **中文译文**（`content/`、`data/books*.json`）：CC BY 4.0，见 [LICENSE-CONTENT](LICENSE-CONTENT)。
- **Murray 英文**：公有领域。

## 已知限制

- 这是**阅读与研习的辅助**，不是校勘本：无校记、无异文、无对照希腊原文。
- 散文体，不是韵文；不复制 Murray 的断行与跨行。
- Murray 原文段落有时在句子中途断开（Loeb 分册按版面切段），中文段也照此收断，句子在下一段续上。
- 1920 年代扫描件的 OCR 缺页按卷记录在 [ROADMAP.md](ROADMAP.md)；少数卷的开头因扫描不清而以过渡性提要补缀，并在该卷译者说明中声明。
- build 仍报告一条软警告（《奥德赛》卷一见证相似度 0.801），不影响硬校验。

## 进度与勘误

逐卷状态、通读校对中修掉的问题与审计留痕见 [ROADMAP.md](ROADMAP.md)。
