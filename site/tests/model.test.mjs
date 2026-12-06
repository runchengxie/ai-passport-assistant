import test from "node:test";
import assert from "node:assert/strict";
import {
  initialState,
  pressOK,
  finishThinking,
  finishSpeaking,
  openSettings,
  moveSelection,
  readPreferences,
  resolveTheme,
} from "../src/scripts/model.ts";

test("conversation and interruption reject stale timers", () => {
  const idle = initialState();
  const listening = pressOK(idle);
  assert.equal(listening.phase, "listening");
  const thinking = pressOK(listening);
  assert.equal(thinking.phase, "thinking");
  const cancelled = pressOK(thinking);
  assert.equal(cancelled.phase, "idle");
  assert.deepEqual(finishThinking(cancelled, thinking.turn), cancelled);
  const next = pressOK(pressOK(cancelled));
  const speaking = finishThinking(next, next.turn);
  assert.equal(speaking.phase, "speaking");
  assert.equal(pressOK(speaking).phase, "idle");
  assert.equal(finishSpeaking(speaking, speaking.turn).phase, "idle");
  const menu = openSettings(next);
  assert.equal(menu.phase, "settings");
  assert.deepEqual(finishThinking(menu, next.turn), menu);
});

test("settings selection wraps within static rows", () => {
  let state = openSettings(initialState());
  state = moveSelection(state, -1);
  assert.equal(state.selection, 3);
  state = moveSelection(state, 1);
  assert.equal(state.selection, 0);
  assert.equal(moveSelection(initialState(), 1).phase, "idle");
});

test("preferences survive missing or denied storage safely", () => {
  assert.deepEqual(readPreferences(null), { theme: "system", locale: "en" });
  assert.deepEqual(
    readPreferences({
      getItem() {
        throw Error("denied");
      },
    }),
    { theme: "system", locale: "en" },
  );
  assert.deepEqual(
    readPreferences({
      getItem(k) {
        return k.endsWith("theme") ? "dark" : "zh";
      },
    }),
    { theme: "dark", locale: "zh" },
  );
  assert.deepEqual(
    readPreferences({
      getItem() {
        return "<invalid>";
      },
    }),
    { theme: "system", locale: "en" },
  );
  assert.equal(resolveTheme("system", true), "dark");
  assert.equal(resolveTheme("system", false), "light");
  assert.equal(resolveTheme("light", true), "light");
  assert.equal(resolveTheme("dark", false), "dark");
});
