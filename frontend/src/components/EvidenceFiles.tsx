import { Paperclip } from "lucide-react";

/** Photos and files a vendor sent with an answer */
export function EvidenceFiles({ urls }: { urls: unknown }) {
  // Older answers can hold any link, so only real web addresses are shown
  const files = Array.isArray(urls) ? urls.filter((url): url is string => /^https?:/.test(String(url))) : [];
  if (files.length === 0) return null;
  return (
    <div className="mt-2 flex flex-wrap gap-2">
      {files.map((url, i) => (
        <a key={url} href={url} target="_blank" rel="noopener noreferrer" className="rounded-lg border bg-white text-xs hover:border-primary">
          {/\.(jpe?g|png|gif|webp)$/i.test(url) ? (
            <img src={url} alt={`Evidence ${i + 1}`} loading="lazy" className="max-h-40 rounded-lg object-contain" />
          ) : (
            <span className="flex min-h-[40px] items-center gap-2 px-3">
              <Paperclip className="h-3.5 w-3.5 shrink-0 text-muted-foreground" /> Evidence {i + 1}
            </span>
          )}
        </a>
      ))}
    </div>
  );
}
