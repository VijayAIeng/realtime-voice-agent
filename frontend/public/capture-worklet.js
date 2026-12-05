const TARGET_RATE = 16000;

const CHUNK_SAMPLES = 512;

class CaptureProcessor extends AudioWorkletProcessor {

  constructor() {
    super();
    this.ratio = sampleRate / TARGET_RATE;
    this.position = 0;
    this.sum = 0;
    this.count = 0;
    this.chunk = new Int16Array(CHUNK_SAMPLES);
    this.filled = 0;
  }

  process(inputs) {
    const channel = inputs[0][0];

    if (!channel) {
      return true;
    }

    for (const sample of channel) {
      this.sum += sample;
      this.count += 1;
      this.position += 1;

      if (this.position >= this.ratio) {
        this.position -= this.ratio;
        this.write(this.sum / this.count);
        this.sum = 0;
        this.count = 0;
      }
    }

    return true;
  }

  write(value) {
    const clipped = Math.max(-1, Math.min(1, value));
    this.chunk[this.filled] = clipped * 32767;
    this.filled += 1;

    if (this.filled === CHUNK_SAMPLES) {
      let energy = 0;

      for (const item of this.chunk) {
        energy += (item / 32768) ** 2;
      }

      const level = Math.sqrt(energy / CHUNK_SAMPLES);
      this.port.postMessage({ audio: this.chunk.buffer, level }, [this.chunk.buffer]);
      this.chunk = new Int16Array(CHUNK_SAMPLES);
      this.filled = 0;
    }
  }
}

registerProcessor("capture-processor", CaptureProcessor);
