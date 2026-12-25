import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError, mockExamsApi, type MockExam } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import AppShell from "../components/AppShell";
import ConfirmDialog from "../components/ConfirmDialog";
import { difficultyColor, difficultyLabel } from "../components/DifficultyLabel";
import SimulationMode from "../components/simulation/SimulationMode";
import { buttonPrimary, buttonSecondary, focusRing } from "../components/ui";
import { useI18n } from "../i18n";
import { tr } from "../i18n/translate";
import { formatClock, formatDuration, letter, PASS_BAR, useCountdown } from "../lib/mock";
import { serverDate } from "../lib/progress";
import { loadExamPosition, saveExamPosition } from "../lib/simulationSession";
import useSmallTouchScreen from "../lib/useSmallTouchScreen";

function ExamView({ exam, onRefresh }: { exam: MockExam; onRefresh: () => void }) {
  const { t, tx } = useI18n();
  const { user } = useAuth();
  const navigate = useNavigate();
  const smallTouchScreen = useSmallTouchScreen();
  const left = useCountdown(exam.ends_at, exam.server_time);
  const firstOpen = exam.problems.find((problem) => problem.status !== "solved") ?? exam.problems[0];
  const [position, setPosition] = useState(() => {
    const saved = loadExamPosition(exam.id);
    return saved != null && exam.problems.some((problem) => problem.position === saved)
      ? saved
      : firstOpen.position;
  });
  const [confirming, setConfirming] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const [finishError, setFinishError] = useState<string | null>(null);

  // At zero the server has closed the exam; keep asking until it says so,
  // in case this computer's clock runs a little ahead.
  const timeUp = left === 0;

  function selectPosition(next: number) {
    setPosition(next);
    saveExamPosition(exam.id, next);
  }

  useEffect(() => {
    if (!timeUp) return;
    onRefresh();
    const timer = setInterval(onRefresh, 3000);
    return () => clearInterval(timer);
  }, [timeUp, onRefresh]);

  async function finish() {
    setFinishing(true);
    setFinishError(null);
    try {
      await mockExamsApi.finish(exam.id);
      onRefresh();
    } catch (error) {
      setFinishError(error instanceof ApiError ? error.message : t("The exam could not be finished. Try again."));
      setFinishing(false);
    }
  }

  if (!smallTouchScreen) {
    return (
      <SimulationMode
        problems={exam.problems.map((problem) => ({
          position: problem.position,
          problem_id: problem.problem_id,
          title: problem.title,
          status: problem.status,
          uva_id: problem.uva_id,
        }))}
        initialPosition={position}
        exam={{
          id: exam.id,
          paperTitle: exam.paper_title,
          startedAt: exam.started_at,
          endsAt: exam.ends_at,
          serverTime: exam.server_time,
          problemCount: exam.problem_count,
          username: user?.username ?? "",
        }}
        scope={`mock:${exam.id}`}
        onExit={() => navigate("/mock")}
        onSelectProblem={selectPosition}
        onSubmissionFinished={onRefresh}
        onExamFinished={onRefresh}
      />
    );
  }

  return (
    <div className="mx-auto max-w-xl py-24 text-center">
      <p className="font-mono text-sm text-neutral-500">
        {exam.paper_title} · {t("{clock} left", { clock: formatClock(left) })}
      </p>
      <h1 className="mt-3 text-3xl font-semibold text-white">{t("Mock CPE needs a computer")}</h1>
      <p className="mt-3 text-base text-neutral-400">
        {t("It runs in a full-screen copy of the real exam software, which does not fit on a phone.")}
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link to="/mock" className={buttonPrimary}>
          {t("Back to Mock CPE")}
        </Link>
        <button
          type="button"
          className={buttonSecondary}
          onClick={() => {
            setFinishError(null);
            setConfirming(true);
          }}
        >
          {t("Finish exam")}
        </button>
      </div>

      <ConfirmDialog
        open={confirming}
        title={t("Finish the exam now?")}
        confirmLabel={t("Finish exam")}
        busy={finishing}
        error={finishError}
        onConfirm={finish}
        onCancel={() => setConfirming(false)}
      >
        <p>
          {tx("You still have {clock}. Submissions still in the queue will count. You cannot submit after finishing.", {
            clock: <span className="font-mono text-white">{formatClock(left)}</span>,
          })}
        </p>
      </ConfirmDialog>
    </div>
  );
}

