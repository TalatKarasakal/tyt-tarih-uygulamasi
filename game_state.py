from __future__ import annotations

import json
import random
from collections import Counter, deque
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

import pygame

from question_bank import FlashPair, Question, build_flash_pairs, prepare_round_questions, shuffle_options
from scoring import ScoreManager
from settings import (
    FEEDBACK_READ_SECONDS,
    FLASH_MATCH_SECONDS,
    FLASH_PREVIEW_SECONDS,
    RAPID_ROUND_SECONDS,
    GameSettings,
)


class ScreenState(str, Enum):
    START = "start"
    HOW_TO_PLAY = "how_to_play"
    SETTINGS = "settings"
    GAMEPLAY = "gameplay"
    RESULT = "result"
    FLASH_STUDY = "flash_study"
    FLASH_MATCH = "flash_match"


class GameMode(str, Enum):
    CLASSIC = "classic"
    RAPID = "rapid"
    FLASH = "flash"


@dataclass
class FeedbackData:
    is_correct: bool
    timed_out: bool
    selected_text: str
    correct_text: str
    explanation: str
    points_delta: int
    category: str
    tags: list[str]


@dataclass
class FlashCard:
    card_id: int
    pair_id: int
    text: str
    kind: str
    revealed: bool = False
    matched: bool = False


