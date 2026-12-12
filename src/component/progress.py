"""Progress and loading presentation components."""
from .data_display import DownloadProgress, ProgressBar, StepProgress, UploadProgress
from .extended import CircularProgressIndicator
from .motion import Shimmer
from .patterns import ProgressSteps, Skeleton
from ._catalog import component_type

LinearProgressIndicator = ProgressBar
ProgressRing = CircularProgressIndicator
SegmentedProgressBar = component_type("SegmentedProgressBar", "progress")
LoadingIndicator = CircularProgressIndicator
Spinner = CircularProgressIndicator

__all__ = ["CircularProgressIndicator", "DownloadProgress", "LinearProgressIndicator", "LoadingIndicator", "ProgressBar", "ProgressRing", "ProgressSteps", "SegmentedProgressBar", "Skeleton", "Spinner", "StepProgress", "UploadProgress"]
