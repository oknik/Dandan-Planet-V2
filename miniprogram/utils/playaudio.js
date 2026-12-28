const guideClips = require('./voices');
const downloads = new Map();
const speech = new Map();
let playing = null;
let generation = 0;
let waiting = false;

function resolveAudioUrl(path) {
  if (/^(https?:|wxfile:|file:|blob:|\/pages\/|\/utils\/voices\/)/i.test(path)) return path;
  return getApp().globalData.apiBaseUrl + (path.startsWith('/') ? '' : '/') + path;
}

// Share in-flight requests. Failed requests must remain retryable.
function cached(cache, key, load) {
  if (cache.has(key)) {
    const hit = cache.get(key);
    cache.delete(key);
    cache.set(key, hit);
    return hit;
  }
  const task = load().catch(error => {
    if (cache.get(key) === task) cache.delete(key);
    throw error;
  });
  cache.set(key, task);
  if (cache.size > 64) cache.delete(cache.keys().next().value);
  return task;
}

function prepare(path) {
  const url = resolveAudioUrl(path);
  if (!/^https?:/.test(url) || !wx.downloadFile) return url;
  return cached(downloads, url, () => new Promise((resolve, reject) => {
    wx.downloadFile({
      url, timeout:3000,
      success(res) {
        if (res.statusCode === 200 && res.tempFilePath) resolve(res.tempFilePath);
        else reject(new Error('audio download failed'));
      },
      fail:reject
    });
  })).catch(() => url); // Direct streaming if downloadFile is unavailable.
}

function phrase([text, type], clips) {
  const voice = [3,4,5].includes(type) ? 5 : 2;
  const key = (voice === 5 ? 'en:' : 'zh:') + text.trim();
  if (clips && clips.files[key]) return clips.base + clips.files[key] + '.mp3';
  if (guideClips[key]) return '/utils/voices/' + guideClips[key] + '.mp3';
  const base = getApp().globalData.apiBaseUrl;
  return cached(speech, base + '|' + key, () => new Promise((resolve, reject) => {
    wx.request({
      url:base + '/tts/get-text', method:'POST', data:{text, voice_type:voice}, timeout:10000,
      success(res) {
        const result = res.data && res.data.response;
        if (result && !result.isError && /^[\w-]+\.mp3$/.test(result.data)) {
          resolve(base + '/audio/' + result.data);
        } else reject(new Error('child voice unavailable'));
      },
      fail:reject
    });
  }));
}

function stopAudio() {
  generation++;
  waiting = false;
  if (playing) {
    const previous = playing;
    playing = null;
    previous.destroy();
  }
}

// Start both languages in parallel, but only wait for the one about to play.
function playQueue(items, failed) {
  stopAudio();
  const id = generation;
  const queue = items.map(item => typeof item === 'string' ? prepare(item) :
    item.then(prepare).catch(() => null));
  function fail() {
    if (generation !== id) return;
    stopAudio();
    if (failed) failed();
    else wx.showToast({title:'声音没连上，再点一次吧',icon:'none'});
  }
  function start(src) {
    if (generation !== id) return;
    waiting = false;
    if (!src) return fail();
    const audio = wx.createInnerAudioContext();
    playing = audio;
    audio.onError(() => {
      if (playing !== audio) return;
      for (const [url, task] of downloads) {
        task.then(file => {
          if (src === file && downloads.get(url) === task) downloads.delete(url);
        }, () => {});
      }
      fail();
    });
    audio.onEnded(() => {
      if (playing !== audio) return;
      playing = null;
      audio.destroy();
      next();
    });
    audio.obeyMuteSwitch = false;
    audio.src = src;
    if (audio.play) audio.play();
  }
  function next() {
    if (id !== generation || !queue.length) return;
    const entry = queue.shift();
    waiting = true;
    if (typeof entry === 'string') start(entry);
    else entry.then(start, fail);
  }
  next();
}

function audioPlayer(input, failed) {
  playQueue((Array.isArray(input) ? input : [input]).filter(Boolean), failed);
}
function speak(parts, failed, clips) {
  const phrases = typeof parts === 'string' ? [[parts,2]] : parts;
  playQueue(phrases.map(part => phrase(part, clips)), failed);
}
function preload(paths) {
  if (!wx.downloadFile) return;
  paths.filter(Boolean).forEach(prepare);
}
module.exports = {audioPlayer, resolveAudioUrl, speak, stopAudio, preload,
  busy: () => waiting || !!playing};
