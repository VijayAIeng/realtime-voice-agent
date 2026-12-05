import { useState, type FormEvent } from "react";

type Props = {
  micOn: boolean;
  wake: boolean;
  disabled: boolean;
  onMic: () => void;
  onSend: (text: string, speak: boolean) => boolean;
  onStop: () => void;
  onWake: (enabled: boolean) => void;
};

export function Composer({ micOn, wake, disabled, onMic, onSend, onStop, onWake }: Props) {

  const [text, setText] = useState("");
  const [speak, setSpeak] = useState(false);

  const submit = (event: FormEvent) => {
    event.preventDefault();

    if (onSend(text, speak)) {
      setText("");
    }
  };

  return (
    <div>
      <form className="flex flex-wrap gap-2" onSubmit={submit}>
        <button
          type="button"
          className={`cursor-pointer rounded-[10px] px-4 py-2 font-semibold text-ground disabled:opacity-50 ${micOn ? "bg-warm" : "bg-accent"}`}
          aria-pressed={micOn}
          disabled={disabled && !micOn}
          onClick={onMic}
        >
          {micOn ? "Stop microphone" : "Start talking"}
        </button>
        <input
          className="min-w-36 flex-1 rounded-[10px] border border-line bg-surface px-3 py-2"
          value={text}
          maxLength={2000}
          placeholder="Or type a message"
          aria-label="Message"
          onChange={(event) => setText(event.target.value)}
        />
        <button type="submit" className="button" disabled={disabled}>Send</button>
        <button type="button" className="button" onClick={onStop}>Stop</button>
      </form>
      <div className="mt-2 flex flex-wrap gap-4 text-sm text-muted">
        <label>
          <input type="checkbox" checked={speak} onChange={(e) => setSpeak(e.target.checked)} /> Speak typed replies
        </label>
        <label>
          <input type="checkbox" checked={wake} onChange={(e) => onWake(e.target.checked)} /> Wake word (say &quot;Hey bot&quot;)
        </label>
      </div>
    </div>
  );
}
