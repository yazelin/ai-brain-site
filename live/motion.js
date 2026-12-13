// 直播動作的時間與姿勢。時間是毫秒，參數由骨架平滑接到下一個姿勢。
import { WAVE_DURATION } from '../glitch2d/pet.js';

const poses = {
  listen: [
    [0, { gazeX: 0, gazeY: 0, headY: -.8, brow: .45, smile: .35 }],
    [280, { headY: 1, gazeY: .3, eyeOpen: .65 }],
    [690, { headY: -.85, gazeY: 0, eyeOpen: 1 }],
    [1080, { headY: 1, gazeY: .3, eyeOpen: .65 }],
    [1460, { headY: 0, gazeY: 0, eyeOpen: 1 }],
  ],
  'head-tilt': [[0, { tilt: 1, headZ: .9, headX: .5, gazeX: .45, gazeY: -.4, brow: .7 }]],
  'raise-hand': [
    [0, { armRaise: 1, smile: .65, brow: .4 }],
    [130, { armFold: 1 }],
    [1750, { armFold: 0 }],
    [1850, { armRaise: 0 }],
  ],
  surprised: [[0, { headY: -1, gazeX: 0, gazeY: 0, brow: 1, eyeOpen: 1, mouthOpen: .95, mouthWide: -.7 }]],
  // 骨架沒有前後位移或聳肩，用側縮、低頭和抬手臂做出退縮感。
  startled: [
    // 原畫閉嘴時嘴角本來就上揚，smile -1 壓不下來，看起來像在笑；受驚改用咧開的寬嘴（咿）＋睜大眼，跟驚訝的 O 型嘴區分。
    [0, { headY: .8, headX: 1, headZ: .9, tilt: 1, arm: 1, armRaise: .8, armFold: .5,
      gazeX: 1, gazeY: .4, brow: 1, eyeOpen: 1, mouthOpen: .55, mouthWide: 1, smile: -1 }],
    [1250, { headX: .55, headZ: .5, tilt: .6, arm: .45, armRaise: .3, armFold: .2, mouthOpen: .3 }],
  ],
  sad: [[0, { headY: 1, headZ: -.85, tilt: -.5, gazeX: -.6, gazeY: 1, brow: -.9, eyeOpen: .48, smile: -1, mouthWide: -.5 }]],
  yawn: [
    [0, { headY: -.65, eyeOpen: .2, brow: -.3, mouthOpen: 1, mouthWide: -.15 }],
    [1100, { headY: .8, eyeOpen: .45, mouthOpen: .2 }],
  ],
  'look-around': [
    [0, { headX: -1, headZ: -.55, gazeX: -1, gazeY: -.55 }],
    [650, { headX: 1, headZ: .55, gazeX: 1, gazeY: -.3 }],
    [1320, { headX: -.65, headZ: -.3, gazeX: -.85, gazeY: .45 }],
  ],
};

const durations = {
  wave: WAVE_DURATION * 1000, listen: 1800, 'head-tilt': 1700, 'raise-hand': 2200,
  happy: 2000, surprised: 1800, startled: 1700, sad: 2200, yawn: 1650, 'look-around': 2000,
};

export function createStageMotion(getPet, { schedule = setTimeout, cancel = clearTimeout } = {}) {
  let timers = [];
  let active = null;
  function stop() {
    for (const timer of timers) cancel(timer);
    timers = [];
    active = null;
    const pet = getPet();
    if (!pet) return;
    pet.stopWave();
    pet.gaze(null, null);
    pet.emote(null);
    pet.setParameters({ tilt: 0, arm: 0, armRaise: 0, armFold: 0 });
    pet.setIdle();
  }
  return {
    get active() { return active; },
    stop,
    play(action) {
      if (!Object.hasOwn(durations, action) || !getPet()) return;
      const pet = getPet();
      stop();
      active = action;
      const duration = durations[action];
      pet.setIdle(false);
      if (action === 'wave') pet.wave();
      else if (action === 'happy') pet.emote('happy', duration);
      else {
        for (const [at, values] of poses[action]) {
          if (!at) pet.setParameters(values);
          else timers.push(schedule(() => pet.setParameters(values), at));
        }
      }
      timers.push(schedule(stop, duration));
    },
  };
}
