import { useCallback, useState } from "react";

const ORIGINAL_KEY = "yzu-judge:statement-original";

function loadOriginal() {
  try {
    return localStorage.getItem(ORIGINAL_KEY) === "1";
  } catch {
    return false;
  }
}

// Whether the reader switched a problem to its English original. Shared by the statement and
// the hints, and kept across problems, since it is about the reader rather than the problem.
export function useStatementOriginal(): [boolean, (original: boolean) => void] {
  const [original, setOriginal] = useState(() => loadOriginal());

  const choose = useCallback((value: boolean) => {
    setOriginal(value);
    try {
      localStorage.setItem(ORIGINAL_KEY, value ? "1" : "0");
    } catch {
      // Storage can be unavailable; the switch still works on this page.
    }
  }, []);

  return [original, choose];
}
