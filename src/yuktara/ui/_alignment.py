"""Compose layout positions and spacing for public containers."""
from __future__ import annotations

from dataclasses import dataclass

from core.units import DpValue, require_dp
from layout import Alignment as Axis, MainAxisAlignment


class Alignment:
    Start = Top = TopStart = Axis.START
    CenterHorizontally = CenterVertically = Center = Axis.CENTER
    End = Bottom = BottomEnd = Axis.END
    TopCenter = Axis.TOP_CENTER
    TopEnd = Axis.TOP_END
    CenterStart = Axis.CENTER_START
    CenterEnd = Axis.CENTER_END
    BottomStart = Axis.BOTTOM_START
    BottomCenter = Axis.BOTTOM_CENTER
    Stretch = Axis.STRETCH
    Baseline = Axis.BASELINE


@dataclass(frozen=True, slots=True)
class SpacedArrangement:
    spacing: float
    alignment: MainAxisAlignment


class Arrangement:
    Start = Top = MainAxisAlignment.START
    Center = MainAxisAlignment.CENTER
    End = Bottom = MainAxisAlignment.END
    SpaceBetween = MainAxisAlignment.SPACE_BETWEEN
    SpaceAround = MainAxisAlignment.SPACE_AROUND
    SpaceEvenly = MainAxisAlignment.SPACE_EVENLY

    @staticmethod
    def spacedBy(space: DpValue, alignment: Axis | MainAxisAlignment = Axis.START) -> SpacedArrangement:
        if alignment not in (Axis.START, Axis.CENTER, Axis.END):
            raise ValueError("spacedBy requires Start, Center or End alignment")
        return SpacedArrangement(require_dp(space, "space"), MainAxisAlignment(alignment))
