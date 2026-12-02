"""Shared interaction states for QuickTray."""

from dataclasses import dataclass
from enum import Enum

from ui.design import Timing, palette


class Interaction(Enum):
    RESTING = "resting"
    HOVERED = "hovered"
    PRESSED = "pressed"
    DRAGGING = "dragging"
    DISABLED = "disabled"


@dataclass(frozen=True)
class VisualState:
    interaction: Interaction
    background: str
    foreground: str
    duration: int
    selected: bool
    focused: bool


def resolve_interaction(
    *,
    enabled=True,
    hovered=False,
    pressed=False,
    dragging=False,
):
    if not enabled:
        return Interaction.DISABLED
    if dragging:
        return Interaction.DRAGGING
    if pressed:
        return Interaction.PRESSED
    if hovered:
        return Interaction.HOVERED
    return Interaction.RESTING


def visual_state(
    dark,
    *,
    enabled=True,
    hovered=False,
    pressed=False,
    dragging=False,
    selected=False,
    focused=False,
):
    colors = palette(dark)

    state = resolve_interaction(
        enabled=enabled,
        hovered=hovered,
        pressed=pressed,
        dragging=dragging,
    )

    background = colors.selected if selected else colors.card
    foreground = colors.foreground
    duration = Timing.RELEASE

    if state == Interaction.DISABLED:
        foreground = colors.muted
        duration = Timing.INSTANT

    elif state == Interaction.DRAGGING:
        background = colors.selected
        duration = Timing.HOVER

    elif state == Interaction.PRESSED:
        background = colors.selected
        duration = Timing.PRESS

    elif state == Interaction.HOVERED:
        background = colors.selected if selected else colors.hover
        duration = Timing.HOVER

    return VisualState(
        interaction=state,
        background=background,
        foreground=foreground,
        duration=duration,
        selected=bool(selected),
        focused=bool(focused and enabled),
    )
