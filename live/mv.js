// Only the local broadcast page receives settings from the relay.
export function createMVPlayer(doc, report, gain) {
  const video = doc.createElement('video');
  video.crossOrigin = 'anonymous';
  video.loop = true;
  video.playsInline = true;
  video.hidden = true;
  video.id = 'stage-mv';
  doc.body.append(video);
  let config, visible = false, playing = false, timer, failed = false;
  function volume() {
    video.volume = Math.min(1, config.volume / 100 * gain());
  }
  function stop() {
    doc.documentElement.classList.remove('mv-playing');
    clearInterval(timer);
    playing = false;
    video.pause();
  }
  function fail() {
    failed = true;
    stop();
    report('error');
  }
  video.onerror = fail;
  video.onplaying = () => {
    if (!playing) return;
    doc.documentElement.classList.add('mv-playing');
    report('playing');
  };
  function sync(show) {
    visible = show;
    if (!config?.enabled || !show) {
      if (playing) stop();
      if (!failed) report('paused');
      return;
    }
    if (failed || playing) return;
    playing = true;
    report('loading');
    volume();
    timer = setInterval(volume, 50);
    video.play().catch(e => { if (playing && e.name !== 'AbortError') fail(); });
  }
  function configure(next) {
    if (!Number.isInteger(next.port) || next.port < 1 || next.port > 65535) return;
    const restart = config && config.revision !== next.revision;
    const reload = !config || next.port !== config.port || failed;
    config = next;
    if (reload) {
      stop();
      failed = false;
      video.src = 'http://127.0.0.1:' + next.port + '/mv.mp4';
    }
    if (restart) video.currentTime = 0;
    sync(visible);
  }
  return { sync, configure, active: () => playing };
}
