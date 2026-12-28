const guide = require('./guide');
// One active foreground page. Retry pending snapshots by id after a network failure.
let current = null;
let serial = Promise.resolve();
let sequence = 0;
const uid = () => Date.now().toString(36) + '-' + (++sequence) + '-' + Math.random().toString(36).slice(2);

function enqueue(ctx, item) {
  const queue = wx.getStorageSync(ctx.key) || [];
  const index = queue.findIndex(row => row.id === item.id);
  if (index < 0) queue.push(item);
  else queue[index] = item;
  wx.setStorageSync(ctx.key, queue);
}

async function renewStudyToken(ctx) {
  const app = getApp().globalData;
  const device = wx.getStorageSync('child-device');
  if (!device || current !== ctx || app.studyToken !== ctx.token) return false;
  const res = await new Promise((resolve, reject) => wx.request({
    url: ctx.url + '/auth/child-resume', method: 'POST', timeout: 6000,
    header: { 'X-Child-Device': device },
    success: resolve,
    fail: () => reject(new Error('网络没有连上，稍后再试吧')),
  }));
  if (current !== ctx || app.studyToken !== ctx.token ||
      wx.getStorageSync('child-device') !== device) return false;
  if (res.statusCode === 401) {
    wx.removeStorageSync('child-device');
    return false;
  }
  const data = res.data && res.data.response;
  if (res.statusCode !== 200 || !data || !data.study_token)
    throw new Error('暂时无法读取学习设置');
  if (!app.userInfo || data.userphone !== app.userInfo.userPhone) return false;
  app.studyToken = ctx.token = data.study_token;
  return true;
}

function sync(ctx) {
  const work = async () => {
    let policy;
    do {
      const items = (wx.getStorageSync(ctx.key) || []).slice(0, 100);
      const send = () => new Promise((resolve, reject) => wx.request({
        url: ctx.url + '/parent/study-sync', method: 'POST', timeout: 5000,
        header: { 'X-Study-Token': ctx.token }, data: { items },
        success(res) {
          const body = res.data && res.data.response;
          if (res.statusCode === 200 && body && Number.isFinite(body.remaining_ms)) resolve(body);
          else if (res.statusCode === 401) resolve(null);
          else reject(new Error('暂时无法读取学习设置'));
        },
        fail: () => reject(new Error('网络没有连上，稍后再试吧')),
      }));
      policy = await send();
      // Replay the same snapshot once without leaving the active exercise.
      if (!policy && await renewStudyToken(ctx)) policy = await send();
      if (!policy) throw new Error('请重新登录');
      const sent = new Map(items.map(row => [row.id, row.elapsed]));
      const pending = (wx.getStorageSync(ctx.key) || []).filter(row =>
        !sent.has(row.id) || sent.get(row.id) !== row.elapsed);
      wx.setStorageSync(ctx.key, pending);
      if (!pending.length) break;
    } while (true);
    return policy;
  };
  const result = serial.then(work);
  serial = result.catch(() => {});
  return result;
}

function account(ctx) {
  const now = Math.min(Date.now(), ctx.deadline);
  if (ctx.started == null) return;
  const end = Math.min(now, ctx.lastTouch + 60000);
  ctx.active += Math.max(0, end - ctx.accounted);
  ctx.accounted = now;
}

function snapshot(ctx) {
  if (!ctx.kind || ctx.started == null) return;
  account(ctx);
  const elapsed = Math.max(0, Math.min(Date.now(), ctx.deadline) - ctx.started);
  if (elapsed) enqueue(ctx, { id: ctx.id, kind: ctx.kind, label: ctx.label, start: ctx.server, elapsed, active: ctx.active });
}

function leave(page) {
  if (!current || current.page !== page) return;
  const ctx = current;
  current = null;
  guide.stop(page);
  if (page.saveDraft) page.saveDraft();
  (ctx.warnings || []).forEach(clearTimeout);
  clearTimeout(ctx.timer);
  clearTimeout(ctx.expiry);
  if (ctx.loading) wx.hideLoading();
  snapshot(ctx);
  if (ctx.kind && ctx.started != null) sync(ctx);
}

