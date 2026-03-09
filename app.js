(() => {
  const FEEDBACK_MS = 3200;
  const RAPID_SECONDS = 60;
  const FLASH_PREVIEW_SECONDS = 60;
  const FLASH_MATCH_SECONDS = 120;

  const SETTINGS_KEY = "knd_settings_v1";
  const PROGRESS_KEY = "knd_progress_v1";
  const RECENT_KEY = "knd_recent_v1";

  const defaultSettings = {
    soundOn: true,
    timerOn: true,
    difficulty: "all",
    fullscreen: false,
    questionCount: 10,
    questionTime: 10,
  };

  const defaultProgress = {
    totalGames: 0,
    totalCorrect: 0,
    totalWrong: 0,
    modes: {
      classic: { played: 0, scoreTotal: 0, bestScore: 0 },
      rapid: { played: 0, scoreTotal: 0, bestScore: 0 },
      flash: { played: 0, scoreTotal: 0, bestScore: 0 },
    },
    categoryStats: {},
  };

  const state = {
    settings: loadJSON(SETTINGS_KEY, defaultSettings),
    progress: loadJSON(PROGRESS_KEY, defaultProgress),
    questions: [],
    recentIds: loadJSON(RECENT_KEY, []),
    screen: "start",
    mode: null,
    lastMode: null,
    session: null,
    timerHandle: null,
  };

  const el = {
    screens: {
      start: document.getElementById("screen-start"),
      settings: document.getElementById("screen-settings"),
      howto: document.getElementById("screen-howto"),
      game: document.getElementById("screen-game"),
      flashStudy: document.getElementById("screen-flash-study"),
      flashMatch: document.getElementById("screen-flash-match"),
      result: document.getElementById("screen-result"),
    },
    loadStatus: document.getElementById("load-status"),

    settingSound: document.getElementById("setting-sound"),
    settingTimer: document.getElementById("setting-timer"),
    settingDifficulty: document.getElementById("setting-difficulty"),
    settingFullscreen: document.getElementById("setting-fullscreen"),
    settingQuestionCount: document.getElementById("setting-question-count"),
    settingQuestionTime: document.getElementById("setting-question-time"),

    gameModeTitle: document.getElementById("game-mode-title"),
    metricScore: document.getElementById("metric-score"),
    metricTimer: document.getElementById("metric-timer"),
    metricProgress: document.getElementById("metric-progress"),
    questionStem: document.getElementById("question-stem"),
    optionsGrid: document.getElementById("options-grid"),

    feedbackOverlay: document.getElementById("feedback-overlay"),
    feedbackTitle: document.getElementById("feedback-title"),
    feedbackPoints: document.getElementById("feedback-points"),
    feedbackSelected: document.getElementById("feedback-selected"),
    feedbackCorrect: document.getElementById("feedback-correct"),
    feedbackAnalysis: document.getElementById("feedback-analysis"),
    feedbackMeta: document.getElementById("feedback-meta"),
    feedbackCountdown: document.getElementById("feedback-countdown"),
    feedbackContinue: document.getElementById("feedback-continue"),

    flashStudyList: document.getElementById("flash-study-list"),
    flashGrid: document.getElementById("flash-grid"),
    flashScore: document.getElementById("flash-score"),
    flashTimer: document.getElementById("flash-timer"),
    flashProgress: document.getElementById("flash-progress"),
    flashHelper: document.getElementById("flash-helper"),

    resultScore: document.getElementById("result-score"),
    resultCorrect: document.getElementById("result-correct"),
    resultWrong: document.getElementById("result-wrong"),
    resultTimeout: document.getElementById("result-timeout"),
    resultBonus: document.getElementById("result-bonus"),
    resultWrongList: document.getElementById("result-wrong-list"),
    resultCategoryList: document.getElementById("result-category-list"),
  };

  init();

  async function init() {
    bindEvents();
    syncSettingsUI();

    try {
      state.questions = await loadQuestionsWithFallback();
      el.loadStatus.textContent = `${state.questions.length} soru hazır.`;
    } catch (err) {
      console.error(err);
      el.loadStatus.textContent =
        "Soru bankası yüklenemedi. Yerel sunucu ile aç: python3 -m http.server 8000";
      el.loadStatus.style.color = "#ffd4c8";
    }

    startTicker();
  }

  async function loadQuestionsWithFallback() {
    const candidates = [
      "data/questions.json",
      "./data/questions.json",
      "../data/questions.json",
      "/data/questions.json",
      new URL("data/questions.json", window.location.href).toString(),
    ];

    const tried = new Set();
    for (const path of candidates) {
      const key = String(path);
      if (tried.has(key)) continue;
      tried.add(key);

      try {
        const res = await fetch(path, { cache: "no-store" });
        if (!res.ok) continue;
        const raw = await res.json();
        if (Array.isArray(raw) && raw.length) return raw;
      } catch {
        // Bir sonraki aday yolu dene.
      }
    }

    const embedded = document.getElementById("embedded-questions-json");
    if (embedded?.textContent) {
      try {
        const raw = JSON.parse(embedded.textContent);
        if (Array.isArray(raw) && raw.length) return raw;
      } catch {
        // Geçersiz gömülü JSON.
      }
    }

    throw new Error("Soru bankası bulunamadı");
  }

  function bindEvents() {
    document.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-action]");
      if (!btn) return;
      const action = btn.dataset.action;

      if (action === "open-settings") return showScreen("settings");
      if (action === "open-howto") return showScreen("howto");
      if (action === "back-home") return showScreen("start");
      if (action === "start-classic") return startClassic();
      if (action === "start-rapid") return startRapid();
      if (action === "start-flash-study") return startFlashStudy();
      if (action === "start-flash-match") return startFlashMatch();
      if (action === "continue-feedback") return continueAfterFeedback();
      if (action === "restart-last-mode") return restartLastMode();

      if (action === "toggle-sound") {
        state.settings.soundOn = !state.settings.soundOn;
        persistSettings();
        return syncSettingsUI();
      }
      if (action === "toggle-timer") {
        state.settings.timerOn = !state.settings.timerOn;
        persistSettings();
        return syncSettingsUI();
      }
      if (action === "cycle-difficulty") {
        const order = ["all", "easy", "medium", "hard"];
        const idx = order.indexOf(state.settings.difficulty);
        state.settings.difficulty = order[(idx + 1) % order.length];
        persistSettings();
        return syncSettingsUI();
      }
      if (action === "toggle-fullscreen") return toggleFullscreen();

      if (action === "question-count-minus") {
        state.settings.questionCount = clamp(state.settings.questionCount - 1, 5, 20);
        persistSettings();
        return syncSettingsUI();
      }
      if (action === "question-count-plus") {
        state.settings.questionCount = clamp(state.settings.questionCount + 1, 5, 20);
        persistSettings();
        return syncSettingsUI();
      }
      if (action === "question-time-minus") {
        state.settings.questionTime = clamp(state.settings.questionTime - 1, 5, 30);
        persistSettings();
        return syncSettingsUI();
      }
      if (action === "question-time-plus") {
        state.settings.questionTime = clamp(state.settings.questionTime + 1, 5, 30);
        persistSettings();
        return syncSettingsUI();
      }
    });

    el.optionsGrid.addEventListener("click", (event) => {
      const btn = event.target.closest(".option-btn");
      if (!btn || !state.session || !state.session.currentQuestion) return;
      const index = Number(btn.dataset.optionIndex);
      submitAnswer(index);
    });

    el.flashGrid.addEventListener("click", (event) => {
      const btn = event.target.closest(".flash-card");
      if (!btn || !state.session || state.mode !== "flash") return;
      selectFlashCard(Number(btn.dataset.cardIndex));
    });
  }

  function startTicker() {
    if (state.timerHandle) clearInterval(state.timerHandle);
    state.timerHandle = setInterval(tick, 100);
  }

  function tick() {
    if (!state.session) return;

    if (state.screen === "game") {
      renderGameHeader();

      if (state.session.feedback) {
        const leftMs = state.session.feedback.until - nowMs();
        const left = Math.max(0, Math.ceil(leftMs / 1000));
        el.feedbackCountdown.textContent =
          state.mode === "rapid" ? `Otomatik devam: ${left} sn` : `Devam butonu ${left} sn sonra açılır`;

        if (state.mode === "rapid" && leftMs <= 0) continueAfterFeedback();
        if (state.mode === "classic") {
          el.feedbackContinue.disabled = leftMs > 0;
        }
      } else if (state.mode === "classic" && state.settings.timerOn) {
        if (questionSecondsLeft() <= 0) submitTimeout();
      } else if (state.mode === "rapid") {
        if (rapidSecondsLeft() <= 0) finishRound();
      }
    }

    if (state.screen === "flash-match" && state.mode === "flash") {
      renderFlashHeader();
      if (state.session.previewUntil) {
        const leftMs = state.session.previewUntil - nowMs();
        if (leftMs <= 0) {
          state.session.previewUntil = 0;
          state.session.matchStartedAt = nowMs();
          state.session.cards.forEach((card) => {
            if (!card.matched) card.revealed = false;
          });
          renderFlashGrid();
        }
      } else if (state.settings.timerOn && flashSecondsLeft() <= 0) {
        finishRound();
      }

      if (state.session.flashHideAt && nowMs() >= state.session.flashHideAt) {
        const a = state.session.cards[state.session.firstPick];
        const b = state.session.cards[state.session.secondPick];
        if (a && b && !a.matched && !b.matched) {
          a.revealed = false;
          b.revealed = false;
        }
        state.session.firstPick = null;
        state.session.secondPick = null;
        state.session.flashHideAt = 0;
        renderFlashGrid();
      }
    }
  }

  function showScreen(name) {
    state.screen = name;
    Object.entries(el.screens).forEach(([key, node]) => {
      node.classList.toggle("active", key === name);
    });
  }

  function syncSettingsUI() {
    el.settingSound.textContent = state.settings.soundOn ? "Açık" : "Kapalı";
    el.settingTimer.textContent = state.settings.timerOn ? "Açık" : "Kapalı";
    el.settingDifficulty.textContent = difficultyLabel(state.settings.difficulty);
    el.settingFullscreen.textContent = document.fullscreenElement ? "Açık" : "Kapalı";
    el.settingQuestionCount.textContent = String(state.settings.questionCount);
    el.settingQuestionTime.textContent = String(state.settings.questionTime);
  }

  function startClassic() {
    if (!state.questions.length) return;

    const questions = prepareQuestions(state.settings.questionCount);
    if (!questions.length) return;

    state.mode = "classic";
    state.lastMode = "classic";
    state.session = createSessionBase();
    state.session.questions = questions;
    state.session.index = 0;

    showScreen("game");
    setCurrentQuestion(questions[0]);
    renderQuestion();
    hideFeedback();
  }

  function startRapid() {
    if (!state.questions.length) return;

    const pool = prepareQuestions(state.questions.length);
    if (!pool.length) return;

    state.mode = "rapid";
    state.lastMode = "rapid";
    state.session = createSessionBase();
    state.session.pool = pool;
    state.session.rapidStartedAt = nowMs();
    state.session.rapidPausedMs = 0;
    state.session.rapidPauseAt = 0;

    showScreen("game");
    setCurrentQuestion(nextRapidQuestion());
    renderQuestion();
    hideFeedback();
  }

  function startFlashStudy() {
    if (!state.questions.length) return;

    const pairs = prepareQuestions(8).map((q) => ({
      id: q.id,
      concept: q.concept_or_stem,
      meaning: q.correct_answer,
      category: q.category,
      tags: q.tags || [],
    }));

    state.mode = "flash";
    state.lastMode = "flash";
    state.session = createSessionBase();
    state.session.pairs = pairs;

    renderFlashStudy();
    showScreen("flash-study");
  }

  function startFlashMatch() {
    if (!state.session || !state.session.pairs?.length) return;

    const cards = [];
    state.session.pairs.forEach((pair) => {
      cards.push({ pairId: pair.id, text: pair.concept, type: "concept", revealed: true, matched: false });
      cards.push({ pairId: pair.id, text: pair.meaning, type: "meaning", revealed: true, matched: false });
    });
    shuffle(cards);

    state.session.cards = cards;
    state.session.firstPick = null;
    state.session.secondPick = null;
    state.session.flashHideAt = 0;
    state.session.previewUntil = nowMs() + FLASH_PREVIEW_SECONDS * 1000;
    state.session.matchStartedAt = 0;

    showScreen("flash-match");
    renderFlashGrid();
    renderFlashHeader();
  }

  function createSessionBase() {
    return {
      score: 0,
      correct: 0,
      wrong: 0,
      timeout: 0,
      streak: 0,
      streakBonusHits: 0,
      answered: 0,
      rapidUsedIds: [],
      wrongConcepts: {},
      categoryCorrect: {},
      categoryWrong: {},
      feedback: null,
      currentQuestion: null,
      currentOptions: [],
      correctIndex: -1,
      questionStartedAt: 0,
      questionPausedMs: 0,
      questionPauseAt: 0,
    };
  }

  function setCurrentQuestion(question) {
    state.session.currentQuestion = question;
    const opts = [question.correct_answer, ...question.wrong_answers];
    shuffle(opts);
    state.session.currentOptions = opts;
    state.session.correctIndex = opts.indexOf(question.correct_answer);
    if (state.mode === "rapid") {
      state.session.rapidUsedIds.push(question.id);
    }
    state.session.questionStartedAt = nowMs();
    state.session.questionPausedMs = 0;
    state.session.questionPauseAt = 0;
  }

  function renderQuestion() {
    const q = state.session.currentQuestion;
    if (!q) return;

    el.gameModeTitle.textContent = modeLabel(state.mode);
    el.questionStem.textContent = q.concept_or_stem;

    [...el.optionsGrid.querySelectorAll(".option-btn")].forEach((btn, idx) => {
      const prefix = String.fromCharCode(65 + idx);
      btn.textContent = `${prefix}) ${state.session.currentOptions[idx]}`;
      btn.disabled = false;
    });

    renderGameHeader();
  }

  function renderGameHeader() {
    el.metricScore.textContent = `Puan: ${state.session.score}`;

    if (state.mode === "classic") {
      const t = state.settings.timerOn ? questionSecondsLeft() : "-";
      el.metricTimer.textContent = `Süre: ${t}`;
      el.metricProgress.textContent = `İlerleme: ${state.session.index + 1}/${state.session.questions.length}`;
    } else if (state.mode === "rapid") {
      el.metricTimer.textContent = `Süre: ${rapidSecondsLeft()}`;
      el.metricProgress.textContent = `İlerleme: ${state.session.answered} soru`;
    }
  }

  function submitAnswer(index) {
    if (!state.session || !state.session.currentQuestion || state.session.feedback) return;

    const question = state.session.currentQuestion;
    const isCorrect = index === state.session.correctIndex;

    let points = 0;
    if (isCorrect) {
      state.session.correct += 1;
      state.session.streak += 1;
      points = 10;
      if (state.session.streak % 3 === 0) {
        points += 10;
        state.session.streakBonusHits += 1;
      }
      plusCategory(state.session.categoryCorrect, question.category, 1);
    } else {
      state.session.wrong += 1;
      state.session.streak = 0;
      points = -3;
      plusCategory(state.session.categoryWrong, question.category, 1);
      plusCategory(state.session.wrongConcepts, question.concept_or_stem, 1);
    }

    state.session.score += points;
    state.session.answered += 1;

    showFeedback({
      isCorrect,
      timedOut: false,
      selected: state.session.currentOptions[index],
      correct: question.correct_answer,
      explanation: question.short_explanation,
      points,
      category: question.category,
      tags: question.tags || [],
    });
  }

  function submitTimeout() {
    if (!state.session || !state.session.currentQuestion || state.session.feedback) return;

    const question = state.session.currentQuestion;
    state.session.timeout += 1;
    state.session.streak = 0;
    state.session.answered += 1;
    state.session.wrong += 1;
    plusCategory(state.session.categoryWrong, question.category, 1);
    plusCategory(state.session.wrongConcepts, question.concept_or_stem, 1);

    showFeedback({
      isCorrect: false,
      timedOut: true,
      selected: "Süre doldu",
      correct: question.correct_answer,
      explanation: question.short_explanation,
      points: 0,
      category: question.category,
      tags: question.tags || [],
    });
  }

  function showFeedback(feedback) {
    if (state.mode === "classic") pauseQuestionTimer();
    if (state.mode === "rapid") pauseRapidTimer();

    state.session.feedback = {
      ...feedback,
      until: nowMs() + FEEDBACK_MS,
    };

    [...el.optionsGrid.querySelectorAll(".option-btn")].forEach((btn) => {
      btn.disabled = true;
    });

    el.feedbackTitle.textContent = feedback.timedOut
      ? "Süre Doldu"
      : feedback.isCorrect
      ? "Doğru Cevap"
      : "Yanlış Cevap";
    el.feedbackTitle.style.color = feedback.isCorrect ? "var(--ok)" : feedback.timedOut ? "var(--warn)" : "var(--danger)";

    el.feedbackPoints.textContent = `${feedback.points > 0 ? "+" : ""}${feedback.points}`;
    el.feedbackSelected.textContent = `Seçimin: ${feedback.selected}`;
    el.feedbackCorrect.textContent = `Doğru Yorum: ${feedback.correct}`;
    el.feedbackCorrect.style.color = "var(--ok)";
    el.feedbackAnalysis.textContent = `Soru Analizi: ${feedback.explanation}`;
    el.feedbackMeta.textContent = `Kategori: ${feedback.category} | Etiketler: ${(feedback.tags || []).slice(0, 4).join(", ")}`;

    if (state.mode === "classic") {
      el.feedbackContinue.style.display = "inline-flex";
      el.feedbackContinue.disabled = true;
    } else {
      el.feedbackContinue.style.display = "none";
    }

    el.feedbackOverlay.classList.remove("hidden");
  }

  function continueAfterFeedback() {
    if (!state.session?.feedback) return;
    if (nowMs() < state.session.feedback.until) return;

    hideFeedback();

    if (state.mode === "classic") {
      state.session.index += 1;
      if (state.session.index >= state.session.questions.length) return finishRound();
      setCurrentQuestion(state.session.questions[state.session.index]);
      renderQuestion();
      return;
    }

    if (state.mode === "rapid") {
      resumeRapidTimer();
      if (rapidSecondsLeft() <= 0) return finishRound();
      const next = nextRapidQuestion();
      if (!next) return finishRound();
      setCurrentQuestion(next);
      renderQuestion();
    }
  }

  function hideFeedback() {
    state.session.feedback = null;
    el.feedbackOverlay.classList.add("hidden");
  }

  function prepareQuestions(count) {
    let pool = state.questions.slice();

    if (state.settings.difficulty !== "all") {
      pool = pool.filter((q) => q.difficulty === state.settings.difficulty);
    }

    if (!pool.length) return [];

    const recent = new Set(state.recentIds);
    const primary = pool.filter((q) => !recent.has(q.id));
    const secondary = pool.filter((q) => recent.has(q.id));
    shuffle(primary);
    shuffle(secondary);

    const combined = primary.concat(secondary);
    return combined.slice(0, Math.min(count, combined.length));
  }

  function nextRapidQuestion() {
    if (!state.session.pool.length) {
      state.session.pool = prepareQuestions(state.questions.length);
    }

    if (!state.session.pool.length) return null;
    return state.session.pool.shift();
  }

  function questionSecondsLeft() {
    if (!state.settings.timerOn) return state.settings.questionTime;

    let elapsed = nowMs() - state.session.questionStartedAt - state.session.questionPausedMs;
    if (state.session.questionPauseAt) elapsed -= nowMs() - state.session.questionPauseAt;

    return Math.max(0, Math.ceil((state.settings.questionTime * 1000 - elapsed) / 1000));
  }

  function pauseQuestionTimer() {
    if (!state.session.questionPauseAt) state.session.questionPauseAt = nowMs();
  }

  function rapidSecondsLeft() {
    let elapsed = nowMs() - state.session.rapidStartedAt - state.session.rapidPausedMs;
    if (state.session.rapidPauseAt) elapsed -= nowMs() - state.session.rapidPauseAt;
    return Math.max(0, Math.ceil((RAPID_SECONDS * 1000 - elapsed) / 1000));
  }

  function pauseRapidTimer() {
    if (!state.session.rapidPauseAt) state.session.rapidPauseAt = nowMs();
  }

  function resumeRapidTimer() {
    if (!state.session.rapidPauseAt) return;
    state.session.rapidPausedMs += nowMs() - state.session.rapidPauseAt;
    state.session.rapidPauseAt = 0;
  }

  function flashSecondsLeft() {
    if (!state.settings.timerOn) return FLASH_MATCH_SECONDS;
    if (!state.session.matchStartedAt) return FLASH_MATCH_SECONDS;
    const elapsed = nowMs() - state.session.matchStartedAt;
    return Math.max(0, Math.ceil((FLASH_MATCH_SECONDS * 1000 - elapsed) / 1000));
  }

  function renderFlashStudy() {
    el.flashStudyList.innerHTML = "";
    state.session.pairs.forEach((pair, i) => {
      const row = document.createElement("div");
      row.className = "pair-row";
      row.innerHTML = `<span>${i + 1}. ${escapeHTML(pair.concept)}</span><span>${escapeHTML(pair.meaning)}</span>`;
      el.flashStudyList.appendChild(row);
    });
  }

  function renderFlashHeader() {
    const matched = state.session.cards.filter((c) => c.matched && c.type === "concept").length;
    el.flashScore.textContent = `Puan: ${state.session.score}`;
    if (state.session.previewUntil) {
      const left = Math.max(0, Math.ceil((state.session.previewUntil - nowMs()) / 1000));
      el.flashTimer.textContent = `Ön İzleme: ${left}`;
      el.flashHelper.textContent = "Kartlar açık: kavram-anlam eşlerini ezberle.";
    } else {
      el.flashTimer.textContent = `Süre: ${flashSecondsLeft()}`;
      el.flashHelper.textContent = "Eşleştirmeye başla.";
    }
    el.flashProgress.textContent = `İlerleme: ${matched}/8 eşleşme`;
  }

  function renderFlashGrid() {
    el.flashGrid.innerHTML = "";
    state.session.cards.forEach((card, index) => {
      const btn = document.createElement("button");
      btn.className = "flash-card";
      btn.dataset.cardIndex = String(index);

      if (card.matched) btn.classList.add("matched");
      if (!card.revealed && !card.matched) btn.classList.add("hidden-face");

      btn.textContent = card.revealed || card.matched ? card.text : "?";
      btn.disabled = Boolean(state.session.previewUntil) || card.matched;

      el.flashGrid.appendChild(btn);
    });
  }

  function selectFlashCard(index) {
    if (state.session.previewUntil || state.session.flashHideAt) return;

    const card = state.session.cards[index];
    if (!card || card.matched || card.revealed) return;

    card.revealed = true;
    renderFlashGrid();

    if (state.session.firstPick == null) {
      state.session.firstPick = index;
      return;
    }

    state.session.secondPick = index;
    const a = state.session.cards[state.session.firstPick];
    const b = state.session.cards[state.session.secondPick];

    if (a.pairId === b.pairId && a.type !== b.type) {
      a.matched = true;
      b.matched = true;
      state.session.firstPick = null;
      state.session.secondPick = null;

      state.session.correct += 1;
      state.session.score += 5;

      const pair = state.session.pairs.find((p) => p.id === a.pairId);
      if (pair) plusCategory(state.session.categoryCorrect, pair.category, 1);

      renderFlashGrid();
      renderFlashHeader();

      const matched = state.session.cards.filter((c) => c.matched && c.type === "concept").length;
      if (matched === 8) finishRound();
    } else {
      state.session.wrong += 1;
      state.session.score -= 1;

      const pair = state.session.pairs.find((p) => p.id === a.pairId);
      if (pair) {
        plusCategory(state.session.wrongConcepts, pair.concept, 1);
        plusCategory(state.session.categoryWrong, pair.category, 1);
      }

      state.session.flashHideAt = nowMs() + 850;
      renderFlashHeader();
    }
  }

  function finishRound() {
    persistRound();
    renderResult();
    showScreen("result");
  }

  function persistRound() {
    const session = state.session;
    if (!session) return;

    state.progress.totalGames += 1;
    state.progress.totalCorrect += session.correct;
    state.progress.totalWrong += session.wrong;

    const modeStat = state.progress.modes[state.mode];
    modeStat.played += 1;
    modeStat.scoreTotal += session.score;
    modeStat.bestScore = Math.max(modeStat.bestScore, session.score);

    const allCats = new Set([...Object.keys(session.categoryCorrect), ...Object.keys(session.categoryWrong)]);
    allCats.forEach((cat) => {
      const row = state.progress.categoryStats[cat] || { correct: 0, wrong: 0 };
      row.correct += session.categoryCorrect[cat] || 0;
      row.wrong += session.categoryWrong[cat] || 0;
      state.progress.categoryStats[cat] = row;
    });

    state.recentIds.push(...collectRoundIds());
    state.recentIds = uniqueTail(state.recentIds, 25);

    localStorage.setItem(PROGRESS_KEY, JSON.stringify(state.progress));
    localStorage.setItem(RECENT_KEY, JSON.stringify(state.recentIds));
  }

  function collectRoundIds() {
    if (!state.session) return [];
    if (state.mode === "classic") return state.session.questions.map((q) => q.id);
    if (state.mode === "rapid") {
      return (state.session.rapidUsedIds || []).slice(-15);
    }
    if (state.mode === "flash") return state.session.pairs.map((p) => p.id);
    return [];
  }

  function renderResult() {
    const s = state.session;
    el.resultScore.textContent = `Toplam Puan: ${s.score}`;
    el.resultCorrect.textContent = `Doğru Sayısı: ${s.correct}`;
    el.resultWrong.textContent = `Yanlış Sayısı: ${s.wrong}`;
    el.resultTimeout.textContent = `Süre Aşımı: ${s.timeout}`;
    el.resultBonus.textContent = `Seri Bonusu: ${s.streakBonusHits}`;

    const wrongSorted = sortCounter(s.wrongConcepts).slice(0, 5);
    el.resultWrongList.innerHTML = "";
    if (!wrongSorted.length) {
      el.resultWrongList.innerHTML = "<li>Bu turda yanlış yapılan kavram yok.</li>";
    } else {
      wrongSorted.forEach(([concept, count]) => {
        const li = document.createElement("li");
        li.textContent = `${concept} (${count})`;
        el.resultWrongList.appendChild(li);
      });
    }

    const categories = new Set([...Object.keys(s.categoryCorrect), ...Object.keys(s.categoryWrong)]);
    const rows = [];
    categories.forEach((cat) => {
      const c = s.categoryCorrect[cat] || 0;
      const w = s.categoryWrong[cat] || 0;
      const t = c + w;
      if (t > 0) rows.push([cat, Math.round((c / t) * 100), c, w]);
    });
    rows.sort((a, b) => b[1] - a[1]);

    el.resultCategoryList.innerHTML = "";
    if (!rows.length) {
      el.resultCategoryList.innerHTML = "<li>Veri yok.</li>";
    } else {
      rows.slice(0, 5).forEach((row) => {
        const li = document.createElement("li");
        li.textContent = `${row[0]}: %${row[1]} (D:${row[2]} / Y:${row[3]})`;
        el.resultCategoryList.appendChild(li);
      });
    }
  }

  function restartLastMode() {
    if (state.lastMode === "classic") return startClassic();
    if (state.lastMode === "rapid") return startRapid();
    if (state.lastMode === "flash") return startFlashStudy();
    showScreen("start");
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
    setTimeout(syncSettingsUI, 120);
  }

  function modeLabel(mode) {
    if (mode === "classic") return "Klasik Test Modu";
    if (mode === "rapid") return "Hızlı Tur";
    if (mode === "flash") return "Kart Eşleştirme";
    return "-";
  }

  function difficultyLabel(value) {
    return { all: "Tümü", easy: "Kolay", medium: "Orta", hard: "Zor" }[value] || "Tümü";
  }

  function plusCategory(counter, key, delta) {
    counter[key] = (counter[key] || 0) + delta;
  }

  function sortCounter(counter) {
    return Object.entries(counter || {}).sort((a, b) => b[1] - a[1]);
  }

  function shuffle(arr) {
    for (let i = arr.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
  }

  function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  function loadJSON(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return cloneValue(fallback);
      const parsed = JSON.parse(raw);
      if (Array.isArray(fallback)) return Array.isArray(parsed) ? parsed : cloneValue(fallback);
      if (isObject(fallback) && isObject(parsed)) return deepMerge(cloneValue(fallback), parsed);
      return parsed;
    } catch {
      return cloneValue(fallback);
    }
  }

  function persistSettings() {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(state.settings));
  }

  function uniqueTail(values, max) {
    const seen = new Set();
    const out = [];
    for (let i = values.length - 1; i >= 0; i -= 1) {
      const val = values[i];
      if (seen.has(val)) continue;
      seen.add(val);
      out.push(val);
      if (out.length >= max) break;
    }
    return out.reverse();
  }

  function cloneValue(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function isObject(value) {
    return value && typeof value === "object" && !Array.isArray(value);
  }

  function deepMerge(base, patch) {
    Object.keys(patch).forEach((key) => {
      if (isObject(base[key]) && isObject(patch[key])) {
        deepMerge(base[key], patch[key]);
      } else {
        base[key] = patch[key];
      }
    });
    return base;
  }

  function escapeHTML(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function nowMs() {
    return performance.now();
  }
})();
