const SIMULATION_PREFIX = "yzu-judge:simulation";
const POSITION_PREFIX = "yzu-judge:exam-position";

function simulationKey(problemId: number) {
  return `${SIMULATION_PREFIX}:problem:${problemId}`;
}

// sessionStorage keeps the switch through a reload but not into a new tab, so a
// fresh visit still starts in the normal interface. A mock exam has no switch: it always
// runs in the simulation.
export function loadSimulationMode(problemId: number) {
  try {
    return sessionStorage.getItem(simulationKey(problemId)) === "1";
  } catch {
    return false;
  }
}

export function saveSimulationMode(problemId: number, enabled: boolean) {
  try {
    if (enabled) {
      sessionStorage.setItem(simulationKey(problemId), "1");
    } else {
      sessionStorage.removeItem(simulationKey(problemId));
    }
  } catch {
    // Storage can be unavailable in private windows; the switch still works.
  }
}

// The mock exam remembers which problem was open when the page reloaded.
export function loadExamPosition(examId: number) {
  try {
    const value = Number(sessionStorage.getItem(`${POSITION_PREFIX}:${examId}`));
    return Number.isInteger(value) && value > 0 ? value : null;
  } catch {
    return null;
  }
}

export function saveExamPosition(examId: number, position: number) {
  try {
    sessionStorage.setItem(`${POSITION_PREFIX}:${examId}`, String(position));
  } catch {
    // Storage can be unavailable; switching still works for this page view.
  }
}
