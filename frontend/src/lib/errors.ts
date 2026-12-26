import { isAxiosError } from "axios";

/** What to tell the person. The API sends a sentence, or a list when a field is wrong. */
export function errorText(error: unknown, fallback: string): string {
  if (!isAxiosError(error)) return fallback;
  if (!error.response) return "The server did not answer. Check your connection and try again.";
  const detail: unknown = error.response.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) {
    const field = String(detail[0].loc?.at(-1) ?? "").replace(/_/g, " ");
    return `${field}: ${String(detail[0].msg).replace("Value error, ", "")}`;
  }
  return fallback;
}
