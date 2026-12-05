"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import { Microphone } from "@/lib/microphone";
import { Player } from "@/lib/player";
import { BotSocket, type ServerMessage } from "@/lib/socket";
import type { BotState, Bubble, Metrics, Session } from "@/lib/types";

export function useAssistant() {

  const [state, setState] = useState<BotState>("offline");
  const [bubbles, setBubbles] = useState<Bubble[]>([]);
  const [partial, setPartial] = useState("");
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [facts, setFacts] = useState<Record<string, string>>({});
  const [micOn, setMicOn] = useState(false);
  const [wake, setWake] = useState(false);

  const socketRef = useRef<BotSocket | null>(null);
  const playerRef = useRef<Player | null>(null);
  const micRef = useRef<Microphone | null>(null);
  const sessionRef = useRef<string | null>(null);
  const turnRef = useRef(0);
  const wakeRef = useRef(false);
  const orbRef = useRef<HTMLDivElement>(null);

  const addBubble = useCallback((bubble: Bubble) => {
    setBubbles((list) => [...list, bubble]);
  }, []);

  const refresh = useCallback(async () => {
    try {
      setSessions(await api<Session[]>("sessions"));
      setFacts(await api<Record<string, string>>("facts"));
    } catch {
      setState("offline");
    }
  }, []);

  const connect = useCallback((id: string | null) => {
    sessionRef.current = id;
    playerRef.current?.reset();
    socketRef.current?.connect(id);
  }, []);

  useEffect(() => {
    let retry: ReturnType<typeof setTimeout>;

    const handle = (message: ServerMessage) => {
      if (message.type === "ready") {
        sessionRef.current = message.session;
        setState("idle");
        socket.send({ type: "wake", enabled: wakeRef.current });
        void refresh();
      }

      if (message.type === "state") {
        setState(message.value);
      }

      if (message.type === "partial") {
        setPartial(message.text);
      }

      if (message.type === "user") {
        setPartial("");
        turnRef.current = message.turn;
        addBubble({ role: "user", text: message.text });
      }

      if (message.type === "token") {
        setBubbles((list) => {
          const last = list[list.length - 1];

          if (last?.role === "assistant" && last.turn === message.turn) {
            return [...list.slice(0, -1), { ...last, text: last.text + message.text }];
          }

          return [...list, { role: "assistant", text: message.text, turn: message.turn }];
        });
      }

      if (message.type === "metrics") {
        setMetrics(message as unknown as Metrics);
      }

      if (message.type === "notice") {
        addBubble({ role: "notice", text: message.text });
      }

      if (message.type === "stop_audio") {
        player.stop(message.turn);
      }

      if (message.type === "done") {
        if (!player.busy) {
          setState("idle");
        }

        void refresh();
      }
    };

    const player = new Player((active) => {
      socket.send({ type: "playback", active });
      setState(active ? "speaking" : "idle");
    });

    const socket = new BotSocket({
      onMessage: handle,
      onAudio: (turn, rate, pcm) => player.play(turn, rate, pcm),
      onClose: (code) => {
        setState(code === 1013 ? "loading" : "offline");
        retry = setTimeout(() => socket.connect(sessionRef.current), 2000);
      },
    });

    const microphone = new Microphone((audio, level) => {
      orbRef.current?.style.setProperty("--level", String(Math.min(1, level * 8)));
      socket.sendAudio(audio);
    });

    socketRef.current = socket;
    playerRef.current = player;
    micRef.current = microphone;
    socket.connect(sessionRef.current);

    return () => {
      clearTimeout(retry);
      socket.close();
      player.stop();
      void microphone.stop();
    };
  }, [addBubble, refresh]);

  const toggleMic = async () => {
    const microphone = micRef.current;
    playerRef.current?.unlock();

    if (!microphone) {
      return;
    }

    if (microphone.active) {
      await microphone.stop();
      socketRef.current?.send({ type: "mic_off" });
      setMicOn(false);
      setState("idle");
      return;
    }

    try {
      await microphone.start();
      setMicOn(true);
    } catch (error) {
      await microphone.stop();
      addBubble({ role: "notice", text: `Microphone problem: ${(error as Error).message}` });
    }
  };

  const sendText = (text: string, speak: boolean) => {
    if (!text.trim() || !socketRef.current?.ready) {
      return false;
    }

    playerRef.current?.unlock();
    setState("thinking");
    socketRef.current.send({ type: "text", text: text.trim(), speak });
    return true;
  };

  const stop = () => {
    socketRef.current?.send({ type: "stop" });
    playerRef.current?.stop(turnRef.current);
    setState("idle");
  };

  const changeWake = (enabled: boolean) => {
    wakeRef.current = enabled;
    setWake(enabled);
    socketRef.current?.send({ type: "wake", enabled });
  };

  const newChat = () => {
    setBubbles([]);
    setPartial("");
    connect(null);
  };

  const openSession = async (id: string) => {
    setBubbles(await api<{ role: Bubble["role"]; content: string }[]>(`sessions/${id}`)
      .then((rows) => rows.map((row) => ({ role: row.role, text: row.content }))));
    connect(id);
  };

  const deleteSession = async (id: string) => {
    await api(`sessions/${id}`, "DELETE");

    if (id === sessionRef.current) {
      newChat();
    }

    await refresh();
  };

  const forget = async () => {
    await api("facts", "DELETE");
    await refresh();
  };

  return {
    state, bubbles, partial, metrics, sessions, facts, micOn, wake, orbRef,
    toggleMic, sendText, stop, changeWake, newChat, openSession, deleteSession, forget,
  };
}