function Results({ exam }: { exam: MockExam }) {
  const { t, tn, locale } = useI18n();
  const passed = exam.solved_count >= PASS_BAR;
  const missing = PASS_BAR - exam.solved_count;
  const ended = serverDate(exam.finished_at ?? exam.ends_at);
  const used = Math.round((ended.getTime() - serverDate(exam.started_at).getTime()) / 60000);

  return (
    <div className="mx-auto max-w-6xl py-12">
      <p className="font-mono text-sm text-neutral-500">
        {exam.paper_title} · {serverDate(exam.started_at).toLocaleDateString(locale, { month: "short", day: "numeric", year: "numeric" })} · {t("{duration} used", { duration: formatDuration(used) })}
      </p>
      <h1 className="text-hero mt-3 text-5xl font-semibold tracking-tight">
        {t("Solved {solved} of {total}", { solved: exam.solved_count, total: exam.problem_count })}
      </h1>
      <p className={`mt-4 text-2xl font-semibold ${passed ? "text-emerald-400" : "text-yzu-yellow"}`}>
        {passed
          ? t("You would pass this CPE")
          : tn(missing, "Not yet. {n} more problem needed to pass.", "Not yet. {n} more problems needed to pass.")}
      </p>
      <p className="mt-2 max-w-[680px] text-sm text-neutral-500">
        {t("Most departments ask for {n} problems in one sitting. Check the rule for your department and enrollment year.", {
          n: PASS_BAR,
        })}
      </p>

      <ul className="mt-12 divide-y divide-white/10 border-y border-white/10">
        {exam.problems.map((problem) => (
          <li key={problem.position}>
            <Link
              to={`/problems/${problem.problem_id}`}
              className={`grid grid-cols-[32px_1fr_auto] items-center gap-4 rounded-lg px-3 py-4 transition duration-300 ease-soft hover:bg-ink-1 md:grid-cols-[32px_1fr_96px_200px] ${focusRing}`}
            >
              <span className="font-mono text-lg text-neutral-500">{letter(problem.position)}</span>
              <span className="min-w-0 truncate text-base text-white">
                {problem.uva_id ? `UVa ${problem.uva_id} · ` : ""}
                {problem.title}
              </span>
              <span className={`hidden text-sm md:block ${difficultyColor[problem.difficulty]}`}>
                {t(difficultyLabel[problem.difficulty])}
              </span>
              <span
                className={`text-right font-mono text-sm ${
                  problem.status === "solved"
                    ? "text-emerald-400"
                    : problem.status === "attempted"
                      ? "text-yzu-yellow"
                      : "text-neutral-500"
                }`}
              >
                {problem.status === "solved"
                  ? t("Solved at {time}", { time: formatClock((problem.solved_at_minutes ?? 0) * 60_000).slice(0, -3) })
                  : problem.status === "attempted"
                    ? t("Attempted")
                    : t("Not attempted")}
              </span>
            </Link>
          </li>
        ))}
      </ul>

      <div className="mt-8 flex flex-wrap gap-3">
        <Link to="/mock" className={buttonPrimary}>
          {t("Back to Mock CPE")}
        </Link>
        <Link to="/submissions" className={buttonSecondary}>
          {t("Review submissions")}
        </Link>
      </div>
    </div>
  );
}

function MockExamView({ examId }: { examId: number }) {
  const { t } = useI18n();
  const [exam, setExam] = useState<MockExam | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let cancelled = false;

    mockExamsApi.get(examId).then(
      (loaded) => {
        if (!cancelled) setExam(loaded);
      },
      (err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err : new ApiError(0, tr("The exam could not be loaded.")));
      },
    );

    return () => {
      cancelled = true;
    };
  }, [examId, version]);

  const refresh = useCallback(() => setVersion((value) => value + 1), []);

  if (error && !exam) {
    return (
      <div className="mx-auto flex max-w-xl flex-col items-center py-24 text-center">
        <h1 className="text-3xl font-semibold text-white">
          {error.status === 403 ? t("This exam is not yours") : error.status === 404 ? t("No such exam") : t("Exam could not be loaded")}
        </h1>
        <p className="mt-3 text-base text-neutral-400">{error.message}</p>
        <Link to="/mock" className={`${buttonPrimary} mt-8`}>
          {t("Back to Mock CPE")}
        </Link>
      </div>
    );
  }

  if (!exam) {
    return (
      <div aria-busy="true" aria-label={t("Loading exam")} className="mx-auto max-w-6xl animate-pulse py-12">
        <div className="h-4 w-64 rounded bg-ink-2" />
        <div className="mt-4 h-12 w-96 max-w-full rounded-lg bg-ink-2" />
        <div className="mt-12 h-64 rounded-lg bg-ink-1" />
      </div>
    );
  }

  return exam.is_active ? <ExamView exam={exam} onRefresh={refresh} /> : <Results exam={exam} />;
}

export default function MockExamPage() {
  const { id } = useParams();
  const { t } = useI18n();
  const examId = Number(id);

  return (
    <AppShell>
      {Number.isInteger(examId) && examId > 0 ? (
        <MockExamView key={examId} examId={examId} />
      ) : (
        <div className="mx-auto flex max-w-xl flex-col items-center py-24 text-center">
          <h1 className="text-3xl font-semibold text-white">{t("No such exam")}</h1>
          <Link to="/mock" className={`${buttonPrimary} mt-8`}>
            {t("Back to Mock CPE")}
          </Link>
        </div>
      )}
    </AppShell>
  );
}
