// Heights in the exam window's own 1280 x 800 pixels, before it is scaled to the screen.
const HEIGHT_KEY = "yzu-judge:simulation-problem-height";

// The problem and the code editor share this much; one grows as the other shrinks.
export const PROBLEM_AND_EDITOR_HEIGHT = 530;
export const PROBLEM_HEIGHT_MIN = 80;
export const PROBLEM_HEIGHT_MAX = 430;
export const PROBLEM_HEIGHT_DEFAULT = 195;

export function clampProblemHeight(value: number) {
  return Math.round(Math.max(PROBLEM_HEIGHT_MIN, Math.min(PROBLEM_HEIGHT_MAX, value)));
}

export function loadProblemHeight() {
  try {
    // Nothing saved yet reads as null, and Number(null) is 0, which is not a height.
    const value = Number(localStorage.getItem(HEIGHT_KEY));
    return Number.isFinite(value) && value > 0 ? clampProblemHeight(value) : PROBLEM_HEIGHT_DEFAULT;
  } catch {
    return PROBLEM_HEIGHT_DEFAULT;
  }
}

export function saveProblemHeight(value: number) {
  try {
    localStorage.setItem(HEIGHT_KEY, String(value));
  } catch {
    // Storage can be unavailable; the current page still resizes.
  }
}
