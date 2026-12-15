/* 公開頁的「等開播」區：讀 config.json，開播前 earlyMinutes 分鐘起嵌 YouTube 直播（沒有 videoId 就用頻道目前的直播），
   更早就顯示倒數與頻道連結。設定檔只放公開資訊；串流金鑰絕不放這裡。 */
const pad = (n) => String(n).padStart(2, '0');
export function countdownText(ms) {
  if (ms <= 0) return '';
  const s = Math.floor(ms / 1000), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
  return d ? `${d} 天 ${h} 小時` : `${pad(h)}:${pad(m)}:${pad(s % 60)}`;
}
export function embedUrl(cfg) {
  if (cfg.videoId && /^[\w-]{11}$/.test(cfg.videoId)) return `https://www.youtube.com/embed/${cfg.videoId}?autoplay=1`;
  if (cfg.channelId && /^UC[\w-]{22}$/.test(cfg.channelId)) return `https://www.youtube.com/embed/live_stream?channel=${cfg.channelId}&autoplay=1`;
  return null;
}
export async function mountWatch(card, { now = () => Date.now(), url = new URL('./config.json', import.meta.url) } = {}) {
  let cfg;
  try { cfg = await (await fetch(url, { cache: 'no-cache' })).json(); } catch { return; }
  const box = document.createElement('div');
  box.id = 'watch';
  box.style.cssText = 'margin-top:14px;font-size:.95rem';
  card.append(box);
  const at = Date.parse(cfg.nextShow);
  const early = (Number(cfg.earlyMinutes) || 10) * 60000;
  let framed = false;
  const link = cfg.channelUrl && /^https:\/\/www\.youtube\.com\//.test(cfg.channelUrl)
    ? `<p style="margin-top:8px"><a href="${cfg.channelUrl}" target="_blank" rel="noopener">到 YouTube 頻道看</a></p>` : '';
  function tick() {
    const left = at - now();
    if (framed) return;
    if (Number.isFinite(at) && left > early && !location.search.includes('watch=1')) {   // ?watch=1：不等時間，直接試嵌入
      const when = new Date(at).toLocaleString('zh-TW', { month: 'numeric', day: 'numeric', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
      box.innerHTML = `<p>下一場：${when}</p><p style="font-size:1.4rem;font-weight:700;margin-top:4px">${countdownText(left)}</p>${link}`;
      return;
    }
    const src = embedUrl(cfg);
    if (!src) { box.innerHTML = link; return; }
    framed = true;
    box.innerHTML = `<iframe src="${src}" title="格莉奇直播" allow="autoplay; encrypted-media; picture-in-picture" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen style="width:min(86vw,640px);aspect-ratio:16/9;border:0;border-radius:10px;background:#000"></iframe>${link}`;
    card.style.maxWidth = 'min(92vw,680px)';
  }
  tick();
  setInterval(tick, 1000);
}
