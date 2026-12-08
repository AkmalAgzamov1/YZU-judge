import { Lightbulb, Monitor, PaperPlaneRight, Star } from "@phosphor-icons/react";
import { useCallback, useEffect, useRef, useState, type CSSProperties, type KeyboardEvent as ReactKeyboardEvent, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  ApiError,
  problemsApi,
  submissionsApi,
  type ProblemDetail,
  type Sample,
  type Submission,
} from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { useI18n } from "../../i18n";
import { tr } from "../../i18n/translate";
import { loadEditorFontSize, saveEditorFontSize, clampEditorFontSize } from "../../lib/editorSettings";
import { loadDraft, saveDraft } from "../../lib/drafts";
import {
  isLanguage,
  LANGUAGES,
  loadPreferredLanguage,
  savePreferredLanguage,
  type Language,
} from "../../lib/languages";
import { formatTime, problemLabel } from "../../lib/format";
import { useDocumentTitle } from "../../lib/documentTitle";
import { useStatementOriginal } from "../../lib/statementLanguage";
import { isStar } from "../../lib/nextCpe";
import DifficultyLabel from "../DifficultyLabel";
import LanguageSelect from "../LanguageSelect";
import TopicChips from "../TopicChips";
import { buttonPrimary, buttonSecondary, focusRing } from "../ui";
import CodeEditor from "./CodeEditor";
import JudgePanel from "./JudgePanel";
import ProblemHelp from "./ProblemHelp";
import RunPanel from "./RunPanel";
import Samples from "./Samples";
import SubmissionHistory from "./SubmissionHistory";
import TranslatedStatement from "./TranslatedStatement";
import EditorOptions from "./EditorOptions";

type LoadState =
  | { kind: "loading" }
  | { kind: "missing" }
  | { kind: "error"; message: string }
  | { kind: "ready"; problem: ProblemDetail; samples: Sample[] };

const SPLIT_KEY = "yzu-judge:problem-split";
const SPLIT_MIN = 30;
const SPLIT_MAX = 70;
const SPLIT_DEFAULT = 50;

function clampSplit(value: number) {
  return Math.round(Math.max(SPLIT_MIN, Math.min(SPLIT_MAX, value)) * 10) / 10;
}

function loadSplit() {
  try {
    // Nothing saved yet reads as null, and Number(null) is 0, which is not a width.
    const value = Number(localStorage.getItem(SPLIT_KEY));
    return Number.isFinite(value) && value > 0 ? clampSplit(value) : SPLIT_DEFAULT;
  } catch {
    return SPLIT_DEFAULT;
  }
}

function saveSplit(value: number) {
  try {
    localStorage.setItem(SPLIT_KEY, String(clampSplit(value)));
  } catch {
    // Storage can be unavailable; the current page still resizes.
  }
}

interface ProblemWorkspaceProps {
  // Render with key={problemId} so drafts and judge state reset per problem.
  problemId: number;
  // Set during a mock exam: submissions are tagged and drafts kept apart.
  mockExamId?: number;
  // Shown above the problem meta, e.g. a back link.
  topSlot?: ReactNode;
  // Shown next to the difficulty and limits, e.g. a CPE paper tag.
  metaSlot?: ReactNode;
  // Full height on large screens, minus whatever bars sit above.
  heightClass?: string;
  onSubmissionFinished?: () => void;
  onExamEnded?: () => void;
  // Opens the full-screen exam simulation. The page owns the switch because it
  // replaces this workspace with the full-screen exam interface.
  onEnterSimulation?: () => void;
}

function StatementSkeleton() {
  const { t } = useI18n();

  return (
    <div aria-busy="true" aria-label={t("Loading problem")} className="animate-pulse">
      <div className="h-4 w-48 rounded bg-ink-2" />
      <div className="mt-4 h-8 w-80 max-w-full rounded-lg bg-ink-2" />
      <div className="mt-8 flex flex-col gap-3">
        <div className="h-4 rounded bg-ink-2" />
        <div className="h-4 rounded bg-ink-2" />
        <div className="h-4 w-2/3 rounded bg-ink-2" />
      </div>
    </div>
  );
}

