// Just the few parts of Cloudflare's runtime this server touches.
declare module 'cloudflare:workers' { export class DurableObject<E = unknown> { constructor(ctx: DurableObjectState, env: E); protected ctx: DurableObjectState; protected env: E } }
interface DurableObjectState { acceptWebSocket(s: WebSocket): void; getWebSockets(): WebSocket[]; setWebSocketAutoResponse(p: WebSocketRequestResponsePair): void; getWebSocketAutoResponseTimestamp(s: WebSocket): Date | null; storage: { setAlarm(at: number): Promise<void> } }
declare class WebSocketRequestResponsePair { constructor(ask: string, answer: string) }
interface DurableObjectNamespace<T> { idFromName(n: string): unknown; get(id: unknown): { fetch(r: Request): Promise<Response> } & Partial<T> }
interface WebSocket { accept(): void; serializeAttachment(v: unknown): void; deserializeAttachment(): unknown }
declare class WebSocketPair { 0: WebSocket; 1: WebSocket }
interface ResponseInit { webSocket?: WebSocket }