function block(ctx, message, recap) {
  if (current !== ctx) return;
  leave(ctx.page);
  if (message === '请重新登录' || !getApp().globalData.userInfo) {
    return wx.reLaunch({ url: '/pages/index/index' });
  }
  getApp().globalData.pause = { message, recap:recap || null, retry: message.includes('网络') || message.includes('暂时') };
  wx.reLaunch({ url: '/pages/rest/rest' });
}

async function refresh(ctx) {
  if (current !== ctx) return;
  const visitId = ctx.id;
  snapshot(ctx);
  try {
    const policy = await sync(ctx);
    if (current !== ctx || visitId !== ctx.id) return;
    if (ctx.loading) {
      wx.hideLoading();
      ctx.loading = false;
    }
    if (policy.reason) {
      const resume = (policy.resume || '').slice(11, 19);
      const reason = { daily: '今天的探索时间用完啦，明天见！',
        rest: '连续学习时间到啦，休息到 ' + resume + ' 再来吧。',
        disabled: '现在是休息时间，' + resume + ' 以后再来吧。' };
      return block(ctx, reason[policy.reason], policy.recap);
    }
    if (ctx.started == null) {
      ctx.started = Date.now();
      ctx.server = policy.server_ms;
      ctx.active = 0;
      ctx.lastTouch = ctx.accounted = ctx.started;
      if (!ctx.page._guiding) {
        guide.start(ctx.page);
        if (ctx.page.onStudyReady) ctx.page.onStudyReady();
      }
    }
    if (!ctx.kind) return;
    clearTimeout(ctx.expiry);
    ctx.deadline = Math.min(ctx.deadline, Date.now() + policy.remaining_ms);
    const remaining = Math.max(0, ctx.deadline - Date.now());
    (ctx.warnings || []).forEach(clearTimeout);
    ctx.warnings = [];
    for (const [ms, text] of [[120000, '还有两分钟，慢慢做完这一件事吧。'], [30000, '还有半分钟，蛋蛋要休息啦。']]) {
      if (remaining <= ms || policy.midnight) continue;
      ctx.warnings.push(setTimeout(() => {
        if (current !== ctx) return;
        if (ctx.page.saveDraft) ctx.page.saveDraft();
        guide.tell(ctx.page, text, 'sleep');
      }, remaining - ms));
    }
    ctx.expiry = setTimeout(() => {
      if (current !== ctx) return;
      clearTimeout(ctx.timer);
      ctx.loading = true;
      wx.showLoading({ title: '正在检查时间', mask: true });
      snapshot(ctx);
      // At midnight the daily budget may reset without requiring a break.
      ctx.started = null;
      ctx.id = uid();
      ctx.deadline = Infinity;
      refresh(ctx);
    }, remaining);
    if (remaining > 15500) ctx.timer = setTimeout(() => refresh(ctx), 15000);
  } catch (error) {
    if (visitId === ctx.id) block(ctx, error.message);
  }
}

function enter(page, kind, name) {
  if (current) leave(current.page);
  const app = getApp().globalData;
  const user = app.userInfo;
  current = { page, kind, id: uid(), url: app.apiBaseUrl, token: app.studyToken,
    label: name || '', loading: true, deadline: Infinity,
    key: 'study-pending-' + (user && user.userPhone) };
  if (!user || !app.studyToken) return block(current, '请重新登录');
  wx.showLoading({ title: '准备中', mask: true });
  refresh(current);
}

function studyPage(kind, name, options) {
  const { onShow, onHide, onUnload } = options;
  Page({
    ...guide.actions,
    ...options,
    noteActivity() {
      if (!current || current.page !== this) return;
      account(current);
      current.lastTouch = Date.now();
    },
    onShow(...args) {
      enter(this, kind, name && (this.data.bookName || (name + (this.data.character || this.data.letter || this.data.name || ''))));
      if (onShow) onShow.apply(this, args);
    },
    onHide(...args) {
      leave(this);
      if (onHide) onHide.apply(this, args);
    },
    onUnload(...args) {
      leave(this);
      if (onUnload) onUnload.apply(this, args);
    },
    recordStudy(kind, label, drawingId) {
      const ctx = current;
      if (!ctx || ctx.page !== this || ctx.started == null) return;
      enqueue(ctx, { id: uid(), kind, label, drawing_id: drawingId || '',
        start: ctx.server + Date.now() - ctx.started });
      sync(ctx);
    },
  });
}

module.exports = { studyPage, afterSync: () => serial };
