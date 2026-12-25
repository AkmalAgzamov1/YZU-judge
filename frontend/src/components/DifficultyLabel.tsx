import type { Problem } from "../api/client";
import { useI18n, type Key } from "../i18n";

export type Difficulty = Problem["difficulty"];

// eslint-disable-next-line react-refresh/only-export-components
export const difficultyColor: Record<Difficulty, string> = {
  easy: "text-emerald-400",
  medium: "text-yzu-yellow",
  hard: "text-yzu-red",
};

// English labels, which are also the translation keys: show them with t().
// eslint-disable-next-line react-refresh/only-export-components
export const difficultyLabel: Record<Difficulty, Key> = {
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
};

export default function DifficultyLabel({ difficulty }: { difficulty: Difficulty }) {
  const { t } = useI18n();

  return (
    <span className={`text-sm font-medium ${difficultyColor[difficulty]}`}>
      {t(difficultyLabel[difficulty])}
    </span>
  );
}
