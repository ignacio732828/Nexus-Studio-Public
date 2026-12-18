// Only user-initiated events create or resume the audio context.
let enabled = false;
let context;
const notes = {complete:[523,784], confirm:[659], error:[392,330]};

export function enableSound(value) {
    enabled = value === true;
}
export function unlock() {
    if (!enabled) return;
    try {
        context ??= new AudioContext();
        if (context.state === "suspended") context.resume().catch(() => {});
    } catch { /* El navegador puede bloquear el audio. */ }
}
export function play(event) {
    if (!enabled || !context) return;
    try {
        notes[event].forEach((frequency, index) => {
            const at = context.currentTime + index * 0.085;
            const tone = context.createOscillator();
            const volume = context.createGain();
            tone.frequency.value = frequency;
            volume.gain.setValueAtTime(0, at);
            volume.gain.linearRampToValueAtTime(0.035, at + 0.012);
            volume.gain.exponentialRampToValueAtTime(0.0001, at + 0.16);
            tone.connect(volume).connect(context.destination);
            tone.start(at);
            tone.stop(at + 0.17);
        });
    } catch { /* La interacción visual funciona incluso sin salida de audio. */ }
}
