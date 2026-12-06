export type Theme = "system" | "light" | "dark";
export type Locale = "en" | "zh";
export type Phase = "idle" | "listening" | "thinking" | "speaking" | "settings";
export interface DemoState {
  phase: Phase;
  turn: number;
  selection: number;
  reply: number;
  wake: boolean;
  automatic: boolean;
  transport: "wifi" | "usb";
}
export const initialState = (): DemoState => ({
  phase: "idle",
  turn: 0,
  selection: 0,
  reply: 0,
  wake: true,
  automatic: true,
  transport: "wifi",
});
export function pressOK(s: DemoState): DemoState {
  if (s.phase === "idle") return { ...s, phase: "listening", turn: s.turn + 1 };
  if (s.phase === "listening") return { ...s, phase: "thinking" };
  if (s.phase === "settings") {
    if (s.selection === 0) return { ...s, wake: !s.wake };
    if (s.selection === 1) return { ...s, automatic: !s.automatic };
    if (s.selection === 2)
      return { ...s, transport: s.transport === "wifi" ? "usb" : "wifi" };
  }
  return { ...s, phase: "idle", turn: s.turn + 1 };
}
export const finishThinking = (s: DemoState, turn: number): DemoState =>
  s.phase === "thinking" && s.turn === turn
    ? { ...s, phase: "speaking", reply: (s.reply + 1) % 3 }
    : s;
export const finishSpeaking = (s: DemoState, turn: number): DemoState =>
  s.phase === "speaking" && s.turn === turn ? { ...s, phase: "idle" } : s;
export const openSettings = (s: DemoState): DemoState => ({
  ...s,
  phase: "settings",
  selection: 0,
  turn: s.turn + 1,
});
export const moveSelection = (s: DemoState, direction: number): DemoState =>
  s.phase === "settings"
    ? { ...s, selection: (s.selection + Math.sign(direction) + 4) % 4 }
    : s;
export function readPreferences(storage: Pick<Storage, "getItem"> | null): {
  theme: Theme;
  locale: Locale;
} {
  try {
    const theme = storage?.getItem("passport-demo.theme");
    const locale = storage?.getItem("passport-demo.locale");
    return {
      theme: theme === "light" || theme === "dark" ? theme : "system",
      locale: locale === "zh" ? "zh" : "en",
    };
  } catch {
    return { theme: "system", locale: "en" };
  }
}
export const resolveTheme = (
  theme: Theme,
  systemDark: boolean,
): "light" | "dark" =>
  theme === "system" ? (systemDark ? "dark" : "light") : theme;
