from __future__ import annotations

from dataclasses import dataclass

import pygame

from game_state import GameMode, GameState
from settings import (
    BASE_HEIGHT,
    BASE_WIDTH,
    COLOR_ACCENT,
    COLOR_ACCENT_ALT,
    COLOR_BG,
    COLOR_BORDER,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_SUCCESS,
    COLOR_TEXT_DARK,
    COLOR_TEXT_LIGHT,
    COLOR_WARNING,
)


class CrispFont:
    def __init__(self, base_font: pygame.font.Font, antialias: bool = False) -> None:
        self._base_font = base_font
        self._antialias = antialias

    def render(
        self,
        text: str,
        antialias: bool,
        color: tuple[int, int, int],
        background: tuple[int, int, int] | None = None,
    ) -> pygame.Surface:
        # Force a crisp text pipeline to avoid fuzzy UI text.
        return self._base_font.render(text, self._antialias, color, background)

    def size(self, text: str) -> tuple[int, int]:
        return self._base_font.size(text)

    def get_height(self) -> int:
        return self._base_font.get_height()

    def __getattr__(self, name: str):
        return getattr(self._base_font, name)


@dataclass
class UIElement:
    action: str
    rect: pygame.Rect
    payload: int | None = None


def _resolve_ui_font_path() -> str | None:
    candidates = [
        "sfprotext",
        "helvetica neue",
        "helvetica",
        "verdana",
        "dejavusans",
        "arial",
    ]
    for name in candidates:
        path = pygame.font.match_font(name)
        if path:
            return path
    return None


def build_fonts() -> dict[str, CrispFont]:
    font_path = _resolve_ui_font_path()
    font_scale = 1.18

    def make(size: int, bold: bool = False) -> CrispFont:
        scaled_size = int(round(size * font_scale))
        if font_path:
            font = pygame.font.Font(font_path, scaled_size)
            font.set_bold(bold)
        else:
            font = pygame.font.SysFont("sans", scaled_size, bold=bold)
        return CrispFont(font, antialias=False)

    return {
        "title": make(72, bold=True),
        "h1": make(48, bold=True),
        "h2": make(34, bold=True),
        "body": make(30, bold=False),
        "small": make(24, bold=False),
        "tiny": make(20, bold=False),
    }


def draw_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    font: pygame.font.Font,
    bg_color: tuple[int, int, int],
    text_color: tuple[int, int, int] = COLOR_TEXT_LIGHT,
    border_color: tuple[int, int, int] = COLOR_BORDER,
) -> None:
    pygame.draw.rect(surface, bg_color, rect, border_radius=16)
    pygame.draw.rect(surface, border_color, rect, width=2, border_radius=16)
    text = font.render(label, True, text_color)
    surface.blit(text, text.get_rect(center=rect.center))


def draw_wrapped_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color: tuple[int, int, int],
    rect: pygame.Rect,
    line_height_extra: int = 6,
) -> None:
    words = text.split(" ")
    lines: list[str] = []
    current = ""

    for word in words:
        trial = word if not current else f"{current} {word}"
        if font.size(trial)[0] <= rect.width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    y = rect.y
    line_height = font.get_height() + line_height_extra
    for line in lines:
        if y + line_height > rect.bottom:
            break
        rendered = font.render(line, True, color)
        surface.blit(rendered, (rect.x, y))
        y += line_height


def draw_header_metrics(
    surface: pygame.Surface,
    fonts: dict[str, pygame.font.Font],
    metrics: list[str],
    y: int = 32,
) -> None:
    x = BASE_WIDTH - 55
    gap = 34
    for metric in reversed(metrics):
        rendered = fonts["body"].render(metric, True, COLOR_TEXT_LIGHT)
        x -= rendered.get_width()
        surface.blit(rendered, (x, y))
        x -= gap


