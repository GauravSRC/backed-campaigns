import {
  ArrowRight,
  ArrowUpRight,
  LockKeyhole,
  LoaderCircle,
  Sparkles,
} from "lucide-react";
import { Glyph, BrandArt } from "./Illustration";
export const examples = [
  [
    "Sunscreen launch",
    "Lifestyle · ₹10 lakh",
    "We are launching a sunscreen for college students with ₹10 lakh.",
  ],
  [
    "Headphone launch",
    "Technology · ₹8 lakh",
    "Launch wireless headphones for commuters with ₹8 lakh.",
  ],
  [
    "Gaming campaign",
    "Gaming · ₹6 lakh",
    "Promote a mobile game with ₹6 lakh and a cautious plan.",
  ],
];
type Props = {
  value: string;
  set: (s: string) => void;
  submit: () => void;
  busy: boolean;
  resume?: () => void;
  error: React.ReactNode;
};
export default function Brief({
  value,
  set,
  submit,
  busy,
  resume,
  error,
}: Props) {
  return (
    <main className="welcome">
      <div className="hero">
        <BrandArt />
        <h1>
          Plan your creator spend<span>.</span>
        </h1>
        <p>
          Describe your campaign. Get a creator shortlist, a budget split and a
          view forecast.
        </p>
      </div>
      <form
        className="prompt"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <textarea
          maxLength={600}
          rows={3}
          required
          minLength={2}
          aria-label="Campaign brief"
          autoFocus={false}
          value={value}
          onChange={(e) => set(e.target.value)}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder="We’re launching a sunscreen for college students with ₹10 lakh…"
        />
        <div className="row between">
          <span className="hint">
            <Sparkles size={16} /> Include your product, audience and budget
          </span>
          <button className="primary" disabled={busy}>
            {busy ? (
              <>
                <LoaderCircle className="spin" size={18} />
                Planning…
              </>
            ) : (
              <>
                Build plan <ArrowRight size={18} />
              </>
            )}
          </button>
        </div>
      </form>
      {error}
      <p className="privacy">
        <LockKeyhole size={13} /> Use fictional briefs. Gemini may use inputs to
        improve its services.
      </p>
      <div className="row between try">
        <h2>Try an example</h2>
        {resume && (
          <button className="link" onClick={resume}>
            Resume last plan <ArrowRight size={15} />
          </button>
        )}
      </div>
      <div className="samples">
        {examples.map(([name, details, text], i) => (
          <button
            disabled={busy}
            key={name}
            className={"sample s" + i}
            onClick={() => {
              set(text);
              document.querySelector("textarea")?.focus();
            }}
          >
            <div className="tile">
              <Glyph n={i} />
            </div>
            <div>
              <strong>{name}</strong>
              <small>{details}</small>
            </div>
            <ArrowUpRight size={15} />
          </button>
        ))}
      </div>
    </main>
  );
}
