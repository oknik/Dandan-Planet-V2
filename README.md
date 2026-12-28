# Dandan-Planet-V2

The course project of Generative Software Requirements Engineering, 2026 fall.

## Overview

Dandan Planet (蛋蛋星球) is a WeChat mini program for early learning, designed for children aged 3 to 6. Children choose what to explore, and an egg-shaped helper gives spoken hints step by step when they get stuck. The front end is written in WXML, WXSS and JavaScript, and the back end uses Python with Flask and SQLite.

- **Math**: numbers, counting, comparing, and simple addition and subtraction, with difficulty that follows the child's answers.
- **Chinese**: pinyin, and Chinese characters with stroke-by-stroke writing practice.
- **English**: letters, and picture word cards grouped by topic.
- **Reading**: bilingual picture books that read aloud when tapped.
- **Drawing**: a sketch board that suggests what the child drew from 100 categories, and a gallery that keeps past drawings.
- **Parent center**: daily and continuous time limits, rest hours, activity records and PDF reports, behind a separate parent verification.

The requirements are described in the SRS document in the `documents` folder. The sections below, in Chinese, cover setup, testing and feature details.

## 目录与入口

| 位置 | 用途 |
| --- | --- |
| `miniprogram/` | 微信小程序源码、组件、前端资源和 npm 依赖 |
| `backend/` | Flask 服务、数据、静态资源和资源生成脚本 |
| `tests/` | Python 和 JavaScript 回归测试 |
| `documents/` | 软件需求规格说明书（SRS） |

在微信开发者工具中打开包含 `project.config.json` 的项目根目录。配置中的 `miniprogramRoot` 指向 `miniprogram/`，小程序内仍使用 `/pages/...` 路由。需要重新安装前端依赖时，在根目录执行 `npm --prefix miniprogram ci`，然后在开发者工具中选择“工具 → 构建 npm”。

## 本地启动后端

在项目根目录执行：

```powershell
python -m pip install -r backend/requirements.txt
python backend/app.py
```

后端默认监听 `http://0.0.0.0:8000`，本机可访问 `http://127.0.0.1:8000/health` 检查服务状态。第一次启动会在 `backend/data/se_project.db` 创建 SQLite 数据库，并创建一个测试账号，手机号和密码均为 `13800000000`。

可以用 `DANDAN_PORT` 修改端口，用 `DANDAN_DB_PATH` 修改 SQLite 文件位置。需要连接已有数据库时设置 `DANDAN_DATABASE_URL`。

真机调试时，将 `miniprogram/app.js` 中的 `globalData.apiBaseUrl` 设为设备能访问的后端地址。更换网络后请检查该地址。

如果手机访问受 Windows 防火墙阻挡，可在管理员 PowerShell 中运行 `.\backend\enable-lan-debug-firewall.ps1`，为私有网络放行 8000 端口。

本地验证码接口会直接在响应中返回验证码，方便注册和验证码登录测试。

### 本地资源

- 语音使用 edge-tts 的中文云夏、英文 Maisie 合成童声。拼音、数学、汉字、英语词卡及常用引导音频随小程序打包。双语绘本从 `backend/static/child/read/world/` 加载音频，每页预加载两种语言。
- 动态语音按音色和文本缓存到 `backend/audio/`。童声不可用时提示重试，不使用 Windows 系统语音。`DANDAN_DISABLE_EDGE_TTS=1` 只关闭在线合成。后端首次初始化数据库后，可执行 `python backend/precache_voices.py --dry-run` 检查缓存，去掉 `--dry-run` 可补齐缺失的语音。
- 新上传的绘画原图仅临时用于识别。登录后提交的非空画作会在数据库中保存缩略图，家长验证后可查看。`backend/uploads/cards/` 用于公开的通用卡通图卡。
- 本地数据库、`backend/data/private-fox/` 分级绘本、语音缓存和上传目录由 Git 忽略。迁移电脑时，如需保留这些内容，请另行备份。

### 初始化学习数据

本地后端会在数据库为空时自动导入仓库中已有的中文、数学、英语和绘本数据。也可以显式设置：

```powershell
$env:DANDAN_SEED_DATA = "1"
python backend/app.py
```

若要跳过资源导入，可以设置 `$env:DANDAN_SEED_DATA = "0"`。

更多需求细节见 `documents` 目录中的 SRS 文档。


## 学习时间与探索足迹

更新前后端后重新登录。后端启动时自动创建 study_visits 和 study_events 表，不用重建数据库。登录接口签发独立的学习凭证，最长有效期 7 天。多进程部署需配置相同的随机环境变量 DANDAN_STUDY_SECRET，未配置时重启后需要重新获取学习凭证，已记住设备的账号会尝试自动恢复。家长凭证仍单独验证。

