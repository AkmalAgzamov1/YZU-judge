import { useSyncExternalStore } from "react";

// The exam window is a fixed 1280 x 800 canvas, unreadable on a phone. Asking for touch as well
// keeps a narrow or zoomed-in window on a computer from being mistaken for one.
const QUERY = "(max-width: 1023px) and (pointer: coarse)";

function subscribe(onChange: () => void) {
  const media = window.matchMedia(QUERY);
  media.addEventListener("change", onChange);
  return () => media.removeEventListener("change", onChange);
}

export default function useSmallTouchScreen() {
  return useSyncExternalStore(subscribe, () => window.matchMedia(QUERY).matches);
}
