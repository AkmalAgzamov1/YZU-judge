import type { ProblemDetail } from "../../api/client";
import { useI18n, type Lang } from "../../i18n";
import { focusRing } from "../ui";
import Statement from "./Statement";

// Each language's own name, so the switch reads the same whatever the site language is.
const NATIVE_NAMES: Record<Exclude<Lang, "en">, string> = {
  zh: "中文",
  vi: "Tiếng Việt",
  ru: "Русский",
  id: "Bahasa Indonesia",
};

interface TranslatedStatementProps {
  problem: ProblemDetail;
  // False during a mock exam: the real CPE gives the statement in English only.
  translate: boolean;
  // The reader's English / translated choice, from useStatementOriginal.
  original: boolean;
  onOriginalChange: (original: boolean) => void;
}

// The statement in the site language when there is a translation, with a switch back to the
// English original.
export default function TranslatedStatement({ problem, translate, original, onOriginalChange }: TranslatedStatementProps) {
  const { t, lang } = useI18n();

  const translation = translate && lang !== "en" ? problem.statement_translations?.[lang] : undefined;

  if (!translation) {
    return (
      <>
        {translate && lang !== "en" && (
          <p className="mb-6 text-sm text-neutral-500">
            {t("This problem is not translated into your language yet, so it is shown in English.")}
          </p>
        )}
        <Statement markdown={problem.description} />
      </>
    );
  }

  const options = [
    { original: false, label: NATIVE_NAMES[lang as Exclude<Lang, "en">] },
    { original: true, label: "English" },
  ];

  return (
    <>
      <div className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-2">
        <div role="group" aria-label={t("Statement language")} className="inline-flex rounded-lg border border-white/10 bg-ink-2 p-1">
          {options.map((option) => (
            <button
              key={option.label}
              type="button"
              aria-pressed={original === option.original}
              onClick={() => onOriginalChange(option.original)}
              className={`whitespace-nowrap rounded px-3 py-1 text-sm font-medium transition duration-300 ease-soft ${focusRing} ${
                original === option.original ? "bg-ink-3 text-white" : "text-neutral-400 hover:text-white"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
        <span className="text-sm text-neutral-500">{t("At the real CPE the statement is in English.")}</span>
      </div>
      <Statement markdown={original ? problem.description : translation} />
    </>
  );
}
