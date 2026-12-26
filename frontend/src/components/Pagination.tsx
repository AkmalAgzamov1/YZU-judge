import { CaretLeft, CaretRight } from "@phosphor-icons/react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { focusRing } from "./ui";

const cell = "inline-flex h-9 min-w-8 items-center justify-center rounded-lg px-1 font-mono text-sm sm:min-w-9 sm:px-2";

// The first page, the last one and those around the current one; null is a gap.
function visiblePages(page: number, pageCount: number): (number | null)[] {
  if (pageCount <= 7) return Array.from({ length: pageCount }, (_, index) => index + 1);
  if (page <= 4) return [1, 2, 3, 4, 5, null, pageCount];
  if (page >= pageCount - 3) return [1, null, ...Array.from({ length: 5 }, (_, index) => pageCount - 4 + index)];
  return [1, null, page - 1, page, page + 1, null, pageCount];
}

interface PaginationProps {
  page: number;
  pageCount: number;
  pageUrl: (page: number) => string;
}

export default function Pagination({ page, pageCount, pageUrl }: PaginationProps) {
  if (pageCount <= 1) return null;

  const pageLink = (target: number, label: string, content: ReactNode) => (
    <Link
      to={pageUrl(target)}
      aria-label={label}
      onClick={() => window.scrollTo({ top: 0 })}
      className={`${cell} text-neutral-400 transition duration-300 ease-soft hover:bg-white/10 hover:text-white ${focusRing}`}
    >
      {content}
    </Link>
  );

  return (
    <nav aria-label="Pages" className="mt-6 flex flex-wrap items-center justify-center gap-1">
      {page > 1 && pageLink(page - 1, "Previous page", <CaretLeft size={16} aria-hidden="true" />)}
      {visiblePages(page, pageCount).map((item, index) => {
        if (item === null) {
          return (
            <span key={`gap-${index}`} aria-hidden="true" className={`${cell} text-neutral-600`}>
              …
            </span>
          );
        }
        if (item === page) {
          return (
            <span key={item} aria-current="page" className={`${cell} bg-ink-3 text-white`}>
              {item}
            </span>
          );
        }
        return <span key={item}>{pageLink(item, `Page ${item}`, item)}</span>;
      })}
      {page < pageCount && pageLink(page + 1, "Next page", <CaretRight size={16} aria-hidden="true" />)}
    </nav>
  );
}
