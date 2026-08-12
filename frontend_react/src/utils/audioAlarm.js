/**
 * Sentinel WebAudio Siren Alarm Synthesizer
 * Generates an industrial C4 security siren sound using browser WebAudio API.
 */

let audioCtx = null;
let sirenOsc = null;
let sirenGain = null;
let isSirenPlaying = false;

export function playSirenAlarm() {
  if (isSirenPlaying) return;

  try {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!AudioContext) return;

    if (!audioCtx) {
      audioCtx = new AudioContext();
    }

    if (audioCtx.state === 'suspended') {
      audioCtx.resume();
    }

    sirenOsc = audioCtx.createOscillator();
    sirenGain = audioCtx.createGain();

    sirenOsc.type = 'sawtooth';
    sirenOsc.frequency.setValueAtTime(800, audioCtx.currentTime);

    // Modulate pitch up and down (800Hz <-> 1400Hz)
    const now = audioCtx.currentTime;
    sirenOsc.frequency.linearRampToValueAtTime(1400, now + 0.3);
    sirenOsc.frequency.linearRampToValueAtTime(800, now + 0.6);

    sirenGain.gain.setValueAtTime(0.15, now);

    sirenOsc.connect(sirenGain);
    sirenGain.connect(audioCtx.destination);

    sirenOsc.start();
    isSirenPlaying = true;

    // Loop frequency modulation
    const lfoInterval = setInterval(() => {
      if (!isSirenPlaying || !sirenOsc) {
        clearInterval(lfoInterval);
        return;
      }
      const t = audioCtx.currentTime;
      sirenOsc.frequency.cancelScheduledValues(t);
      sirenOsc.frequency.setValueAtTime(800, t);
      sirenOsc.frequency.linearRampToValueAtTime(1400, t + 0.3);
      sirenOsc.frequency.linearRampToValueAtTime(800, t + 0.6);
    }, 600);

  } catch (e) {
    console.error('Failed to initialize WebAudio alarm:', e);
  }
}

export function stopSirenAlarm() {
  if (!isSirenPlaying) return;

  try {
    if (sirenOsc) {
      sirenOsc.stop();
      sirenOsc.disconnect();
      sirenOsc = null;
    }
    if (sirenGain) {
      sirenGain.disconnect();
      sirenGain = null;
    }
  } catch (e) {
    console.error('Error stopping siren alarm:', e);
  } finally {
    isSirenPlaying = false;
  }
}
