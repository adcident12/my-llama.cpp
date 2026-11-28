// Which profile the dropdown shows, and when Restart / Stop ask first (2026-11-28).
// The dropdown used to stay on config.json's defaultProfile while another profile ran; Restart sends the dropdown's
// value, so one click switched the model Ares, OpenCode and MyPay's OCR all use. Plain functions, loaded by
// index.html before app.js and required by tests/pick.test.js.
(function (root) {
  /** The running profile until the user picks one; otherwise what is shown now. */
  function profileToShow(state, names, current, touched) {
    if (touched || !state || !state.running || !state.profile) return current;
    return names.indexOf(state.profile) >= 0 ? state.profile : current;
  }

  /** A question when Restart would switch to another profile; null when it restarts the same one or nothing runs. */
  function restartQuestion(state, chosen) {
    if (!state || !state.running || !state.profile || state.profile === chosen) return null;
    return 'Restart จะเปลี่ยนโมเดลจาก ' + state.profile + ' เป็น ' + chosen
      + '\nAres, OpenCode และ OCR ของ MyPay จะใช้โมเดลใหม่นี้ ทำต่อไหม?';
  }

  /** A question before stopping a running profile; null when nothing runs. */
  function stopQuestion(state) {
    if (!state || !state.running) return null;
    return 'หยุด ' + (state.profile || 'llama.cpp') + '?\nAres, OpenCode และ OCR ของ MyPay จะตอบไม่ได้จนกว่าจะ Start ใหม่';
  }

  const api = { profileToShow, restartQuestion, stopQuestion };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.LlamaPick = api;
})(this);
