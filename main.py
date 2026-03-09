from __future__ import annotations

from pathlib import Path

import pygame

from game_state import GameState, ScreenState
from question_bank import load_questions, validate_distribution
from settings import BASE_HEIGHT, BASE_WIDTH, COLOR_BG, FPS, GameSettings
from ui import (
    UIElement,
    build_fonts,
    draw_flash_match_screen,
    draw_flash_study_screen,
    draw_gameplay_screen,
    draw_how_to_play,
    draw_result_screen,
    draw_settings_screen,
    draw_start_screen,
)


def create_window(settings: GameSettings, requested_size: tuple[int, int] | None = None) -> pygame.Surface:
    if settings.fullscreen:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

    if requested_size is None:
        info = pygame.display.Info()
        max_w = max(1200, info.current_w - 80)
        max_h = max(680, info.current_h - 120)
        req_w = min(BASE_WIDTH, max_w)
        req_h = min(BASE_HEIGHT, max_h)
    else:
        req_w, req_h = requested_size
        req_w = max(960, req_w)
        req_h = max(540, req_h)

    target_ratio = BASE_WIDTH / BASE_HEIGHT
    if req_w / req_h > target_ratio:
        width = int(req_h * target_ratio)
        height = req_h
    else:
        width = req_w
        height = int(req_w / target_ratio)

    return pygame.display.set_mode((width, height), pygame.RESIZABLE)


def compute_viewport(window: pygame.Surface) -> pygame.Rect:
    win_w, win_h = window.get_size()
    target_ratio = BASE_WIDTH / BASE_HEIGHT
    window_ratio = win_w / win_h if win_h else target_ratio

    if window_ratio > target_ratio:
        view_h = win_h
        view_w = int(view_h * target_ratio)
    else:
        view_w = win_w
        view_h = int(view_w / target_ratio)

    x = (win_w - view_w) // 2
    y = (win_h - view_h) // 2
    return pygame.Rect(x, y, view_w, view_h)


def to_logical_pos(window: pygame.Surface, x: int, y: int) -> tuple[int, int] | None:
    viewport = compute_viewport(window)
    if not viewport.collidepoint(x, y):
        return None

    logical_x = int((x - viewport.x) * BASE_WIDTH / viewport.width)
    logical_y = int((y - viewport.y) * BASE_HEIGHT / viewport.height)
    return logical_x, logical_y


def dispatch_action(action: UIElement, state: GameState) -> bool:
    if action.action == "start_classic":
        state.start_classic()
    elif action.action == "start_rapid":
        state.start_rapid()
    elif action.action == "start_flash":
        state.start_flash()
    elif action.action == "how_to_play":
        state.open_how_to_play()
    elif action.action == "settings":
        state.open_settings()
    elif action.action == "menu":
        state.open_start()
    elif action.action == "toggle_sound":
        state.settings.sound_on = not state.settings.sound_on
    elif action.action == "toggle_fullscreen":
        state.settings.fullscreen = not state.settings.fullscreen
        return True
    elif action.action == "toggle_timer":
        state.settings.timer_on = not state.settings.timer_on
    elif action.action == "cycle_difficulty":
        state.settings.cycle_difficulty()
    elif action.action == "question_minus":
        state.settings.adjust_question_count(-1)
    elif action.action == "question_plus":
        state.settings.adjust_question_count(1)
    elif action.action == "question_time_minus":
        state.settings.adjust_question_time(-1)
    elif action.action == "question_time_plus":
        state.settings.adjust_question_time(1)
    elif action.action == "answer" and action.payload is not None:
        state.submit_answer(action.payload)
    elif action.action == "continue":
        state.continue_after_feedback()
    elif action.action == "restart":
        state.restart_last_mode()
    elif action.action == "start_flash_match":
        state.start_flash_match()
    elif action.action == "flash_pick" and action.payload is not None:
        state.select_flash_card(action.payload)

    return False


def draw_scene(state: GameState, surface: pygame.Surface, fonts: dict[str, pygame.font.Font]) -> list[UIElement]:
    if state.current_screen == ScreenState.START:
        return draw_start_screen(surface, fonts)
    if state.current_screen == ScreenState.HOW_TO_PLAY:
        return draw_how_to_play(surface, fonts)
    if state.current_screen == ScreenState.SETTINGS:
        return draw_settings_screen(state, surface, fonts)
    if state.current_screen == ScreenState.GAMEPLAY:
        return draw_gameplay_screen(state, surface, fonts)
    if state.current_screen == ScreenState.FLASH_STUDY:
        return draw_flash_study_screen(state, surface, fonts)
    if state.current_screen == ScreenState.FLASH_MATCH:
        return draw_flash_match_screen(state, surface, fonts)
    if state.current_screen == ScreenState.RESULT:
        return draw_result_screen(state, surface, fonts)
    return []


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Kim, Neyi, Neden Dedi?")

    icon_path = Path(__file__).resolve().parent / "assets" / "icon.png"
    if icon_path.exists():
        try:
            icon = pygame.image.load(str(icon_path))
            pygame.display.set_icon(icon)
        except pygame.error:
            pass

    settings = GameSettings()
    window = create_window(settings)
    logical_surface = pygame.Surface((BASE_WIDTH, BASE_HEIGHT))
    fonts = build_fonts()

    questions = load_questions()
    distribution = validate_distribution(questions)
    print(
        "Soru bankası:",
        distribution,
    )

    state = GameState(
        settings=settings,
        questions=questions,
        progress_path=Path(__file__).resolve().parent / "progress.json",
    )

    clock = pygame.time.Clock()
    active_elements: list[UIElement] = []
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state.current_screen == ScreenState.START:
                        running = False
                    else:
                        state.open_start()
            elif event.type == pygame.VIDEORESIZE and not settings.fullscreen:
                window = create_window(settings, (event.w, event.h))
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                logical_pos = to_logical_pos(window, event.pos[0], event.pos[1])
                if logical_pos is None:
                    continue
                for element in reversed(active_elements):
                    if element.rect.collidepoint(logical_pos):
                        should_rebuild_window = dispatch_action(element, state)
                        if should_rebuild_window:
                            window = create_window(settings)
                        break

        state.update()
        active_elements = draw_scene(state, logical_surface, fonts)

        viewport = compute_viewport(window)
        window.fill(COLOR_BG)
        if viewport.size == (BASE_WIDTH, BASE_HEIGHT):
            window.blit(logical_surface, (0, 0))
        else:
            scaled = pygame.transform.scale(logical_surface, viewport.size)
            window.blit(scaled, viewport.topleft)
        pygame.display.flip()

        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
