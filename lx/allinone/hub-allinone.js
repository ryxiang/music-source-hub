/*!
 * @name hub聚合音源
 * @description 动态加载本仓库收录的全部子音源（9 个），播放时并发对冲逐个尝试取链，谁先给出可用链接就用哪个；子源失效自动冷却跳过。子源清单由仓库每日同步自动维护。
 * @version 1.0.0
 * @author ryxiang
 * @homepage https://github.com/ryxiang/music-source-hub
 * @license MIT
 */
'use strict'

// 音质/平台声明（洛雪自定义源规范可选常量）：播放器与测试工具据此识别支持的平台。
// qs（汽水）不是洛雪标准五平台，部分工具不测它，但聚合器会透传给支持汽水的子源。
const MUSIC_QUALITY = {
  wy: ['128k', '320k', 'flac', 'flac24bit', 'hires'],
  tx: ['128k', '320k', 'flac', 'flac24bit', 'hires'],
  kw: ['128k', '320k', 'flac', 'flac24bit', 'hires'],
  kg: ['128k', '320k', 'flac', 'flac24bit', 'hires'],
  mg: ['128k', '320k', 'flac', 'flac24bit'],
  qs: ['128k', '320k', 'flac', 'flac24bit'],
}

;(function () {
  const { EVENT_NAMES, on, send, request, utils } = globalThis.lx

  /* HUB_SOURCES:BEGIN —— 此区块由 scripts/sync_upstream.py 自动维护，手工改动会在下次同步时被覆盖 */
  const HUB_SOURCES = [
    {
      "id": "lumen",
      "name": "拾光音源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/lumen/lumen.js"
    },
    {
      "id": "cosmos",
      "name": "宇宙音源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/cosmos/latest.js"
    },
    {
      "id": "xinghai",
      "name": "星海音乐源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/xinghai/latest.js"
    },
    {
      "id": "feichangdao",
      "name": "非常刀音源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/feichangdao/latest.js"
    },
    {
      "id": "hebijunge",
      "name": "六源合一",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/hebijunge/lx.plugin.js"
    },
    {
      "id": "molan",
      "name": "墨澜音乐源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/molan/latest.js"
    },
    {
      "id": "flower",
      "name": "野花音源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/flower/latest.js"
    },
    {
      "id": "grass",
      "name": "野草音源",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/grass/latest.js"
    },
    {
      "id": "fish",
      "name": "fish_music",
      "url": "https://raw.githubusercontent.com/ryxiang/music-source-hub/main/lx/fish/latest.js"
    }
  ]
  /* HUB_SOURCES:END */

  const CFG = {
    loadTimeoutMs: 20000,        // 拉取单个子源脚本超时
    refreshMs: 30 * 60 * 1000,   // 子源重新拉取周期
    resolveTimeoutMs: 12000,     // 单个子源取链超时
    hedgeDelayMs: 1500,          // 对冲间隔：1.5s 无结果即并发启动下一个子源
    maxConcurrent: 3,            // 最大并发尝试子源数
    totalTimeoutMs: 25000,       // 总超时
    failThreshold: 2,            // 连续失败 N 次进入冷却
    cooldownMs: 5 * 60 * 1000,   // 冷却时长
    validateTimeoutMs: 3500,     // 链接校验超时
    cacheTtlMs: 60 * 1000,       // 成功链接缓存
    minKbps: { '128k': 64, '320k': 160, flac: 320, flac24bit: 450, hires: 450, atmos: 240, master: 240 },
    UA: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
  }

  // ---------- 状态 ----------
  const instances = new Map()  // id -> { name, handler, sources, loadError?, loadedAt }
  let loadingPromise = null
  let lastLoadAt = 0
  const health = new Map()     // id -> { fails, cooldownUntil }
  const linkCache = new Map()  // key -> { url, by, at }
  const pending = new Map()    // key -> Promise

  // ---------- 基础工具 ----------
  function req(url, options) {
    return new Promise((resolve, reject) => {
      request(url, options || {}, (err, resp) => {
        if (err) return reject(err instanceof Error ? err : new Error(String(err && err.message || err)))
        resolve({ status: resp && resp.statusCode || 0, headers: (resp && resp.headers) || {}, body: resp && resp.body })
      })
    })
  }

  function withTimeout(promise, ms, what) {
    return new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error(what + '超时')), ms)
      promise.then((v) => { clearTimeout(t); resolve(v) }, (e) => { clearTimeout(t); reject(e) })
    })
  }

  function parseIntervalSec(v) {
    const m = /^(\d+):(\d{1,2})(?::(\d{1,2}))?$/.exec(String(v || '').trim())
    if (!m) return 0
    return m[3] ? (+m[1]) * 3600 + (+m[2]) * 60 + (+m[3]) : (+m[1]) * 60 + (+m[2])
  }

  // ---------- 子源沙盒 ----------
  function instantiateChild(child, code) {
    const captured = { handler: null, sources: null }
    const childLx = {
      VERSION: globalThis.lx.VERSION,
      EVENT_NAMES,
      request,
      utils,
      on(name, handler) {
        if (name === EVENT_NAMES.request && typeof handler === 'function') captured.handler = handler
      },
      send(name, payload) {
        if (name === EVENT_NAMES.inited && payload && payload.sources) captured.sources = payload.sources
      },
    }
    const fakeGlobal = { lx: childLx }
    // 遮蔽 globalThis/window/self，其余全局(Math/JSON/Date...)沿真实作用域链
    const factory = new Function('globalThis', 'window', 'self', code + '\n//# sourceURL=' + child.id + '.js')
    factory(fakeGlobal, fakeGlobal, fakeGlobal)
    if (!captured.handler) throw new Error('子源未注册 request 处理器')
    return captured
  }

  async function fetchCode(url) {
    const r = await req(url, { method: 'GET', timeout: CFG.loadTimeoutMs, headers: { 'User-Agent': CFG.UA } })
    if (r.status >= 400) throw new Error('HTTP ' + r.status)
    return String(r.body)
  }

  async function loadAll() {
    const results = await Promise.allSettled(HUB_SOURCES.map(async (child) => {
      const code = await fetchCode(child.url)
      return instantiateChild(child, code)
    }))
    results.forEach((r, i) => {
      const child = HUB_SOURCES[i]
      const prev = instances.get(child.id)
      if (r.status === 'fulfilled') {
        instances.set(child.id, {
          name: child.name,
          handler: r.value.handler,
          sources: r.value.sources,
          loadedAt: Date.now(),
        })
      } else if (!prev || prev.loadError) {
        // 拉取失败：保留尚可用的旧实例，仅记录错误
        instances.set(child.id, {
          name: child.name,
          handler: null,
          sources: null,
          loadError: String(r.reason && r.reason.message || r.reason).slice(0, 100),
          loadedAt: prev && prev.loadedAt || 0,
        })
      }
    })
    lastLoadAt = Date.now()
  }

  function ensureLoaded() {
    if (!loadingPromise && (instances.size === 0 || Date.now() - lastLoadAt > CFG.refreshMs)) {
      loadingPromise = loadAll().catch(() => {}).finally(() => { loadingPromise = null })
    }
    // 首次加载必须等待；后台刷新不阻塞当前请求（用旧实例）
    return instances.size === 0 ? (loadingPromise || Promise.resolve()) : Promise.resolve()
  }

  // ---------- 健康管理 ----------
  function healthOf(id) {
    if (!health.has(id)) health.set(id, { fails: 0, cooldownUntil: 0 })
    return health.get(id)
  }
  function noteSuccess(id) { health.set(id, { fails: 0, cooldownUntil: 0 }) }
  function noteFailure(id) {
    const h = healthOf(id)
    h.fails += 1
    if (h.fails >= CFG.failThreshold) {
      h.cooldownUntil = Date.now() + CFG.cooldownMs
      h.fails = 0
    }
  }

  // ---------- 链接校验（拦截明确的坏链接，存疑放行） ----------
  async function validateUrl(url, quality, musicInfo) {
    try {
      const r = await req(url, { method: 'HEAD', timeout: CFG.validateTimeoutMs, headers: { 'User-Agent': CFG.UA } })
      const st = r.status
      if (st >= 400) return { ok: false, why: 'HTTP ' + st }
      const ct = String(r.headers['content-type'] || '').toLowerCase()
      if (/html|json|xml|^text\/(plain|html)/.test(ct)) return { ok: false, why: '非音频响应(' + (ct.split(';')[0] || 'unknown') + ')' }
      const len = Number(r.headers['content-length']) || 0
      const sec = parseIntervalSec(musicInfo && musicInfo.interval)
      const min = CFG.minKbps[quality]
      if (len > 0 && sec > 0 && min && (len * 8) / sec / 1000 < min) return { ok: false, why: '码率不足(疑似降级/假无损)' }
      return { ok: true }
    } catch (e) {
      // HEAD 网络异常或播放器不支持 HEAD：存疑放行，避免误杀慢源
      return { ok: true }
    }
  }

  // ---------- 调度：对冲并发 + 冷却 + 校验 ----------
  function candidatesFor(source) {
    const now = Date.now()
    const all = []
    instances.forEach((inst, id) => {
      if (!inst.handler) return
      // 子源声明了 sources 时按声明过滤平台，未声明则默认尝试
      const declared = inst.sources && inst.sources[source]
      if (inst.sources && !declared) return
      all.push({ id, name: inst.name, handler: inst.handler, onCooldown: healthOf(id).cooldownUntil > now })
    })
    const available = all.filter((c) => !c.onCooldown)
    return available.length ? available : all // 全部冷却时兜底再试一轮
  }

  function attempt(cand, source, quality, musicInfo) {
    return withTimeout(
      Promise.resolve().then(() => cand.handler({ action: 'musicUrl', source, info: { musicInfo, type: quality } })),
      CFG.resolveTimeoutMs,
      cand.name + '取链',
    ).then(async (url) => {
      const u = typeof url === 'string' && url.trim()
      if (!u) throw new Error('返回空链接')
      const v = await validateUrl(u, quality, musicInfo)
      if (!v.ok) throw new Error('链接校验失败:' + v.why)
      return u
    })
  }

  function resolveUncached(source, quality, musicInfo) {
    const candidates = candidatesFor(source)
    if (!candidates.length) return Promise.reject(new Error('没有已加载的子音源'))
    return new Promise((resolve, reject) => {
      const errors = []
      let nextIdx = 0
      let active = 0
      let finished = false
      let hedgeTimer = null
      let totalTimer = null

      const finish = (err, val) => {
        if (finished) return
        finished = true
        clearTimeout(totalTimer)
        if (hedgeTimer) clearTimeout(hedgeTimer)
        if (err) reject(err)
        else resolve(val)
      }
      const allFailed = () => finish(new Error('全部子源未取到链接：' + errors.join('；')))
      const maybeDone = () => { if (active === 0 && nextIdx >= candidates.length) allFailed() }
      const scheduleHedge = () => {
        if (finished) return
        if (hedgeTimer) clearTimeout(hedgeTimer)
        if (nextIdx < candidates.length && active < CFG.maxConcurrent) {
          hedgeTimer = setTimeout(() => { hedgeTimer = null; launch(); scheduleHedge() }, CFG.hedgeDelayMs)
        }
      }
      function launch() {
        if (finished || active >= CFG.maxConcurrent || nextIdx >= candidates.length) return
        const cand = candidates[nextIdx++]
        active += 1
        attempt(cand, source, quality, musicInfo).then(
          (url) => { if (finished) return; active -= 1; noteSuccess(cand.id); finish(null, { url, by: cand.name }) },
          (e) => {
            if (finished) return
            active -= 1
            noteFailure(cand.id)
            errors.push(cand.name + '(' + String(e && e.message || e).slice(0, 60) + ')')
            launch()
            scheduleHedge()
            maybeDone()
          },
        )
      }
      totalTimer = setTimeout(() => finish(new Error('解析超时，请稍后重试')), CFG.totalTimeoutMs)
      launch()
      scheduleHedge()
    })
  }

  async function resolve(source, quality, musicInfo) {
    const key = String(source) + '|' + String(musicInfo && (musicInfo.songmid || musicInfo.songId || musicInfo.hash || '')) + '|' + String(quality)
    if (pending.has(key)) return pending.get(key)
    const work = (async () => {
      await ensureLoaded()
      const cached = linkCache.get(key)
      if (cached && Date.now() - cached.at <= CFG.cacheTtlMs) return cached
      linkCache.delete(key)
      const r = await resolveUncached(source, quality, musicInfo)
      linkCache.set(key, { url: r.url, by: r.by, at: Date.now() })
      return r
    })()
    pending.set(key, work)
    try {
      return await work
    } finally {
      pending.delete(key)
    }
  }

  // ---------- 对外接口 ----------
  on(EVENT_NAMES.request, (event) => {
    if (!event || event.action !== 'musicUrl') return Promise.reject(new Error('仅支持 musicUrl'))
    const info = event.info || {}
    return resolve(event.source, info.type || '128k', info.musicInfo || {}).then((r) => r.url)
  })

  const ALL_Q = ['128k', '320k', 'flac', 'flac24bit', 'hires', 'atmos', 'master']
  send(EVENT_NAMES.inited, {
    status: true,
    sources: {
      wy: { name: '网易云', type: 'music', actions: ['musicUrl'], qualitys: ALL_Q },
      tx: { name: 'QQ音乐', type: 'music', actions: ['musicUrl'], qualitys: ALL_Q },
      kw: { name: '酷我', type: 'music', actions: ['musicUrl'], qualitys: ALL_Q },
      kg: { name: '酷狗', type: 'music', actions: ['musicUrl'], qualitys: ALL_Q },
      mg: { name: '咪咕', type: 'music', actions: ['musicUrl'], qualitys: ALL_Q },
      qs: { name: '汽水', type: 'music', actions: ['musicUrl'], qualitys: ALL_Q },
    },
  })
})()
