const createHanziWriterContext = require('hanzi-writer-miniprogram');
const HANZI_CHAR_DATA = require('./hanzi-char-data.js');

const FALLBACK_CDNS = [
  'https://unpkg.com/hanzi-writer-data@2.0/',
  'https://fastly.jsdelivr.net/npm/hanzi-writer-data@2.0/',
];

function getWindowMetrics() {
  if (typeof wx.getWindowInfo === 'function') {
    try {
      return wx.getWindowInfo();
    } catch (e) {
      // ignore and fall back
    }
  }
  return wx.getSystemInfoSync();
}

function loadCharacterStrokeData(char, onSuccess, onError) {
  if (HANZI_CHAR_DATA[char]) {
    onSuccess(HANZI_CHAR_DATA[char]);
    return;
  }

  const app = typeof getApp === 'function' ? getApp() : null;
  const apiBaseUrl = app && app.globalData ? app.globalData.apiBaseUrl : '';
  const urls = [];

  if (apiBaseUrl) {
    urls.push(`${apiBaseUrl}/hanzi/char-data/${encodeURIComponent(char)}`);
  }
  FALLBACK_CDNS.forEach((base) => {
    urls.push(`${base}${encodeURIComponent(char)}.json`);
  });

  let idx = 0;
  const tryNext = (lastErr) => {
    if (idx >= urls.length) {
      console.error(`汉字 "${char}" 笔画数据加载失败:`, lastErr);
      if (typeof onError === 'function') {
        onError(lastErr || new Error(`Failed to load stroke data for ${char}`));
      }
      return;
    }

    const url = urls[idx++];
    wx.request({
      url,
      timeout: 5000,
      header: { 'content-type': 'application/json' },
      success(res) {
        if (res.statusCode === 200 && res.data && Array.isArray(res.data.strokes)) {
          HANZI_CHAR_DATA[char] = res.data;
          onSuccess(res.data);
        } else {
          tryNext(new Error(`Invalid response (${res.statusCode}) from ${url}`));
        }
      },
      fail(err) {
        tryNext(err);
      },
    });
  };

  tryNext();
}

function waitForCanvasReady(writerCtx, onReady, onError) {
  const startTime = Date.now();
  let manualQueryTried = false;

  const poll = () => {
    if (!writerCtx || writerCtx.isDestroyed) {
      return;
    }

    const target = writerCtx.writer && writerCtx.writer.target;
    if (target && target.getContext()) {
      onReady();
      return;
    }

    const elapsed = Date.now() - startTime;

    // 如果组件自带的异步 createSelectorQuery 尚未拿到 2D Canvas 节点，主动补一次查询初始化
    if (!manualQueryTried && elapsed >= 150 && target && target.view) {
      manualQueryTried = true;
      try {
        wx.createSelectorQuery()
          .in(target.view)
          .select('#writer-canvas')
          .fields({ node: true, size: true })
          .exec((res) => {
            if (!writerCtx || writerCtx.isDestroyed || target.getContext()) {
              return;
            }
            const info = res && res[0];
            if (info && info.node) {
              const metrics = getWindowMetrics();
              const dpr = (metrics && metrics.pixelRatio) || 2;
              const width = info.width || (writerCtx.comp && writerCtx.comp.data.width) || 100;
              const height = info.height || (writerCtx.comp && writerCtx.comp.data.height) || 100;
              target.canvas = info.node;
              target.canvas.width = width * dpr;
              target.canvas.height = height * dpr;
              target.ctx = target.canvas.getContext('2d');
              target.ctx.scale(dpr, dpr);
            }
          });
      } catch (e) {
        console.warn('手动初始化汉字画布失败:', e);
      }
    }

    if (elapsed > 3000) {
      console.error('汉字画布初始化超时');
      if (typeof onError === 'function') {
        onError(new Error('Canvas context initialization timed out'));
      }
      return;
    }

    setTimeout(poll, 16);
  };

  poll();
}

function createLocalHanziWriter(options) {
  const { id, character, page, ...restOptions } = options || {};
  if (!id || !page) {
    return null;
  }

  const comp = page.selectComponent(`#${id}`);
  if (!comp) {
    console.warn(`未找到 id 为 ${id} 的 hanzi-writer-view 组件`);
    return null;
  }

  let writerCtx = null;
  writerCtx = createHanziWriterContext({
    id,
    page,
    ...restOptions,
    charDataLoader(char, onLoad, onError) {
      loadCharacterStrokeData(
        char,
        (data) => {
          waitForCanvasReady(
            writerCtx,
            () => {
              if (!writerCtx || writerCtx.isDestroyed) {
                return;
              }
              onLoad(data);
            },
            onError
          );
        },
        onError
      );
    },
  });

  if (character) {
    writerCtx.setCharacter(character);
  }

  return writerCtx;
}

module.exports = {
  createLocalHanziWriter,
  getWindowMetrics,
  loadCharacterStrokeData,
};
