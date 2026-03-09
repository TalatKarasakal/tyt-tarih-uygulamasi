from dataclasses import dataclass

BASE_WIDTH = 1920
BASE_HEIGHT = 1080
FPS = 60

CLASSIC_DEFAULT_QUESTION_COUNT = 10
CLASSIC_MIN_QUESTION_COUNT = 5
CLASSIC_MAX_QUESTION_COUNT = 20
CLASSIC_DEFAULT_QUESTION_TIME = 10
CLASSIC_MIN_QUESTION_TIME = 5
CLASSIC_MAX_QUESTION_TIME = 30
RAPID_ROUND_SECONDS = 60
FLASH_MATCH_SECONDS = 120
FLASH_PREVIEW_SECONDS = 60
FEEDBACK_READ_SECONDS = 3

DIFFICULTY_OPTIONS = ("all", "easy", "medium", "hard")

COLOR_BG = (18, 28, 42)
COLOR_CARD = (245, 248, 252)
COLOR_ACCENT = (24, 116, 205)
COLOR_ACCENT_ALT = (17, 153, 142)
COLOR_TEXT_DARK = (20, 25, 34)
COLOR_TEXT_LIGHT = (240, 245, 255)
COLOR_SUCCESS = (33, 160, 76)
COLOR_DANGER = (198, 51, 73)
COLOR_WARNING = (211, 142, 0)
COLOR_BORDER = (208, 216, 228)


@dataclass
class GameSettings:
    sound_on: bool = True
    fullscreen: bool = False
    timer_on: bool = True
    difficulty_filter: str = "all"
    question_count: int = CLASSIC_DEFAULT_QUESTION_COUNT
    question_time_seconds: int = CLASSIC_DEFAULT_QUESTION_TIME

    def cycle_difficulty(self) -> None:
        idx = DIFFICULTY_OPTIONS.index(self.difficulty_filter)
        self.difficulty_filter = DIFFICULTY_OPTIONS[(idx + 1) % len(DIFFICULTY_OPTIONS)]

    def adjust_question_count(self, delta: int) -> None:
        self.question_count = max(
            CLASSIC_MIN_QUESTION_COUNT,
            min(CLASSIC_MAX_QUESTION_COUNT, self.question_count + delta),
        )

    def adjust_question_time(self, delta: int) -> None:
        self.question_time_seconds = max(
            CLASSIC_MIN_QUESTION_TIME,
            min(CLASSIC_MAX_QUESTION_TIME, self.question_time_seconds + delta),
        )