- 只有实际练习页在前台的时间计入时长。菜单、家长中心和后台停留不计时。每 15 秒同步一次，隐藏或离开时补报，同次访问按标识更新。离线记录在同账号下次进入时重传。无法校验规则时暂停学习。旧版日志保留，无法恢复历史漏计。
- 北京时间零点更新每日额度。离开练习满 10 分钟重置连续时长。新账号默认禁用 22:00 至次日 6:00，家长可以清除。禁用时段含起点、不含终点，支持跨夜。清除时段后需保存。到限返回首页，仍可访问家长中心。
- 点击跟读只代表点击播放。家长中心展示最近 50 条探索足迹，PDF 列出最近 12 条文字记录。识别前三名的最高相似度低于 0.67 或前两名差值小于 0.045 时采用不确定提示，最终由孩子选图。阈值为初始经验值。
- 回归测试使用 `python -m pytest tests/test_study.py -q` 和 `node --test tests/study-tracker.test.js`。

## 儿童自主探索体验

更新后重启 Flask 并重新编译小程序。新表 child_devices 和 study_activity 会随 db.create_all 创建。原账号首次登录后记住当前设备。设备密钥本地保存，服务端只存摘要，30 天未恢复后过期。修改密码可使旧的设备恢复凭证失效。家长中心提供退出该设备的入口，家长验证仍独立进行。请勿把本地测试验证码服务或 HTTP 调试地址直接用于生产。

建议按以下路径验收。

1. 登录，关闭后再打开。进入儿童首页，点右上角蛋蛋反复听提示，进入学习页。首次进入某页自动引导。同一账号按设备记忆。
2. 数学 → 比大小或算一算。连续答错三次，依次听策略、看数量提示、看正确选项。选对后可以主动换题。练习页 10 秒无触摸时提示助手，20 秒后读提示，35 秒后进一步说明，60 秒后暂停估算互动时间，仍扣减屏幕额度。
3. 画画 → 选图 → 数数 → 点图标记数量 → 返回画板。部分图卡还可进入本地汉字描写。清空后立即点撤销恢复。临时跳转到数数或写字再返回时保留画面。退出小画家后清空画布和撤销记录，再次进入从空白画布开始。绘本保留最后点读页，英语按主题保留上次单词位置。
4. 家长中心设置连续上限 1 分钟，进入练习页，检查剩余 30 秒提醒、到限退出、探索小结和重进拦截。若剩余时间足够，还会有 2 分钟提醒。断网时可重新检查，恢复后重新进入模块。

测试命令为 `python -m pytest tests -q` 和 `node --test tests/*.test.js`。绘本和动态语音需要小程序能访问 Flask 服务器。

## 监护人同意与密码重置

- 注册前先显示儿童信息规则，家长同意后才能填写注册信息。规则正文在 `backend/child_rules.py`，投诉邮箱是其中的 `CONTACT`。修改正文时同步更新 `VERSION`，同意记录按版本保存在 guardian_consents 表。
- 重置密码由服务端核验验证码，验证码用过即失效。
- 密码、验证码、家长验证各自连续输错 5 次后，该账号的这一项锁定 10 分钟，记录在 failed_attempts 表。重置密码成功会解除密码登录的锁定。
- 孩子性别为选填，未填写时保存为 unset。PDF 报告中的手机号隐去中间四位。

## 今日探索、作品星球与数学练习

- 首页提供三个可选活动。服务端按北京时间选取过去七个完整自然日使用时长较多、较少和随机的不同模块，同分时按账号和日期打散。首次使用无需历史数据。英语主题和汉字按日期轮换。点击卡片的小喇叭可听说明，底部自由探索仍可随时选择。
- 当天提交非空画作、完成一道数学题、写完一个字、点击英语发音或点读绘本内页，会点亮相应活动。打开页面不算完成，跳过不扣星。语音任务表示主动点击，不评估发音。
- 作品星球通过儿童学习凭证分页读取当前孩子的画作缩略图，每页 12 幅。未确认的作品不使用识别猜测命名。可查看、数图、复听已确认的名称，或参考旧作再画。再画时使用空白画布，提交后新增一幅，不覆盖原作。画册前台停留也计入时长。
- 数学小达人 → 搬苹果。选加号或减号，拖苹果到下方目标区或轻点，移动指定个数后选择答案。减法可以拿空。看图数数按 3、4、5 个递进，其他数学练习按 3、5、10 以内递进。按设备、账号、练习分别记录，搬苹果的加法和减法独立。连续三道首次独立答对，下一题提高一档。同题两次未答对后下一题降低一档。主动求助的题不累计独立答对。点简单一点可主动换到更小的数字范围。
- 本轮复用学习事件表，无需手动迁移。前后端需同步更新，旧服务无法展示新接口。

### 英语图卡

[Twemoji 16.0.1](https://github.com/jdecked/twemoji/tree/16.0.1/assets/svg) © Twitter, Inc. and other contributors，依据 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。`miniprogram/pages/English/cards/` 中以十六进制码命名的 SVG 为原版图标，未改动。其他 SVG 为项目绘制的学习示意图。