export default function ProblemWorkspace({
  problemId,
  mockExamId,
  topSlot,
  metaSlot,
  heightClass = "lg:h-[calc(100svh-4rem)]",
  onSubmissionFinished,
  onExamEnded,
  onEnterSimulation,
}: ProblemWorkspaceProps) {
  const { user, isLoading: authLoading } = useAuth();
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const draftScope = mockExamId != null ? `mock:${mockExamId}` : undefined;

  const [state, setState] = useState<LoadState>({ kind: "loading" });
  // Keep the prerendered per-problem title while loading, then replace it with the
  // problem's own title in the reader's language.
  useDocumentTitle(state.kind === "ready" ? `${problemLabel(state.problem, problemId)} · YZU Judge` : null);
  const [attempt, setAttempt] = useState(0);
  const [language, setLanguage] = useState<Language>(() => loadPreferredLanguage());
  const [editorFontSize, setEditorFontSize] = useState(() => loadEditorFontSize());
  const [code, setCode] = useState(() => loadDraft(problemId, draftScope, language));
  const [tab, setTab] = useState<"problem" | "code">("problem");
  // Topics hint at the solution, so they stay hidden until asked for.
  const [topicsShown, setTopicsShown] = useState(false);
  // Set by ProblemHelp once it knows this problem has hints, for the link up top.
  const [helpAvailable, setHelpAvailable] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  // Statement and hints switch between the site language and English together.
  const [original, setOriginal] = useStatementOriginal();

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [history, setHistory] = useState<Submission[]>([]);
  const [historyVersion, setHistoryVersion] = useState(0);
  const [split, setSplit] = useState(() => loadSplit());
  const [resizing, setResizing] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;

    Promise.all([problemsApi.get(problemId), problemsApi.samples(problemId)]).then(
      ([problem, samples]) => {
        if (!cancelled) setState({ kind: "ready", problem, samples });
      },
      (error: unknown) => {
        if (cancelled) return;
        if (error instanceof ApiError && error.status === 404) {
          setState({ kind: "missing" });
        } else {
          setState({
            kind: "error",
            message: error instanceof ApiError ? error.message : tr("The problem could not be loaded."),
          });
        }
      },
    );

    return () => {
      cancelled = true;
    };
  }, [problemId, attempt]);

  useEffect(() => {
    if (authLoading || !user) return;
    let cancelled = false;

    submissionsApi.list().then(
      (submissions) => {
        if (cancelled) return;
        setHistory(
          submissions
            .filter((submission) => submission.problem_id === problemId)
            .filter((submission) => mockExamId == null || submission.mock_exam_id === mockExamId)
            .sort((a, b) => b.id - a.id),
        );
      },
      () => {},
    );

    return () => {
      cancelled = true;
    };
  }, [user, authLoading, problemId, mockExamId, historyVersion]);

  function handleCodeChange(value: string, forLanguage: Language = language) {
    setCode(value);
    saveDraft(problemId, value, draftScope, forLanguage);
  }

  function changeEditorFontSize(size: number) {
    const next = clampEditorFontSize(size);
    setEditorFontSize(next);
    saveEditorFontSize(next);
  }

  // Each language keeps its own draft, so switching never loses code.
  function switchLanguage(next: Language) {
    if (next === language) return;
    setLanguage(next);
    savePreferredLanguage(next);
    setCode(loadDraft(problemId, draftScope, next));
  }

  async function submit() {
    if (!user) {
      navigate("/login", { state: { from: location } });
      return;
    }
    if (submitting) return;
    if (!code.trim()) {
      setSubmitError(t("Write some code before submitting."));
      return;
    }

    setSubmitting(true);
    setSubmitError(null);

    try {
      const submission = await submissionsApi.create({
        problem_id: problemId,
        language,
        code,
        mock_exam_id: mockExamId ?? null,
      });
      setActiveId(submission.id);
      setHistoryVersion((value) => value + 1);
    } catch (error) {
      if (error instanceof ApiError && error.status === 409 && mockExamId != null) {
        setSubmitError(t("Time is up. This submission was not sent."));
        onExamEnded?.();
      } else if (error instanceof ApiError && error.status === 503) {
        setSubmitError(t("The judge is offline right now. Your code is saved here, try again in a minute."));
        setHistoryVersion((value) => value + 1);
      } else {
        setSubmitError(error instanceof ApiError ? error.message : t("Your code could not be sent. Try again."));
      }
    } finally {
      setSubmitting(false);
    }
  }

  function startResize(event: ReactPointerEvent<HTMLDivElement>) {
    if (event.button !== 0) return;

    const container = containerRef.current;
    if (!container) return;

    event.preventDefault();

    const rect = container.getBoundingClientRect();
    let latest = split;
    const previousCursor = document.body.style.cursor;
    const previousSelect = document.body.style.userSelect;

    setResizing(true);
    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";

    function move(moveEvent: PointerEvent) {
      const next = clampSplit(((moveEvent.clientX - rect.left) / rect.width) * 100);
      latest = next;
      setSplit(next);
    }

    function stop() {
      setResizing(false);
      document.body.style.cursor = previousCursor;
      document.body.style.userSelect = previousSelect;
      saveSplit(latest);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
    }

    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
  }

  function resetSplit() {
    setSplit(SPLIT_DEFAULT);
    saveSplit(SPLIT_DEFAULT);
  }

  function onSplitKeyDown(event: ReactKeyboardEvent<HTMLDivElement>) {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      const next = clampSplit(split + (event.key === "ArrowLeft" ? -2 : 2));
      setSplit(next);
      saveSplit(next);
    } else if (event.key === "Home") {
      event.preventDefault();
      resetSplit();
    }
  }

  function openSimulation() {
    if (!user) {
      navigate("/login", { state: { from: location } });
      return;
    }
    onEnterSimulation?.();
  }

  const handleFinished = useCallback(() => {
    setHistoryVersion((value) => value + 1);
    onSubmissionFinished?.();
  }, [onSubmissionFinished]);

  function selectSubmission(submission: Submission) {
    setSubmitError(null);
    setActiveId(submission.id);
    const submittedIn = isLanguage(submission.language) ? submission.language : language;
    setLanguage(submittedIn);
    handleCodeChange(submission.code, submittedIn);
  }

  if (state.kind === "missing" || state.kind === "error") {
    return (
      <div className="mx-auto flex max-w-xl flex-col items-center py-24 text-center">
        <h1 className="text-3xl font-semibold text-white">
          {state.kind === "missing" ? t("No such problem") : t("Problem could not be loaded")}
        </h1>
        <p className="mt-3 text-base text-neutral-400">
          {state.kind === "missing" ? t("It may have been removed, or the link is wrong.") : state.message}
        </p>
        <div className="mt-8 flex gap-3">
          {state.kind === "error" && (
            <button
              type="button"
              className={buttonSecondary}
              onClick={() => {
                setState({ kind: "loading" });
                setAttempt((value) => value + 1);
              }}
            >
              {t("Try again")}
            </button>
          )}
          {mockExamId == null && (
            <Link to="/problems" className={buttonPrimary}>
              {t("Back to problems")}
            </Link>
          )}
        </div>
      </div>
    );
  }

  const hasTopics = state.kind === "ready" && (state.problem.topics?.length ?? 0) > 0;

  const tabClass = (value: "problem" | "code") =>
    `flex-1 rounded px-3 py-2 text-sm font-medium transition duration-300 ease-soft ${focusRing} ${
      tab === value ? "bg-ink-3 text-white" : "text-neutral-400"
    }`;

  return (
    <div
      ref={containerRef}
      style={{ "--split-left": `${split}%` } as CSSProperties}
      className={`mx-auto max-w-6xl lg:flex lg:overflow-hidden ${heightClass}`}
    >
      <div className={`-mx-4 bg-ink-0 px-4 py-3 lg:hidden ${mockExamId == null ? "sticky top-16 z-10" : ""}`}>
        <div role="tablist" aria-label={t("View")} className="flex rounded-lg border border-white/10 bg-ink-1 p-1">
          <button type="button" role="tab" aria-selected={tab === "problem"} className={tabClass("problem")} onClick={() => setTab("problem")}>
            {t("Problem")}
          </button>
          <button type="button" role="tab" aria-selected={tab === "code"} className={tabClass("code")} onClick={() => setTab("code")}>
            {t("Code")}
          </button>
        </div>
      </div>

      <section
        aria-label={t("Problem statement")}
        className={`${tab === "problem" ? "block" : "hidden"} py-8 lg:block lg:h-full lg:w-[var(--split-left)] lg:min-w-0 lg:flex-none lg:overflow-y-auto lg:pr-8`}
      >
        {topSlot}

        {state.kind === "loading" ? (
          <div className={topSlot ? "mt-8" : ""}>
            <StatementSkeleton />
          </div>
        ) : (
          <>
            <div
              className={`flex flex-wrap items-center gap-x-4 gap-y-2 font-mono text-sm text-neutral-500 ${
                topSlot ? "mt-8" : ""
              }`}
            >
              {state.problem.uva_id && <span>UVa {state.problem.uva_id}</span>}
              <DifficultyLabel difficulty={state.problem.difficulty} />
              <span>{formatTime(state.problem.time_limit_ms)}</span>
              <span>{state.problem.memory_limit_mb} MB</span>
              {metaSlot}
            </div>
            <h1 className="mt-3 flex items-center gap-2 text-3xl font-semibold tracking-tight text-white">
              <span>{state.problem.title}</span>
              {/* Hidden in a mock exam: the real CPE doesn't say which problem is from the list. */}
              {mockExamId == null && isStar(state.problem) && (
                <span title={t("On the CPE one star list: every CPE has one of these")} className="shrink-0">
                  <Star weight="fill" aria-hidden="true" className="h-6 w-6 text-yzu-yellow" />
                  <span className="sr-only">{t("One star list")}</span>
                </span>
              )}
            </h1>
            {/* Never shown during a mock exam: the real CPE gives no hints. */}
            {mockExamId == null && (hasTopics || helpAvailable) && (
              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
                {hasTopics &&
                  (topicsShown ? (
                    <TopicChips topics={state.problem.topics ?? []} />
                  ) : (
                    <button
                      type="button"
                      onClick={() => setTopicsShown(true)}
                      className={`rounded font-mono text-xs text-neutral-500 underline-offset-4 transition duration-300 ease-soft hover:text-white hover:underline ${focusRing}`}
                    >
                      {t("Show topics")}
                    </button>
                  ))}
                {helpAvailable && (
                  <button
                    type="button"
                    onClick={() => setHelpOpen((open) => !open)}
                    aria-expanded={helpOpen}
                    aria-controls="problem-help"
                    className={`inline-flex items-center gap-1 rounded font-mono text-xs underline-offset-4 transition duration-300 ease-soft hover:text-white hover:underline ${focusRing} ${
                      helpOpen ? "text-white" : "text-neutral-500"
                    }`}
                  >
                    <Lightbulb size={14} aria-hidden="true" />
                    {helpOpen ? t("Hide hints and solution") : t("Stuck? Hints and solution")}
                  </button>
                )}
              </div>
            )}
            {/* Like topics, never shown during a mock exam. Stays mounted while closed so the link knows whether to appear. */}
            {mockExamId == null && (
              <ProblemHelp
                problemId={problemId}
                lang={original ? "en" : lang}
                open={helpOpen}
                refreshKey={historyVersion}
                onAvailableChange={setHelpAvailable}
              />
            )}
            <div className="mt-8">
              <TranslatedStatement
                problem={state.problem}
                translate={mockExamId == null}
                original={original}
                onOriginalChange={setOriginal}
              />
            </div>
            <Samples samples={state.samples} />
          </>
        )}

        <RunPanel
          className="mt-8"
          problemId={problemId}
          samples={state.kind === "ready" ? state.samples : []}
          language={language}
          code={code}
          onRequireAuth={!user ? () => navigate("/login", { state: { from: location } }) : undefined}
        />
      </section>

      <div
        role="separator"
        aria-orientation="vertical"
        aria-label={t("Resize panels")}
        aria-valuemin={SPLIT_MIN}
        aria-valuemax={SPLIT_MAX}
        aria-valuenow={Math.round(split)}
        tabIndex={0}
        title={t("Drag to resize")}
        onPointerDown={startResize}
        onDoubleClick={resetSplit}
        onKeyDown={onSplitKeyDown}
        className={`group hidden cursor-col-resize touch-none select-none items-stretch justify-center lg:flex lg:w-2 lg:flex-none ${focusRing}`}
      >
        <span
          className={`h-full w-px transition duration-200 ${
            resizing ? "bg-white/30" : "bg-white/10 group-hover:bg-white/20 group-focus-visible:bg-white/30"
          }`}
        />
      </div>

      <section
        aria-label={t("Code")}
        className={`${tab === "code" ? "flex" : "hidden"} flex-col gap-4 py-8 lg:flex lg:h-full lg:min-w-0 lg:flex-1 lg:overflow-y-auto lg:pl-8`}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <LanguageSelect
            value={language}
            onChange={(id) => switchLanguage(id as Language)}
            options={LANGUAGES.map((option) => ({ id: option.id, label: option.label, note: option.version }))}
            label={t("Language")}
            className="min-w-0 max-w-xs flex-1 lg:flex-none lg:w-64"
          />

          <div className="flex items-center gap-2">
            {onEnterSimulation && (
              // The exam window is a fixed 1280 x 800 canvas, unreadable on a phone.
              <button
                type="button"
                onClick={openSimulation}
                className={`${buttonSecondary} max-lg:hidden`}
                title={t("Open the full-screen exam simulation")}
              >
                <Monitor size={16} aria-hidden="true" />
                {t("Simulation")}
              </button>
            )}

            <button type="button" onClick={submit} disabled={submitting} className={buttonPrimary}>
              {user ? (submitting ? t("Sending…") : t("Submit")) : t("Sign in to submit")}
              {user && <PaperPlaneRight size={16} weight="bold" aria-hidden="true" />}
            </button>
          </div>
        </div>

        <div className="relative h-96 overflow-hidden rounded-lg border border-white/10 lg:h-auto lg:min-h-80 lg:flex-1">
          <CodeEditor
            value={code}
            onChange={(value) => handleCodeChange(value)}
            onSubmit={submit}
            language={language}
            fontSize={editorFontSize}
          />
          <EditorOptions
            code={code}
            language={language}
            title={state.kind === "ready" ? state.problem.title : null}
            fontSize={editorFontSize}
            onFontSizeChange={changeEditorFontSize}
            onCodeLoaded={(value) => handleCodeChange(value)}
          />
        </div>

        <JudgePanel
          key={activeId ?? "idle"}
          submissionId={activeId}
          submitting={submitting}
          submitError={submitError}
          onFinished={handleFinished}
        />

        <SubmissionHistory submissions={history} activeId={activeId} onSelect={selectSubmission} />
      </section>
    </div>
  );
}
