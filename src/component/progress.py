"""Progress and loading presentation components."""
from .data_display import ProgressBar
from .extended import CircularProgressIndicator
from .patterns import ProgressSteps, Skeleton
from ._catalog import component_type
from .extended import StepProgress

LinearProgressIndicator = ProgressBar
ProgressRing = CircularProgressIndicator
SegmentedProgressBar = component_type("SegmentedProgressBar", "progress")
LoadingIndicator = component_type("LoadingIndicator", "progress")
Spinner = component_type("Spinner", "progress")
DownloadProgress = component_type("DownloadProgress", "status")
UploadProgress = component_type("UploadProgress", "status")

__all__ = ["CircularProgressIndicator", "DownloadProgress", "LinearProgressIndicator", "LoadingIndicator", "ProgressBar", "ProgressRing", "ProgressSteps", "SegmentedProgressBar", "Skeleton", "Spinner", "StepProgress", "UploadProgress"]
