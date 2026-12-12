"""Canonical segmented control import."""
from .selection import SegmentedControl

SegmentedControl.__module__ = "component.segmented_control"
SegmentedButton = SegmentedControl
__all__ = ["SegmentedButton", "SegmentedControl"]
