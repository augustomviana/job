import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import type { Band, Eligibility, JobStatus } from "../api/types";

export function cx(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

type Variant = "primary" | "secondary" | "danger" | "ghost";
export function Button({
  variant = "secondary",
  loading,
  className,
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; loading?: boolean }) {
  const styles: Record<Variant, string> = {
    primary: "bg-indigo-600 text-white hover:bg-indigo-500 disabled:bg-indigo-400",
    secondary:
      "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-slate-50 dark:bg-slate-800 dark:text-slate-100 dark:ring-slate-700 dark:hover:bg-slate-700",
    danger: "bg-rose-600 text-white hover:bg-rose-500",
    ghost: "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800",
  };
  return (
    <button
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-md px-3 py-1.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-60",
        styles[variant],
        className,
      )}
      disabled={loading || rest.disabled}
      {...rest}
    >
      {loading && <Spinner />}
      {children}
    </button>
  );
}

export function Spinner({ className }: { className?: string }) {
  return (
    <span
      className={cx("inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent", className)}
    />
  );
}

export function Card({ title, actions, children, className }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cx("rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900", className)}>
      {(title || actions) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          {title && <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{title}</h2>}
          {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

const inputCls =
  "w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950";

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={cx(inputCls, props.className)} />;
}
export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...props} className={cx(inputCls, "pr-7", props.className)} />;
}
export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={cx(inputCls, "font-mono", props.className)} />;
}
export function Label({ children, hint }: { children: ReactNode; hint?: ReactNode }) {
  return (
    <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-400">
      {children}
      {hint && <span className="ml-1 font-normal text-slate-400">{hint}</span>}
    </label>
  );
}

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  const msg = error instanceof Error ? error.message : String(error);
  return (
    <div className="rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
      {msg}
    </div>
  );
}

export function Notice({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "warn" | "ok" }) {
  const t = {
    info: "border-sky-300 bg-sky-50 text-sky-900 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-100",
    warn: "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100",
    ok: "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-100",
  }[tone];
  return <div className={cx("rounded-md border px-3 py-2 text-sm", t)}>{children}</div>;
}

export function Badge({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span className={cx("inline-flex items-center whitespace-nowrap rounded px-1.5 py-0.5 text-xs font-semibold", className)}>
      {children}
    </span>
  );
}

export const BAND_LABEL: Record<Band, string> = { FORTE: "FORTE", MEDIA: "MÉDIA", FRACA: "FRACA" };
export function BandBadge({ band }: { band: Band | null }) {
  if (!band) return <span className="text-xs text-slate-400">—</span>;
  const c = {
    FORTE: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-200",
    MEDIA: "bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-200",
    FRACA: "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  }[band];
  return <Badge className={c}>{BAND_LABEL[band]}</Badge>;
}

export function ScoreCell({ score, band }: { score: number | null; band: Band | null }) {
  if (score === null) return <span className="text-slate-400">—</span>;
  const color =
    band === "FORTE" ? "text-emerald-600 dark:text-emerald-400" : band === "MEDIA" ? "text-amber-600 dark:text-amber-400" : "text-slate-500";
  return <span className={cx("tabular-nums text-base font-bold", color)}>{Math.round(score)}</span>;
}

export const STATUS_STYLE: Record<JobStatus, string> = {
  NOVA: "bg-sky-100 text-sky-800 dark:bg-sky-900/60 dark:text-sky-200",
  VERIFICAR: "bg-amber-100 text-amber-800 dark:bg-amber-900/60 dark:text-amber-200",
  INELEGIVEL: "bg-rose-100 text-rose-800 dark:bg-rose-900/60 dark:text-rose-200",
  CANDIDATEI: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900/60 dark:text-indigo-200",
  ENTREVISTA: "bg-violet-100 text-violet-800 dark:bg-violet-900/60 dark:text-violet-200",
  RECUSADO: "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  OFERTA: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-200",
  DESCARTEI: "bg-slate-100 text-slate-500 dark:bg-slate-800/60 dark:text-slate-400",
};
export const STATUS_LABEL: Record<JobStatus, string> = {
  NOVA: "Nova",
  VERIFICAR: "Verificar",
  INELEGIVEL: "Inelegível",
  CANDIDATEI: "Candidatei",
  ENTREVISTA: "Entrevista",
  RECUSADO: "Recusado",
  OFERTA: "Oferta",
  DESCARTEI: "Descartei",
};

export function EligibilityBadge({ e }: { e: Eligibility }) {
  if (!e) return null;
  const map = {
    ELEGIVEL: ["Elegível", "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 dark:bg-transparent dark:text-emerald-300 dark:ring-emerald-800"],
    INELEGIVEL: ["Inelegível", "bg-rose-50 text-rose-700 ring-1 ring-rose-200 dark:bg-transparent dark:text-rose-300 dark:ring-rose-800"],
    VERIFICAR: ["Verificar local", "bg-amber-50 text-amber-700 ring-1 ring-amber-200 dark:bg-transparent dark:text-amber-300 dark:ring-amber-800"],
  } as const;
  const [label, c] = map[e];
  return <Badge className={c}>{label}</Badge>;
}

export function Bar({ value, className }: { value: number; className?: string }) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  const color = value >= 0.75 ? "bg-emerald-500" : value >= 0.5 ? "bg-amber-500" : "bg-rose-500";
  return (
    <div className={cx("h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800", className)}>
      <div className={cx("h-full rounded-full", color)} style={{ width: `${pct}%` }} />
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="py-10 text-center text-sm text-slate-500">{children}</div>;
}
