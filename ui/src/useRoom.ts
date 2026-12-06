import { useEffect, useRef, useState } from "react";
import { openSocket } from "./api";

export type LinkState = "connecting" | "open" | "closed";

export function useRoom(
  token: string,
  caseId: string,
  role: "owner" | "supervisor",
  onTurn: () => void,
  onEvent?: (body: Record<string, unknown>) => void,
): { link: LinkState; send: (payload: object) => boolean; sendBytes: (payload: ArrayBuffer) => boolean } {
  const socketRef = useRef<WebSocket | null>(null);
  const onTurnRef = useRef(onTurn);
  const onEventRef = useRef(onEvent);
  onTurnRef.current = onTurn;
  onEventRef.current = onEvent;
  const [link, setLink] = useState<LinkState>("connecting");

  useEffect(() => {
    const ws = openSocket(token, caseId, role);
    socketRef.current = ws;
    setLink("connecting");
    ws.onopen = () => {
      if (socketRef.current === ws) setLink("open");
    };
    ws.onclose = () => {
      if (socketRef.current === ws) setLink("closed");
    };
    ws.onmessage = (message) => {
      if (socketRef.current !== ws) return;
      if (typeof message.data !== "string") return;
      const body = JSON.parse(message.data) as Record<string, unknown>;
      onEventRef.current?.(body);
      if (body.type === "turn_done") onTurnRef.current();
    };
    return () => {
      if (socketRef.current === ws) socketRef.current = null;
      ws.close();
    };
  }, [token, caseId, role]);

  function send(payload: object): boolean {
    const ws = socketRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return false;
    ws.send(JSON.stringify(payload));
    return true;
  }

  function sendBytes(payload: ArrayBuffer): boolean {
    const ws = socketRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return false;
    ws.send(payload);
    return true;
  }

  return { link, send, sendBytes };
}
