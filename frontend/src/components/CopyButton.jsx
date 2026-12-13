import { useState } from "react";
import Icon from "./Icon";

/** Nút sao chép: đổi sang dấu tích trong 1,5 giây. Không truyền `label` thì là nút chỉ có biểu tượng (cần `ariaLabel`). */
export default function CopyButton({ text, label, doneLabel = "Đã copy", ariaLabel, className = "" }) {
  const [done, setDone] = useState(false);
  async function copy() {
    try { await navigator.clipboard.writeText(text); } catch { return; }
    setDone(true);
    setTimeout(() => setDone(false), 1500);
  }
  return (
    <button type="button" onClick={copy} aria-label={label ? undefined : ariaLabel}
      className={`inline-flex items-center justify-center gap-1.5 rounded-lg border border-line bg-white px-3 py-1.5 text-sm font-medium text-ink transition-colors hover:border-cobalt hover:text-cobalt ${done ? "!border-leaf !text-leaf" : ""} ${className}`}>
      <Icon name={done ? "check" : "copy"} />
      {label && <span>{done ? doneLabel : label}</span>}
    </button>
  );
}
