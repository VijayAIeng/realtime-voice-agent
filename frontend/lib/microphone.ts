export class Microphone {

  private context: AudioContext | null = null;

  private stream: MediaStream | null = null;

  constructor(private onChunk: (audio: ArrayBuffer, level: number) => void) {}

  get active() {
    return this.context !== null;
  }

  async start() {
    if (!navigator.mediaDevices) {
      throw new Error("The microphone needs localhost or HTTPS");
    }

    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });

    this.context = new AudioContext();
    await this.context.audioWorklet.addModule("/capture-worklet.js");

    const source = this.context.createMediaStreamSource(this.stream);
    const worklet = new AudioWorkletNode(this.context, "capture-processor");
    worklet.port.onmessage = (event) => this.onChunk(event.data.audio, event.data.level);

    source.connect(worklet);
    worklet.connect(this.context.destination);
  }

  async stop() {
    this.stream?.getTracks().forEach((track) => track.stop());
    await this.context?.close();
    this.context = null;
    this.stream = null;
  }
}
