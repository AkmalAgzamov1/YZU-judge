import { useRef, type KeyboardEvent, type PointerEvent } from "react";
import { useI18n } from "../../i18n";
import {
  clampProblemHeight,
  PROBLEM_HEIGHT_DEFAULT,
  PROBLEM_HEIGHT_MAX,
  PROBLEM_HEIGHT_MIN,
  saveProblemHeight,
} from "../../lib/simulationLayout";

interface SimulationResizerProps {
  height: number;
  // The exam window is scaled to fit the screen, so a mouse move is not the same distance inside it.
  scale: number;
  onChange: (height: number) => void;
}

// The bar between the problem and the code editor. Drag it, use the arrow keys, or double-click
// to go back to the size of the real exam.
export default function SimulationResizer({ height, scale, onChange }: SimulationResizerProps) {
  const { t } = useI18n();
  const drag = useRef<{ startY: number; startHeight: number } | null>(null);

  function resizeTo(value: number) {
    const next = clampProblemHeight(value);
    onChange(next);
    saveProblemHeight(next);
  }

  function onPointerDown(event: PointerEvent<HTMLDivElement>) {
    if (event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { startY: event.clientY, startHeight: height };
  }

  function onPointerMove(event: PointerEvent<HTMLDivElement>) {
    if (!drag.current) return;
    resizeTo(drag.current.startHeight + (event.clientY - drag.current.startY) / scale);
  }

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "ArrowUp" || event.key === "ArrowDown") {
      event.preventDefault();
      resizeTo(height + (event.key === "ArrowUp" ? -20 : 20));
    } else if (event.key === "Home") {
      event.preventDefault();
      resizeTo(PROBLEM_HEIGHT_DEFAULT);
    }
  }

  return (
    <div
      className="sim-rule"
      role="separator"
      aria-orientation="horizontal"
      aria-label={t("Resize panels")}
      aria-valuemin={PROBLEM_HEIGHT_MIN}
      aria-valuemax={PROBLEM_HEIGHT_MAX}
      aria-valuenow={height}
      tabIndex={0}
      title={t("Drag to resize")}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onLostPointerCapture={() => {
        drag.current = null;
      }}
      onDoubleClick={() => resizeTo(PROBLEM_HEIGHT_DEFAULT)}
      onKeyDown={onKeyDown}
    />
  );
}
