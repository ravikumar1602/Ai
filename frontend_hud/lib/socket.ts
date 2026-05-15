"use client";

export type StreamEvent = {
  type: string;
  [key: string]: unknown;
};

export class HudSocketClient {
  private ws: WebSocket | null = null;

  connect(url: string, onEvent: (event: StreamEvent) => void): void {
    if (this.ws) {
      this.ws.close();
    }
    this.ws = new WebSocket(url);
    this.ws.onmessage = (message) => {
      try {
        const parsed = JSON.parse(message.data) as StreamEvent;
        onEvent(parsed);
      } catch (_error) {
        onEvent({ type: "raw", payload: message.data });
      }
    };
  }

  send(data: Record<string, unknown>): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return;
    }
    this.ws.send(JSON.stringify(data));
  }
}