class GameState:
    def __init__(
        self,
        settings: GameSettings,
        questions: list[Question],
        progress_path: Path,
    ) -> None:
        self.settings = settings
        self.all_questions = questions
        self.progress_path = progress_path
        self.score = ScoreManager()
        self.rng = random.Random()

        self.current_screen = ScreenState.START
        self.current_mode: GameMode | None = None
        self.last_mode: GameMode | None = None

        self.round_questions: list[Question] = []
        self.rapid_pool: list[Question] = []
        self.rapid_used_ids: list[int] = []

        self.current_question: Question | None = None
        self.current_options: list[str] = []
        self.current_correct_option: int = -1
        self.current_index = 0

        self.question_started_ms = 0
        self.question_paused_ms = 0
        self.question_pause_started_ms: int | None = None

        self.round_started_ms = 0
        self.rapid_paused_ms = 0
        self.rapid_pause_started_ms: int | None = None

        self.feedback: FeedbackData | None = None
        self.feedback_auto_advance_at: int | None = None
        self.feedback_hold_until_ms = 0

        self.recent_ids: deque[int] = deque(maxlen=25)
        self.wrong_concepts: Counter[str] = Counter()
        self.category_correct: Counter[str] = Counter()
        self.category_wrong: Counter[str] = Counter()

        self.rapid_answered_count = 0

        self.flash_pairs: list[FlashPair] = []
        self.flash_cards: list[FlashCard] = []
        self.flash_first_pick: int | None = None
        self.flash_second_pick: int | None = None
        self.flash_hide_at_ms: int | None = None
        self.flash_message = ""
        self.flash_message_until_ms = 0
        self.flash_started_ms = 0
        self.flash_preview_until_ms: int | None = None

        self.progress_data = self._load_progress()

    def _default_progress(self) -> dict:
        return {
            "total_games": 0,
            "total_correct": 0,
            "total_wrong": 0,
            "modes": {
                "classic": {"played": 0, "score_total": 0, "best_score": 0},
                "rapid": {"played": 0, "score_total": 0, "best_score": 0},
                "flash": {"played": 0, "score_total": 0, "best_score": 0},
            },
            "category_stats": {},
            "last_played": "",
        }

    def _load_progress(self) -> dict:
        if not self.progress_path.exists():
            return self._default_progress()

        try:
            with self.progress_path.open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (json.JSONDecodeError, OSError):
            return self._default_progress()

        merged = self._default_progress()
        merged.update({k: v for k, v in raw.items() if k in merged and k != "modes"})
        if isinstance(raw.get("modes"), dict):
            for mode_key in merged["modes"]:
                if isinstance(raw["modes"].get(mode_key), dict):
                    merged["modes"][mode_key].update(raw["modes"][mode_key])
        if isinstance(raw.get("category_stats"), dict):
            merged["category_stats"] = raw["category_stats"]
        return merged

    def _save_progress(self) -> None:
        with self.progress_path.open("w", encoding="utf-8") as handle:
            json.dump(self.progress_data, handle, ensure_ascii=False, indent=2)

    def _reset_round_metrics(self) -> None:
        self.score.reset()
        self.wrong_concepts.clear()
        self.category_correct.clear()
        self.category_wrong.clear()

        self.round_questions = []
        self.rapid_pool = []
        self.rapid_used_ids = []

        self.feedback = None
        self.feedback_auto_advance_at = None
        self.feedback_hold_until_ms = 0

        self.rapid_answered_count = 0
        self.current_index = 0
        self.current_question = None
        self.current_options = []
        self.current_correct_option = -1

        self.question_started_ms = 0
        self.question_paused_ms = 0
        self.question_pause_started_ms = None

        self.round_started_ms = 0
        self.rapid_paused_ms = 0
        self.rapid_pause_started_ms = None

        self.flash_first_pick = None
        self.flash_second_pick = None
        self.flash_hide_at_ms = None
        self.flash_message = ""
        self.flash_message_until_ms = 0
        self.flash_started_ms = 0
        self.flash_preview_until_ms = None

    def _set_feedback_hold(self) -> None:
        now = pygame.time.get_ticks()
        self.feedback_hold_until_ms = now + (FEEDBACK_READ_SECONDS * 1000)

    def feedback_seconds_left(self) -> int:
        if self.feedback is None:
            return 0
        now = pygame.time.get_ticks()
        return max(0, int((self.feedback_hold_until_ms - now) / 1000 + 0.999))

    def can_continue_feedback(self) -> bool:
        if self.feedback is None:
            return False
        return pygame.time.get_ticks() >= self.feedback_hold_until_ms

    def _pause_question_timer(self) -> None:
        if self.question_pause_started_ms is None:
            self.question_pause_started_ms = pygame.time.get_ticks()

    def _elapsed_question_ms(self) -> int:
        if self.current_question is None:
            return 0
        now = pygame.time.get_ticks()
        paused = self.question_paused_ms
        if self.question_pause_started_ms is not None:
            paused += now - self.question_pause_started_ms
        return max(0, now - self.question_started_ms - paused)

    def _pause_rapid_timer(self) -> None:
        if self.rapid_pause_started_ms is None:
            self.rapid_pause_started_ms = pygame.time.get_ticks()

    def _resume_rapid_timer(self) -> None:
        if self.rapid_pause_started_ms is None:
            return
        now = pygame.time.get_ticks()
        self.rapid_paused_ms += now - self.rapid_pause_started_ms
        self.rapid_pause_started_ms = None

    def _elapsed_rapid_ms(self) -> int:
        if self.current_mode != GameMode.RAPID:
            return 0
        now = pygame.time.get_ticks()
        paused = self.rapid_paused_ms
        if self.rapid_pause_started_ms is not None:
            paused += now - self.rapid_pause_started_ms
        return max(0, now - self.round_started_ms - paused)

    def open_start(self) -> None:
        self.current_screen = ScreenState.START

    def open_how_to_play(self) -> None:
        self.current_screen = ScreenState.HOW_TO_PLAY

    def open_settings(self) -> None:
        self.current_screen = ScreenState.SETTINGS

    def start_classic(self) -> None:
        self._reset_round_metrics()
        self.current_mode = GameMode.CLASSIC
        self.last_mode = GameMode.CLASSIC
        self.round_questions = prepare_round_questions(
            self.all_questions,
            mode="classic",
            count=self.settings.question_count,
            difficulty_filter=self.settings.difficulty_filter,
            recent_ids=self.recent_ids,
            rng=self.rng,
        )
        if not self.round_questions:
            self.round_questions = self.all_questions[:]
            self.rng.shuffle(self.round_questions)
            self.round_questions = self.round_questions[: self.settings.question_count]

        self.current_screen = ScreenState.GAMEPLAY
        self.round_started_ms = pygame.time.get_ticks()
        self._set_question(self.round_questions[0])

    def start_rapid(self) -> None:
        self._reset_round_metrics()
        self.current_mode = GameMode.RAPID
        self.last_mode = GameMode.RAPID
        self.rapid_pool = prepare_round_questions(
            self.all_questions,
            mode="rapid",
            count=len(self.all_questions),
            difficulty_filter=self.settings.difficulty_filter,
            recent_ids=self.recent_ids,
            rng=self.rng,
        )
        if not self.rapid_pool:
            self.rapid_pool = self.all_questions[:]
            self.rng.shuffle(self.rapid_pool)

        self.current_screen = ScreenState.GAMEPLAY
        self.round_started_ms = pygame.time.get_ticks()
        self._set_question(self._next_rapid_question())

    def start_flash(self) -> None:
        self._reset_round_metrics()
        self.current_mode = GameMode.FLASH
        self.last_mode = GameMode.FLASH
        self.flash_pairs = build_flash_pairs(
            self.all_questions,
            difficulty_filter=self.settings.difficulty_filter,
            count=8,
            recent_ids=self.recent_ids,
            rng=self.rng,
        )
        if not self.flash_pairs:
            self.flash_pairs = [
                FlashPair(
                    pair_id=q.id,
                    concept=q.concept_or_stem,
                    meaning=q.correct_answer,
                    category=q.category,
                    tags=q.tags,
                )
                for q in self.all_questions[:8]
            ]

        self._build_flash_cards()
        self.current_screen = ScreenState.FLASH_STUDY

    def _set_question(self, question: Question) -> None:
        self.current_question = question
        self.current_options, self.current_correct_option = shuffle_options(question, self.rng)
        self.question_started_ms = pygame.time.get_ticks()
        self.question_paused_ms = 0
        self.question_pause_started_ms = None
        self.feedback = None
        self.feedback_auto_advance_at = None
        self.feedback_hold_until_ms = 0
        if self.current_mode == GameMode.RAPID:
            self.rapid_used_ids.append(question.id)

    def _next_rapid_question(self) -> Question:
        if not self.rapid_pool:
            self.rapid_pool = prepare_round_questions(
                self.all_questions,
                mode="rapid",
                count=len(self.all_questions),
                difficulty_filter=self.settings.difficulty_filter,
                recent_ids=self.recent_ids,
                rng=self.rng,
            )
            if not self.rapid_pool:
                self.rapid_pool = self.all_questions[:]
                self.rng.shuffle(self.rapid_pool)

        if self.current_question and len(self.rapid_pool) > 1 and self.rapid_pool[0].id == self.current_question.id:
            self.rapid_pool.append(self.rapid_pool.pop(0))

        return self.rapid_pool.pop(0)

    def submit_answer(self, option_index: int) -> None:
        if self.current_screen != ScreenState.GAMEPLAY or self.feedback or self.current_question is None:
            return

        is_correct = option_index == self.current_correct_option
        delta = self.score.apply_answer(is_correct)
        question = self.current_question

        if is_correct:
            self.category_correct[question.category] += 1
        else:
            self.category_wrong[question.category] += 1
            self.wrong_concepts[question.concept_or_stem] += 1

        self.feedback = FeedbackData(
            is_correct=is_correct,
            timed_out=False,
            selected_text=self.current_options[option_index],
            correct_text=question.correct_answer,
            explanation=question.short_explanation,
            points_delta=delta,
            category=question.category,
            tags=question.tags,
        )
        self._set_feedback_hold()

        if self.current_mode == GameMode.CLASSIC:
            self._pause_question_timer()

        if self.current_mode == GameMode.RAPID:
            self._pause_rapid_timer()
            self.feedback_auto_advance_at = self.feedback_hold_until_ms
            self.rapid_answered_count += 1

    def submit_timeout(self) -> None:
        if self.current_screen != ScreenState.GAMEPLAY or self.feedback or self.current_question is None:
            return

        delta = self.score.apply_timeout()
        question = self.current_question
        self.category_wrong[question.category] += 1
        self.wrong_concepts[question.concept_or_stem] += 1

        self.feedback = FeedbackData(
            is_correct=False,
            timed_out=True,
            selected_text="Süre doldu",
            correct_text=question.correct_answer,
            explanation=question.short_explanation,
            points_delta=delta,
            category=question.category,
            tags=question.tags,
        )
        self._set_feedback_hold()

        if self.current_mode == GameMode.CLASSIC:
            self._pause_question_timer()

        if self.current_mode == GameMode.RAPID:
            self._pause_rapid_timer()
            self.feedback_auto_advance_at = self.feedback_hold_until_ms
            self.rapid_answered_count += 1

    def continue_after_feedback(self) -> None:
        if self.feedback is None:
            return
        if not self.can_continue_feedback():
            return

        if self.current_mode == GameMode.CLASSIC:
            self.current_index += 1
            if self.current_index >= len(self.round_questions):
                self.finish_round()
                return
            self._set_question(self.round_questions[self.current_index])
            return

        if self.current_mode == GameMode.RAPID:
            self._resume_rapid_timer()
            if self.get_rapid_time_left() <= 0:
                self.finish_round()
                return
            self._set_question(self._next_rapid_question())

    def start_flash_match(self) -> None:
        if self.current_mode != GameMode.FLASH:
            return

        self.current_screen = ScreenState.FLASH_MATCH
        self.flash_started_ms = 0
        self.flash_preview_until_ms = pygame.time.get_ticks() + (FLASH_PREVIEW_SECONDS * 1000)
        self.flash_first_pick = None
        self.flash_second_pick = None
        self.flash_hide_at_ms = None
        self.flash_message = ""
        self.flash_message_until_ms = 0

        for card in self.flash_cards:
            card.revealed = True
            card.matched = False

    def _build_flash_cards(self) -> None:
        cards: list[FlashCard] = []
        card_id = 0
        for pair in self.flash_pairs:
            cards.append(
                FlashCard(
                    card_id=card_id,
                    pair_id=pair.pair_id,
                    text=pair.concept,
                    kind="concept",
                )
            )
            card_id += 1
            cards.append(
                FlashCard(
                    card_id=card_id,
                    pair_id=pair.pair_id,
                    text=pair.meaning,
                    kind="meaning",
                )
            )
            card_id += 1
        self.rng.shuffle(cards)
        self.flash_cards = cards

    def get_flash_preview_left(self) -> int:
        if self.flash_preview_until_ms is None:
            return 0
        now = pygame.time.get_ticks()
        return max(0, int((self.flash_preview_until_ms - now) / 1000 + 0.999))

    def select_flash_card(self, index: int) -> None:
        if self.current_screen != ScreenState.FLASH_MATCH:
            return
        if self.flash_preview_until_ms is not None:
            return
        if self.flash_hide_at_ms is not None:
            return
        if index < 0 or index >= len(self.flash_cards):
            return

        card = self.flash_cards[index]
        if card.matched or card.revealed:
            return

        card.revealed = True

        if self.flash_first_pick is None:
            self.flash_first_pick = index
            return

        self.flash_second_pick = index
        first = self.flash_cards[self.flash_first_pick]
        second = self.flash_cards[self.flash_second_pick]

        if first.pair_id == second.pair_id and first.kind != second.kind:
            first.matched = True
            second.matched = True
            delta = self.score.apply_flash_match(True)
            self.flash_message = f"Eşleşti! +{delta}"
            self.flash_message_until_ms = pygame.time.get_ticks() + 700
            self.category_correct[self._flash_pair_category(first.pair_id)] += 1
            self.flash_first_pick = None
            self.flash_second_pick = None
            if self._all_flash_pairs_matched():
                self.finish_round()
        else:
            self.score.apply_flash_match(False)
            self.flash_message = "Yanlış eşleşme: -1"
            self.flash_message_until_ms = pygame.time.get_ticks() + 700
            concept = self._flash_pair_concept(first.pair_id)
            self.wrong_concepts[concept] += 1
            self.category_wrong[self._flash_pair_category(first.pair_id)] += 1
            self.flash_hide_at_ms = pygame.time.get_ticks() + 850

    def _flash_pair_concept(self, pair_id: int) -> str:
        for pair in self.flash_pairs:
            if pair.pair_id == pair_id:
                return pair.concept
        return "Bilinmeyen kavram"

    def _flash_pair_category(self, pair_id: int) -> str:
        for pair in self.flash_pairs:
            if pair.pair_id == pair_id:
                return pair.category
        return "Genel"

    def _all_flash_pairs_matched(self) -> bool:
        return all(card.matched for card in self.flash_cards)

    def get_question_time_left(self) -> int:
        if self.current_mode != GameMode.CLASSIC:
            return 0
        if not self.settings.timer_on:
            return self.settings.question_time_seconds

        elapsed = self._elapsed_question_ms() / 1000
        return max(0, int(self.settings.question_time_seconds - elapsed + 0.999))

    def get_rapid_time_left(self) -> int:
        if self.current_mode != GameMode.RAPID:
            return RAPID_ROUND_SECONDS
        elapsed = self._elapsed_rapid_ms() / 1000
        return max(0, int(RAPID_ROUND_SECONDS - elapsed + 0.999))

    def get_flash_time_left(self) -> int:
        if self.current_mode != GameMode.FLASH or not self.settings.timer_on:
            return FLASH_MATCH_SECONDS
        if self.flash_started_ms == 0:
            return FLASH_MATCH_SECONDS

        elapsed = (pygame.time.get_ticks() - self.flash_started_ms) / 1000
        return max(0, int(FLASH_MATCH_SECONDS - elapsed + 0.999))

    def update(self) -> None:
        now = pygame.time.get_ticks()

        if self.current_screen == ScreenState.GAMEPLAY:
            if self.current_mode == GameMode.CLASSIC:
                if self.settings.timer_on and self.feedback is None:
                    if self._elapsed_question_ms() >= self.settings.question_time_seconds * 1000:
                        self.submit_timeout()
            elif self.current_mode == GameMode.RAPID:
                if self.get_rapid_time_left() <= 0:
                    self.finish_round()
                    return
                if (
                    self.feedback is not None
                    and self.feedback_auto_advance_at is not None
                    and now >= self.feedback_auto_advance_at
                    and self.can_continue_feedback()
                ):
                    self.continue_after_feedback()

        if self.current_screen == ScreenState.FLASH_MATCH:
            if self.flash_preview_until_ms is not None:
                if now >= self.flash_preview_until_ms:
                    self.flash_preview_until_ms = None
                    self.flash_started_ms = now
                    for card in self.flash_cards:
                        if not card.matched:
                            card.revealed = False
                return

            if self.settings.timer_on and self.get_flash_time_left() <= 0:
                self.finish_round()
                return

            if self.flash_hide_at_ms is not None and now >= self.flash_hide_at_ms:
                if self.flash_first_pick is not None and self.flash_second_pick is not None:
                    self.flash_cards[self.flash_first_pick].revealed = False
                    self.flash_cards[self.flash_second_pick].revealed = False
                self.flash_first_pick = None
                self.flash_second_pick = None
                self.flash_hide_at_ms = None

    def finish_round(self) -> None:
        mode_key = self.current_mode.value if self.current_mode else "classic"

        self.progress_data["total_games"] += 1
        self.progress_data["total_correct"] += self.score.correct_count
        self.progress_data["total_wrong"] += self.score.wrong_count

        mode_stats = self.progress_data["modes"][mode_key]
        mode_stats["played"] += 1
        mode_stats["score_total"] += self.score.score
        mode_stats["best_score"] = max(mode_stats["best_score"], self.score.score)

        for category in set(self.category_correct) | set(self.category_wrong):
            existing = self.progress_data["category_stats"].setdefault(
                category,
                {"correct": 0, "wrong": 0},
            )
            existing["correct"] += self.category_correct.get(category, 0)
            existing["wrong"] += self.category_wrong.get(category, 0)

        self.progress_data["last_played"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._save_progress()

        self.current_screen = ScreenState.RESULT
        self.feedback = None
        self.feedback_auto_advance_at = None
        self.feedback_hold_until_ms = 0
        self._resume_rapid_timer()

        used_ids = self._recent_question_ids()
        for qid in used_ids:
            self.recent_ids.append(qid)

    def _recent_question_ids(self) -> list[int]:
        if self.current_mode == GameMode.CLASSIC:
            return [q.id for q in self.round_questions]
        if self.current_mode == GameMode.RAPID:
            # Son turdaki hızlı sorulardan bir kısmını bloklayarak anlık tekrarları azaltır.
            return self.rapid_used_ids[-15:]
        if self.current_mode == GameMode.FLASH:
            return [pair.pair_id for pair in self.flash_pairs]
        return []

    def restart_last_mode(self) -> None:
        if self.last_mode == GameMode.CLASSIC:
            self.start_classic()
        elif self.last_mode == GameMode.RAPID:
            self.start_rapid()
        elif self.last_mode == GameMode.FLASH:
            self.start_flash()
        else:
            self.open_start()

    def top_wrong_concepts(self, limit: int = 5) -> list[tuple[str, int]]:
        return self.wrong_concepts.most_common(limit)

    def category_performance(self) -> list[tuple[str, float, int, int]]:
        rows = []
        for category in set(self.category_correct) | set(self.category_wrong):
            correct = self.category_correct.get(category, 0)
            wrong = self.category_wrong.get(category, 0)
            total = correct + wrong
            if total == 0:
                continue
            ratio = (correct / total) * 100
            rows.append((category, ratio, correct, wrong))
        rows.sort(key=lambda row: row[1], reverse=True)
        return rows

    def get_progress_text(self) -> str:
        if self.current_mode == GameMode.CLASSIC:
            return f"{self.current_index + 1}/{len(self.round_questions)}"
        if self.current_mode == GameMode.RAPID:
            return f"{self.rapid_answered_count} soru"
        if self.current_mode == GameMode.FLASH:
            matched = sum(1 for c in self.flash_cards if c.matched and c.kind == "concept")
            return f"{matched}/8 eşleşme"
        return "-"

    def difficulty_label(self) -> str:
        labels = {"all": "Tümü", "easy": "Kolay", "medium": "Orta", "hard": "Zor"}
        return labels.get(self.settings.difficulty_filter, "Tümü")
