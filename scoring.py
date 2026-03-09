from dataclasses import dataclass

CORRECT_POINTS = 10
WRONG_POINTS = -3
TIMEOUT_POINTS = 0
STREAK_BONUS_THRESHOLD = 3
STREAK_BONUS_POINTS = 10

FLASH_MATCH_CORRECT_POINTS = 5
FLASH_MATCH_WRONG_POINTS = -1


@dataclass
class ScoreManager:
    score: int = 0
    correct_count: int = 0
    wrong_count: int = 0
    timeout_count: int = 0
    streak: int = 0
    streak_bonus_hits: int = 0
    flash_matches: int = 0
    flash_wrong_attempts: int = 0

    def apply_answer(self, is_correct: bool) -> int:
        if is_correct:
            self.correct_count += 1
            self.streak += 1
            delta = CORRECT_POINTS
            if self.streak % STREAK_BONUS_THRESHOLD == 0:
                delta += STREAK_BONUS_POINTS
                self.streak_bonus_hits += 1
            self.score += delta
            return delta

        self.wrong_count += 1
        self.streak = 0
        self.score += WRONG_POINTS
        return WRONG_POINTS

    def apply_timeout(self) -> int:
        self.timeout_count += 1
        self.streak = 0
        self.score += TIMEOUT_POINTS
        return TIMEOUT_POINTS

    def apply_flash_match(self, is_correct: bool) -> int:
        if is_correct:
            self.flash_matches += 1
            self.correct_count += 1
            self.score += FLASH_MATCH_CORRECT_POINTS
            return FLASH_MATCH_CORRECT_POINTS

        self.flash_wrong_attempts += 1
        self.wrong_count += 1
        self.score += FLASH_MATCH_WRONG_POINTS
        return FLASH_MATCH_WRONG_POINTS

    def reset(self) -> None:
        self.score = 0
        self.correct_count = 0
        self.wrong_count = 0
        self.timeout_count = 0
        self.streak = 0
        self.streak_bonus_hits = 0
        self.flash_matches = 0
        self.flash_wrong_attempts = 0
