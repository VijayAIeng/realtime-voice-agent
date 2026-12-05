export class Player {

  private context: AudioContext | null = null;

  private sources = new Set<AudioBufferSourceNode>();

  private nextTime = 0;

  private blockedUpTo = 0;

  constructor(private onActiveChange: (active: boolean) => void) {}

  get busy() {
    return this.sources.size > 0;
  }

  unlock() {
    this.context ??= new AudioContext();
    void this.context.resume();
    return this.context;
  }

  play(turn: number, sampleRate: number, pcm: Int16Array) {
    if (turn <= this.blockedUpTo || pcm.length === 0) {
      return;
    }

    const context = this.unlock();
    const buffer = context.createBuffer(1, pcm.length, sampleRate);
    const channel = buffer.getChannelData(0);

    for (let index = 0; index < pcm.length; index += 1) {
      channel[index] = pcm[index] / 32768;
    }

    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);

    const startAt = Math.max(context.currentTime + 0.01, this.nextTime);
    source.start(startAt);
    this.nextTime = startAt + buffer.duration;

    if (this.sources.size === 0) {
      this.onActiveChange(true);
    }

    this.sources.add(source);

    source.onended = () => {
      if (this.sources.delete(source) && this.sources.size === 0) {
        this.onActiveChange(false);
      }
    };
  }

  stop(turn = 0) {
    this.blockedUpTo = Math.max(this.blockedUpTo, turn);
    const wasActive = this.busy;

    for (const source of this.sources) {
      source.onended = null;
      source.stop();
    }

    this.sources.clear();
    this.nextTime = 0;

    if (wasActive) {
      this.onActiveChange(false);
    }
  }

  reset() {
    this.stop();
    this.blockedUpTo = 0;
  }
}
