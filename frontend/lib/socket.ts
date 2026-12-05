import { backendOrigin } from "./api";

export type ServerMessage = { type: string; [key: string]: any };

type Handlers = {
  onClose: (code: number) => void;
  onMessage: (message: ServerMessage) => void;
  onAudio: (turn: number, sampleRate: number, pcm: Int16Array) => void;
};

export class BotSocket {

  private socket: WebSocket | null = null;

  constructor(private handlers: Handlers) {}

  connect(sessionId: string | null) {
    this.close();

    const origin = backendOrigin().replace(/^http/, "ws");
    const query = sessionId ? `?session=${sessionId}` : "";
    const socket = new WebSocket(`${origin}/ws${query}`);
    socket.binaryType = "arraybuffer";

    socket.onclose = (event) => this.handlers.onClose(event.code);

    socket.onmessage = (event) => {
      if (typeof event.data === "string") {
        this.handlers.onMessage(JSON.parse(event.data));
        return;
      }

      const header = new DataView(event.data, 0, 8);

      this.handlers.onAudio(
        header.getUint32(0, true),
        header.getUint32(4, true),
        new Int16Array(event.data, 8),
      );
    };

    this.socket = socket;
  }

  get ready() {
    return this.socket?.readyState === WebSocket.OPEN;
  }

  send(message: object) {
    if (this.ready) {
      this.socket?.send(JSON.stringify(message));
    }
  }

  sendAudio(buffer: ArrayBuffer) {
    if (this.ready && this.socket && this.socket.bufferedAmount < 256000) {
      this.socket.send(buffer);
    }
  }

  close() {
    if (this.socket) {
      this.socket.onclose = null;
      this.socket.onmessage = null;
      this.socket.close();
      this.socket = null;
    }
  }
}
