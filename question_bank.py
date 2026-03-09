import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

DATA_PATH = Path(__file__).resolve().parent / "data" / "questions.json"


@dataclass(frozen=True)
class Question:
    id: int
    category: str
    concept_or_stem: str
    correct_answer: str
    wrong_answers: list[str]
    short_explanation: str
    difficulty: str
    tags: list[str]

    @classmethod
    def from_dict(cls, raw: dict) -> "Question":
        required = {
            "id",
            "category",
            "concept_or_stem",
            "correct_answer",
            "wrong_answers",
            "short_explanation",
            "difficulty",
            "tags",
        }
        missing = required - raw.keys()
        if missing:
            raise ValueError(f"Eksik alanlar: {sorted(missing)}")

        wrong_answers = raw["wrong_answers"]
        if not isinstance(wrong_answers, list) or len(wrong_answers) != 3:
            raise ValueError("wrong_answers tam olarak 3 seçenek olmalıdır.")

        difficulty = str(raw["difficulty"]).lower()
        if difficulty not in {"easy", "medium", "hard"}:
            raise ValueError("difficulty sadece easy/medium/hard olabilir.")

        tags = raw["tags"]
        if not isinstance(tags, list) or not tags:
            raise ValueError("tags alanı boş olamaz.")

        return cls(
            id=int(raw["id"]),
            category=str(raw["category"]),
            concept_or_stem=str(raw["concept_or_stem"]),
            correct_answer=str(raw["correct_answer"]),
            wrong_answers=[str(x) for x in wrong_answers],
            short_explanation=str(raw["short_explanation"]),
            difficulty=difficulty,
            tags=[str(x) for x in tags],
        )


FALLBACK_QUESTIONS = [
    Question(
        id=1,
        category="Osmanlı Devleti",
        concept_or_stem="İskan Politikası",
        correct_answer="Fethedilen bölgelerde kalıcılığı artırma",
        wrong_answers=[
            "Merkezî otoriteyi zayıflatma",
            "Kapitülasyonları genişletme",
            "Sadece deniz ticaretini artırma",
        ],
        short_explanation=(
            "İskan politikası, Türk nüfusunu yeni bölgelere yerleştirerek "
            "siyasi ve kültürel kalıcılığı güçlendirmeyi hedefler."
        ),
        difficulty="easy",
        tags=["osmanli", "iskan", "yorum"],
    ),
    Question(
        id=2,
        category="Milli Mücadele",
        concept_or_stem="Mondros Ateşkes Antlaşması'nın 7. maddesi",
        correct_answer="İşgallere hukuki gerekçe oluşturma",
        wrong_answers=[
            "Osmanlı ordusunu güçlendirme",
            "Kapitülasyonları kaldırma",
            "Azınlık isyanlarını kesin bitirme",
        ],
        short_explanation=(
            "7. madde, İtilaf Devletlerine güvenlik gerekçesiyle stratejik noktaları "
            "işgal etme imkanı tanıdığı için işgallerin önünü açmıştır."
        ),
        difficulty="easy",
        tags=["mondros", "isgal", "yorum"],
    ),
]


@dataclass(frozen=True)
class FlashPair:
    pair_id: int
    concept: str
    meaning: str
    category: str
    tags: list[str]


def load_questions(json_path: Optional[Path] = None) -> list[Question]:
    path = json_path or DATA_PATH
    if not path.exists():
        return FALLBACK_QUESTIONS.copy()

    with path.open("r", encoding="utf-8") as handle:
        raw_data = json.load(handle)

    if not isinstance(raw_data, list):
        raise ValueError("Soru bankası JSON listesi bekleniyor.")

    questions: list[Question] = []
    seen_ids: set[int] = set()
    for raw in raw_data:
        question = Question.from_dict(raw)
        if question.id in seen_ids:
            raise ValueError(f"Tekrarlanan id: {question.id}")
        seen_ids.add(question.id)
        questions.append(question)

    return questions


def shuffle_options(question: Question, rng: Optional[random.Random] = None) -> tuple[list[str], int]:
    chooser = rng or random
    options = [question.correct_answer, *question.wrong_answers]
    chooser.shuffle(options)
    return options, options.index(question.correct_answer)


def _apply_filters(
    questions: Iterable[Question],
    difficulty_filter: str,
    category_filter: Optional[Iterable[str]],
) -> list[Question]:
    pool = list(questions)

    if difficulty_filter != "all":
        pool = [q for q in pool if q.difficulty == difficulty_filter]

    if category_filter:
        categories = {c.strip().lower() for c in category_filter}
        pool = [q for q in pool if q.category.lower() in categories]

    return pool


def prepare_round_questions(
    questions: list[Question],
    mode: str,
    count: int,
    difficulty_filter: str = "all",
    recent_ids: Optional[Iterable[int]] = None,
    category_filter: Optional[Iterable[str]] = None,
    rng: Optional[random.Random] = None,
) -> list[Question]:
    chooser = rng or random
    pool = _apply_filters(questions, difficulty_filter, category_filter)
    if not pool:
        return []

    blocked = set(recent_ids or [])
    prioritized = [q for q in pool if q.id not in blocked]
    chooser.shuffle(prioritized)

    if len(prioritized) < count:
        fallback = [q for q in pool if q.id in blocked]
        chooser.shuffle(fallback)
        prioritized.extend(fallback)

    if mode == "rapid":
        return prioritized

    return prioritized[: min(count, len(prioritized))]


def build_flash_pairs(
    questions: list[Question],
    difficulty_filter: str = "all",
    count: int = 8,
    recent_ids: Optional[Iterable[int]] = None,
    rng: Optional[random.Random] = None,
) -> list[FlashPair]:
    selected = prepare_round_questions(
        questions,
        mode="flash",
        count=count,
        difficulty_filter=difficulty_filter,
        recent_ids=recent_ids,
        rng=rng,
    )
    return [
        FlashPair(
            pair_id=q.id,
            concept=q.concept_or_stem,
            meaning=q.correct_answer,
            category=q.category,
            tags=q.tags,
        )
        for q in selected
    ]


def validate_distribution(questions: list[Question]) -> dict[str, int]:
    return {
        "total": len(questions),
        "easy": sum(1 for q in questions if q.difficulty == "easy"),
        "medium": sum(1 for q in questions if q.difficulty == "medium"),
        "hard": sum(1 for q in questions if q.difficulty == "hard"),
    }