def draw_start_screen(surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    title = fonts["title"].render("Kim, Neyi, Neden Dedi?", True, COLOR_TEXT_LIGHT)
    subtitle = fonts["h2"].render("TYT Tarih Yorum ve Kavram Oyunu", True, (196, 215, 245))
    surface.blit(title, title.get_rect(center=(BASE_WIDTH // 2, 180)))
    surface.blit(subtitle, subtitle.get_rect(center=(BASE_WIDTH // 2, 260)))

    buttons = [
        ("Klasik Test Modu", "start_classic", COLOR_ACCENT),
        ("Hızlı Tur", "start_rapid", COLOR_ACCENT_ALT),
        ("Kart Eşleştirme", "start_flash", (61, 132, 74)),
        ("Nasıl Oynanır?", "how_to_play", (108, 120, 140)),
        ("Ayarlar", "settings", (86, 98, 118)),
    ]

    y = 340
    for label, action, color in buttons:
        rect = pygame.Rect(BASE_WIDTH // 2 - 300, y, 600, 92)
        draw_button(surface, rect, label, fonts["body"], color)
        elements.append(UIElement(action=action, rect=rect))
        y += 118

    info = fonts["small"].render("2018-2025 TYT tarzında özgün yorum soruları", True, (180, 197, 224))
    surface.blit(info, info.get_rect(center=(BASE_WIDTH // 2, 980)))

    return elements


def draw_how_to_play(surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    title = fonts["h1"].render("Nasıl Oynanır?", True, COLOR_TEXT_LIGHT)
    surface.blit(title, (130, 90))

    panel = pygame.Rect(130, 170, 1660, 740)
    pygame.draw.rect(surface, COLOR_CARD, panel, border_radius=18)
    pygame.draw.rect(surface, COLOR_BORDER, panel, width=2, border_radius=18)

    instructions = (
        "1) Her soruda bir kavram, gelişme veya kısa tarihsel ifade görürsün.\n"
        "2) Dört seçenekten TYT yorum mantığına en uygun sonucu/amacı seçersin.\n"
        "3) Doğru +10, yanlış -3, süre dolarsa 0 puan alırsın.\n"
        "4) Art arda 3 doğru cevapta +10 seri bonusu gelir.\n"
        "5) Kart modunda önce çalışma kartlarını görür, sonra eşleştirme turuna geçersin.\n"
        "6) Tur sonunda analiz, yanlış kavramlar ve kategori başarın görüntülenir."
    )

    y = 220
    for line in instructions.split("\n"):
        rendered = fonts["body"].render(line, True, COLOR_TEXT_DARK)
        surface.blit(rendered, (180, y))
        y += 96

    back_rect = pygame.Rect(130, 940, 360, 84)
    draw_button(surface, back_rect, "Ana Menü", fonts["body"], (86, 98, 118))
    elements.append(UIElement(action="menu", rect=back_rect))

    return elements


def draw_settings_screen(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    title = fonts["h1"].render("Ayarlar", True, COLOR_TEXT_LIGHT)
    surface.blit(title, (130, 90))

    panel = pygame.Rect(130, 170, 1660, 740)
    pygame.draw.rect(surface, COLOR_CARD, panel, border_radius=18)
    pygame.draw.rect(surface, COLOR_BORDER, panel, width=2, border_radius=18)

    general_box = pygame.Rect(180, 250, 740, 560)
    mode_box = pygame.Rect(960, 250, 760, 560)
    pygame.draw.rect(surface, (236, 241, 248), general_box, border_radius=16)
    pygame.draw.rect(surface, (236, 241, 248), mode_box, border_radius=16)
    pygame.draw.rect(surface, COLOR_BORDER, general_box, width=2, border_radius=16)
    pygame.draw.rect(surface, COLOR_BORDER, mode_box, width=2, border_radius=16)

    general_title = fonts["h2"].render("Genel Ayarlar", True, COLOR_ACCENT)
    mode_title = fonts["h2"].render("Her Oyun Modu Ayarları", True, COLOR_ACCENT)
    surface.blit(general_title, (210, 275))
    surface.blit(mode_title, (990, 275))

    general_rows = [
        ("Ses", "Açık" if state.settings.sound_on else "Kapalı", "toggle_sound"),
        ("Ekran", "Tam Ekran" if state.settings.fullscreen else "Pencere", "toggle_fullscreen"),
        ("Süre", "Açık" if state.settings.timer_on else "Kapalı", "toggle_timer"),
        ("Zorluk", state.difficulty_label(), "cycle_difficulty"),
    ]

    y = 340
    for left, right, action in general_rows:
        label = fonts["h2"].render(left, True, COLOR_TEXT_DARK)
        surface.blit(label, (220, y + 10))

        rect = pygame.Rect(510, y, 360, 72)
        draw_button(surface, rect, right, fonts["body"], COLOR_ACCENT)
        elements.append(UIElement(action=action, rect=rect))
        y += 102

    klassik_title = fonts["small"].render("Klasik Test Ayarları", True, COLOR_TEXT_DARK)
    surface.blit(klassik_title, (1000, 338))

    y = 380
    q_label = fonts["h2"].render("Klasik Soru Sayısı", True, COLOR_TEXT_DARK)
    surface.blit(q_label, (1000, y + 12))

    minus_rect = pygame.Rect(1460, y, 72, 72)
    plus_rect = pygame.Rect(1640, y, 72, 72)
    value_rect = pygame.Rect(1540, y, 90, 72)

    draw_button(surface, minus_rect, "-", fonts["h2"], (120, 130, 145))
    draw_button(surface, plus_rect, "+", fonts["h2"], (120, 130, 145))
    draw_button(surface, value_rect, str(state.settings.question_count), fonts["body"], (60, 71, 90))

    elements.append(UIElement(action="question_minus", rect=minus_rect))
    elements.append(UIElement(action="question_plus", rect=plus_rect))

    time_row_y = y + 120
    t_label = fonts["h2"].render("Klasik Soru Süresi (sn)", True, COLOR_TEXT_DARK)
    surface.blit(t_label, (1000, time_row_y + 12))

    t_minus_rect = pygame.Rect(1460, time_row_y, 72, 72)
    t_plus_rect = pygame.Rect(1640, time_row_y, 72, 72)
    t_value_rect = pygame.Rect(1540, time_row_y, 90, 72)

    draw_button(surface, t_minus_rect, "-", fonts["h2"], (120, 130, 145))
    draw_button(surface, t_plus_rect, "+", fonts["h2"], (120, 130, 145))
    draw_button(surface, t_value_rect, str(state.settings.question_time_seconds), fonts["body"], (60, 71, 90))

    elements.append(UIElement(action="question_time_minus", rect=t_minus_rect))
    elements.append(UIElement(action="question_time_plus", rect=t_plus_rect))

    rapid_info = fonts["small"].render("Hızlı Tur", True, COLOR_TEXT_DARK)
    rapid_info_2 = fonts["tiny"].render("Tur süresi: 60 sn (sabit)", True, (75, 86, 103))
    flash_info = fonts["small"].render("Kart Eşleştirme", True, COLOR_TEXT_DARK)
    flash_info_2 = fonts["tiny"].render("Ön izleme: 60 sn | Eşleştirme: 120 sn", True, (75, 86, 103))
    surface.blit(rapid_info, (1000, 670))
    surface.blit(rapid_info_2, (1000, 712))
    surface.blit(flash_info, (1000, 760))
    surface.blit(flash_info_2, (1000, 802))

    back_rect = pygame.Rect(130, 940, 360, 84)
    draw_button(surface, back_rect, "Ana Menü", fonts["body"], (86, 98, 118))
    elements.append(UIElement(action="menu", rect=back_rect))

    return elements


def draw_gameplay_screen(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    pygame.draw.rect(surface, (26, 40, 61), pygame.Rect(0, 0, BASE_WIDTH, 120))
    mode_title = {
        GameMode.CLASSIC: "Klasik Test Modu",
        GameMode.RAPID: "Hızlı Tur",
        GameMode.FLASH: "Kart Eşleştirme",
    }.get(state.current_mode, "")

    title = fonts["h2"].render(mode_title, True, COLOR_TEXT_LIGHT)

    if state.current_mode == GameMode.CLASSIC:
        timer = state.get_question_time_left() if state.settings.timer_on else "-"
    elif state.current_mode == GameMode.RAPID:
        timer = state.get_rapid_time_left()
    else:
        timer = "-"

    surface.blit(title, (70, 32))
    draw_header_metrics(
        surface,
        fonts,
        [f"Puan: {state.score.score}", f"Süre: {timer}", f"İlerleme: {state.get_progress_text()}"],
    )

    if state.current_question is None:
        return elements

    card = pygame.Rect(160, 170, 1600, 250)
    pygame.draw.rect(surface, COLOR_CARD, card, border_radius=20)
    pygame.draw.rect(surface, COLOR_BORDER, card, width=2, border_radius=20)

    concept_label = fonts["small"].render("Kavram / Soru Kökü", True, COLOR_ACCENT)
    surface.blit(concept_label, (210, 214))
    draw_wrapped_text(
        surface,
        state.current_question.concept_or_stem,
        fonts["h2"],
        COLOR_TEXT_DARK,
        pygame.Rect(210, 260, 1500, 120),
        line_height_extra=10,
    )

    option_positions = [
        pygame.Rect(160, 470, 760, 165),
        pygame.Rect(1000, 470, 760, 165),
        pygame.Rect(160, 675, 760, 165),
        pygame.Rect(1000, 675, 760, 165),
    ]

    for idx, rect in enumerate(option_positions):
        prefix = chr(ord("A") + idx)
        option_text = f"{prefix}) {state.current_options[idx]}"
        is_disabled = state.feedback is not None
        base_color = (57, 83, 120) if not is_disabled else (99, 110, 126)

        pygame.draw.rect(surface, base_color, rect, border_radius=16)
        pygame.draw.rect(surface, COLOR_BORDER, rect, width=2, border_radius=16)
        draw_wrapped_text(
            surface,
            option_text,
            fonts["small"],
            COLOR_TEXT_LIGHT,
            pygame.Rect(rect.x + 20, rect.y + 18, rect.width - 30, rect.height - 24),
        )

        if not is_disabled:
            elements.append(UIElement(action="answer", rect=rect, payload=idx))

    menu_rect = pygame.Rect(1600, 955, 160, 80)
    draw_button(surface, menu_rect, "Menü", fonts["small"], (86, 98, 118))
    elements.append(UIElement(action="menu", rect=menu_rect))

    if state.feedback:
        elements.extend(draw_feedback_overlay(state, surface, fonts))

    return elements


def draw_feedback_overlay(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []

    overlay = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    surface.blit(overlay, (0, 0))

    panel = pygame.Rect(310, 170, 1300, 740)
    pygame.draw.rect(surface, (249, 252, 255), panel, border_radius=22)
    pygame.draw.rect(surface, COLOR_BORDER, panel, width=2, border_radius=22)

    feedback = state.feedback
    if feedback is None:
        return elements

    if feedback.timed_out:
        title_text = "Süre Doldu"
        title_color = COLOR_WARNING
    elif feedback.is_correct:
        title_text = "Doğru Cevap"
        title_color = COLOR_SUCCESS
    else:
        title_text = "Yanlış Cevap"
        title_color = COLOR_DANGER

    title = fonts["h1"].render(title_text, True, title_color)
    surface.blit(title, (390, 220))

    delta_prefix = "+" if feedback.points_delta > 0 else ""
    delta = fonts["h2"].render(f"Puan: {delta_prefix}{feedback.points_delta}", True, COLOR_TEXT_DARK)
    surface.blit(delta, (1260, 232))

    selected = fonts["small"].render(f"Seçimin: {feedback.selected_text}", True, COLOR_TEXT_DARK)
    correct = fonts["small"].render(f"Doğru Yorum: {feedback.correct_text}", True, COLOR_SUCCESS)
    surface.blit(selected, (390, 330))
    surface.blit(correct, (390, 385))

    draw_wrapped_text(
        surface,
        f"Soru Analizi: {feedback.explanation}",
        fonts["body"],
        COLOR_TEXT_DARK,
        pygame.Rect(390, 470, 1140, 170),
    )

    pretty_tags = ", ".join(tag.replace("_", " ") for tag in feedback.tags[:4])
    draw_wrapped_text(
        surface,
        f"Kategori: {feedback.category}  |  Etiketler: {pretty_tags}",
        fonts["tiny"],
        (65, 74, 90),
        pygame.Rect(390, 680, 1140, 70),
        line_height_extra=4,
    )

    remaining = state.feedback_seconds_left()
    if state.current_mode == GameMode.CLASSIC:
        if state.can_continue_feedback():
            btn_rect = pygame.Rect(1140, 770, 390, 92)
            draw_button(surface, btn_rect, "Devam", fonts["body"], COLOR_ACCENT)
            elements.append(UIElement(action="continue", rect=btn_rect))
        else:
            hint = fonts["small"].render(f"Devam butonu {remaining} sn sonra açılır", True, (82, 95, 118))
            surface.blit(hint, (980, 800))
    else:
        hint = fonts["small"].render(f"Otomatik devam: {remaining} sn", True, (82, 95, 118))
        surface.blit(hint, (1140, 800))

    return elements


def draw_flash_study_screen(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    title = fonts["h1"].render("Kart Çalışma Turu", True, COLOR_TEXT_LIGHT)
    subtitle = fonts["body"].render("Kavramları 20-30 saniyede gözden geçir, sonra eşleştirmeye geç.", True, (193, 211, 235))
    surface.blit(title, (130, 90))
    surface.blit(subtitle, (130, 160))

    panel = pygame.Rect(130, 230, 1660, 640)
    pygame.draw.rect(surface, COLOR_CARD, panel, border_radius=20)
    pygame.draw.rect(surface, COLOR_BORDER, panel, width=2, border_radius=20)

    row_y = 280
    for idx, pair in enumerate(state.flash_pairs, start=1):
        left = f"{idx}. {pair.concept}"
        right = pair.meaning
        draw_wrapped_text(surface, left, fonts["small"], COLOR_TEXT_DARK, pygame.Rect(180, row_y, 700, 60), line_height_extra=4)
        draw_wrapped_text(surface, right, fonts["small"], (31, 74, 130), pygame.Rect(930, row_y, 740, 60), line_height_extra=4)
        row_y += 70

    start_rect = pygame.Rect(1300, 920, 490, 90)
    menu_rect = pygame.Rect(130, 920, 360, 90)
    draw_button(surface, menu_rect, "Ana Menü", fonts["body"], (86, 98, 118))
    draw_button(surface, start_rect, "Eşleştirmeye Geç", fonts["body"], COLOR_ACCENT_ALT)

    elements.append(UIElement(action="menu", rect=menu_rect))
    elements.append(UIElement(action="start_flash_match", rect=start_rect))

    return elements


def draw_flash_match_screen(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    title = fonts["h2"].render("Kart Eşleştirme Modu", True, COLOR_TEXT_LIGHT)
    preview_left = state.get_flash_preview_left()
    if preview_left > 0:
        timer_label = f"Ön İzleme: {preview_left}"
    else:
        timer_value = state.get_flash_time_left() if state.settings.timer_on else "-"
        timer_label = f"Süre: {timer_value}"

    pygame.draw.rect(surface, (26, 40, 61), pygame.Rect(0, 0, BASE_WIDTH, 120))
    surface.blit(title, (70, 34))
    draw_header_metrics(
        surface,
        fonts,
        [f"Puan: {state.score.score}", timer_label, f"İlerleme: {state.get_progress_text()}"],
    )

    grid_left = 155
    grid_top = 150
    card_w = 380
    card_h = 175
    gap_x = 36
    gap_y = 18

    for idx, card in enumerate(state.flash_cards):
        row = idx // 4
        col = idx % 4
        x = grid_left + col * (card_w + gap_x)
        y = grid_top + row * (card_h + gap_y)
        rect = pygame.Rect(x, y, card_w, card_h)

        if card.matched:
            color = (49, 148, 88)
        elif card.revealed:
            color = (74, 111, 161)
        else:
            color = (66, 77, 96)

        pygame.draw.rect(surface, color, rect, border_radius=16)
        pygame.draw.rect(surface, COLOR_BORDER, rect, width=2, border_radius=16)

        text = card.text if (card.revealed or card.matched) else "?"
        draw_wrapped_text(
            surface,
            text,
            fonts["tiny"],
            COLOR_TEXT_LIGHT,
            pygame.Rect(x + 16, y + 16, card_w - 24, card_h - 24),
            line_height_extra=4,
        )

        if not card.matched and not card.revealed:
            elements.append(UIElement(action="flash_pick", rect=rect, payload=idx))

    if state.flash_message and pygame.time.get_ticks() <= state.flash_message_until_ms:
        message = fonts["body"].render(state.flash_message, True, COLOR_TEXT_LIGHT)
        surface.blit(message, (170, 975))
    elif preview_left > 0:
        helper = fonts["small"].render("Kartlar açık: kavram-anlam eşlerini ezberle.", True, (198, 213, 235))
        surface.blit(helper, (170, 975))

    menu_rect = pygame.Rect(1580, 940, 200, 90)
    draw_button(surface, menu_rect, "Menü", fonts["small"], (86, 98, 118))
    elements.append(UIElement(action="menu", rect=menu_rect))

    return elements


def draw_result_screen(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    elements: list[UIElement] = []
    surface.fill(COLOR_BG)

    title = fonts["h1"].render("Tur Sonucu", True, COLOR_TEXT_LIGHT)
    surface.blit(title, (130, 90))

    panel = pygame.Rect(130, 170, 1660, 760)
    pygame.draw.rect(surface, COLOR_CARD, panel, border_radius=20)
    pygame.draw.rect(surface, COLOR_BORDER, panel, width=2, border_radius=20)

    summary = [
        f"Toplam Puan: {state.score.score}",
        f"Doğru Sayısı: {state.score.correct_count}",
        f"Yanlış Sayısı: {state.score.wrong_count}",
        f"Süre Aşımı: {state.score.timeout_count}",
        f"Seri Bonusu: {state.score.streak_bonus_hits}",
    ]

    y = 230
    for line in summary:
        rendered = fonts["h2"].render(line, True, COLOR_TEXT_DARK)
        surface.blit(rendered, (190, y))
        y += 72

    wrong_title = fonts["body"].render("En çok yanlış yapılan kavramlar:", True, COLOR_DANGER)
    surface.blit(wrong_title, (930, 240))

    wrong_items = state.top_wrong_concepts(5)
    if not wrong_items:
        none_text = fonts["small"].render("Bu turda yanlış yapılan kavram yok.", True, COLOR_TEXT_DARK)
        surface.blit(none_text, (930, 290))
    else:
        yy = 290
        for concept, count in wrong_items:
            line = f"- {concept} ({count})"
            draw_wrapped_text(surface, line, fonts["small"], COLOR_TEXT_DARK, pygame.Rect(930, yy, 780, 52), line_height_extra=3)
            yy += 58

    perf_title = fonts["body"].render("Kategori performansı:", True, COLOR_ACCENT)
    surface.blit(perf_title, (930, 620))

    yy = 670
    for category, ratio, correct, wrong in state.category_performance()[:4]:
        row = f"{category}: %{ratio:.0f} (D:{correct} / Y:{wrong})"
        draw_wrapped_text(surface, row, fonts["small"], COLOR_TEXT_DARK, pygame.Rect(930, yy, 780, 48), line_height_extra=2)
        yy += 52

    restart_rect = pygame.Rect(1240, 950, 550, 90)
    menu_rect = pygame.Rect(130, 950, 360, 90)
    draw_button(surface, menu_rect, "Ana Menü", fonts["body"], (86, 98, 118))
    draw_button(surface, restart_rect, "Aynı Modu Yeniden Başlat", fonts["body"], COLOR_ACCENT)

    elements.append(UIElement(action="menu", rect=menu_rect))
    elements.append(UIElement(action="restart", rect=restart_rect))

    return elements
