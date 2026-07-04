"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useRef, useState } from "react";
import type { Chip, ChipValue, PhotoMeta } from "@/lib/contract";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { loadSession, updateSession } from "@/lib/session";
import { ChipsPanel } from "@/components/projet/ChipsPanel";
import { PhotoGuide } from "@/components/projet/PhotoGuide";
import { ErrorNote, StatusLine } from "@/components/ui";

interface Message {
  role: "user" | "agent";
  text: string;
}

/** /app/projet — Greffier chat left, extracted-value chips right. */
export default function ProjetPage() {
  const router = useRouter();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [chips, setChips] = useState<Chip[]>([]);
  const [suggestions, setSuggestions] = useState<Chip[]>([]);
  const [photos, setPhotos] = useState<PhotoMeta[]>([]);
  const [pulsing, setPulsing] = useState<Set<string>>(new Set());
  const [briefComplete, setBriefComplete] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ errorFr: string; actionFr: string } | null>(null);
  const [draft, setDraft] = useState("");
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const stored = loadSession();
    if (!stored?.parcel) {
      router.replace("/app");
      return;
    }
    setSessionId(stored.sessionId);
    setBriefComplete(stored.briefComplete);
    setPhotos(stored.photos ?? []);
    try {
      const raw = window.sessionStorage.getItem(`grue.chat.${stored.sessionId}`);
      if (raw) setMessages(JSON.parse(raw) as Message[]);
    } catch {
      // no stored transcript
    }
    void api.getFields(stored.sessionId).then((out) => {
      setChips(out.chips);
      setSuggestions(out.suggestions);
    });
  }, [router]);

  useEffect(() => {
    if (sessionId) {
      window.sessionStorage.setItem(`grue.chat.${sessionId}`, JSON.stringify(messages));
    }
    logRef.current?.scrollTo({ top: logRef.current.scrollHeight });
  }, [messages, sessionId]);

  function pulse(fields: string[]) {
    setPulsing(new Set(fields));
    window.setTimeout(() => setPulsing(new Set()), 800);
  }

  async function send(e: FormEvent) {
    e.preventDefault();
    const text = draft.trim();
    if (!text || !sessionId || busy) return;
    setDraft("");
    setError(null);
    setMessages((m) => [...m, { role: "user", text }]);
    setBusy(true);
    try {
      const turn = await api.chat(sessionId, text);
      setMessages((m) => [...m, { role: "agent", text: turn.reply_fr }]);
      if (turn.brief_complete) {
        setBriefComplete(true);
        updateSession({ briefComplete: true });
      }
      const out = await api.getFields(sessionId);
      setChips(out.chips);
      setSuggestions(out.suggestions);
      pulse(turn.chip_updates.map((c) => c.field));
    } catch (err) {
      const g = toGrueError(err);
      setError({ errorFr: g.errorFr, actionFr: g.actionFr });
    } finally {
      setBusy(false);
    }
  }

  async function editField(field: string, value: ChipValue) {
    if (!sessionId) return;
    try {
      const out = await api.setField(sessionId, field, value);
      setChips(out.chips);
      setSuggestions(out.suggestions);
      pulse([field]);
    } catch (err) {
      const g = toGrueError(err);
      setError({ errorFr: g.errorFr, actionFr: g.actionFr });
    }
  }

  function addPhoto(p: PhotoMeta) {
    setPhotos((arr) => {
      const next = [...arr.filter((x) => x.role !== p.role), p];
      updateSession({ photos: next });
      return next;
    });
  }

  if (!sessionId) return null;

  return (
    <main className="mx-auto grid h-full w-full max-w-[1280px] grid-rows-[1fr_auto] gap-x-10 overflow-y-auto px-4 py-4 sm:px-6 lg:grid-cols-[7fr_5fr] lg:grid-rows-1 lg:overflow-hidden lg:py-6">
      {/* Chat */}
      <section aria-label="Conversation avec le greffier" className="flex min-h-0 flex-col">
        <div ref={logRef} className="min-h-0 flex-1 space-y-4 overflow-y-auto pb-4 pr-1">
          {messages.length === 0 && (
            <div className="mt-6">
              <p className="type-title text-[22px]">Décrivez votre projet en une phrase.</p>
              <p className="mt-2 max-w-[440px] text-[15px] leading-relaxed text-plume">
                Par exemple : «&nbsp;un abri de jardin de 12 m² derrière la maison&nbsp;». Le
                greffier pose une question à la fois et justifie chacune.
              </p>
            </div>
          )}
          {messages.map((m, i) =>
            m.role === "agent" ? (
              <p key={i} className="anim-settle max-w-[85%] text-[15.5px] leading-relaxed">
                {m.text}
              </p>
            ) : (
              <p
                key={i}
                className="anim-settle ml-auto max-w-[75%] rounded-xl border border-plume-18 bg-aile px-4 py-2.5 text-[15.5px] leading-relaxed"
              >
                {m.text}
              </p>
            ),
          )}
          {busy && <StatusLine>Le greffier relit votre réponse…</StatusLine>}
          {error && <ErrorNote errorFr={error.errorFr} actionFr={error.actionFr} />}
          {briefComplete && !busy && (
            <p className="anim-settle text-[15px]">
              <Link
                href="/app/implantation"
                className="font-[550] text-encre underline decoration-plume-40 underline-offset-4 transition-colors duration-150 hover:decoration-encre"
              >
                Placer le projet sur la parcelle →
              </Link>
            </p>
          )}
        </div>

        <form onSubmit={send} className="flex items-center gap-2 border-t border-plume-18 pt-3">
          <label htmlFor="chat-input" className="sr-only">
            Votre message au greffier
          </label>
          <input
            id="chat-input"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Votre réponse…"
            disabled={busy}
            autoComplete="off"
            className="min-w-0 flex-1 rounded-lg border border-plume-40 bg-aile px-4 py-2.5 text-[15.5px] outline-none transition-colors duration-150 placeholder:text-plume-40 focus:border-encre"
          />
          <button
            type="submit"
            disabled={busy || draft.trim() === ""}
            className="shrink-0 cursor-pointer rounded-lg border border-plume-40 bg-aile px-4 py-2.5 text-[14.5px] font-[550] transition-colors duration-150 hover:border-encre disabled:opacity-50"
          >
            Envoyer
          </button>
        </form>
      </section>

      {/* Chips + photos */}
      <aside className="hidden min-h-0 overflow-y-auto border-l border-plume-18 pl-8 lg:block">
        <ChipsPanel chips={chips} suggestions={suggestions} pulsingFields={pulsing} onEdit={editField} />
        <div className="mt-8">
          <PhotoGuide sessionId={sessionId} photos={photos} onUploaded={addPhoto} />
        </div>
      </aside>

      {/* Mobile: chips + photos below the chat */}
      <div className="mt-4 border-t border-plume-18 pt-4 lg:hidden">
        <ChipsPanel chips={chips} suggestions={suggestions} pulsingFields={pulsing} onEdit={editField} />
        <div className="mt-6">
          <PhotoGuide sessionId={sessionId} photos={photos} onUploaded={addPhoto} />
        </div>
      </div>
    </main>
  );
}
