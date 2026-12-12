"""Motion components that expose stable, theme-aware transition surfaces."""
from ._catalog import component_type

AnimatedVisibility = component_type("AnimatedVisibility", "surface")
AnimatedContent = component_type("AnimatedContent", "surface")
AnimatedContainer = component_type("AnimatedContainer", "surface")
Crossfade = component_type("Crossfade", "surface")
ExpandTransition = component_type("ExpandTransition", "surface")
FadeTransition = component_type("FadeTransition", "surface")
SlideTransition = component_type("SlideTransition", "surface")
ScaleTransition = component_type("ScaleTransition", "surface")
RotationTransition = component_type("RotationTransition", "surface")
SharedElement = component_type("SharedElement", "surface")
MotionLayout = component_type("MotionLayout", "surface")
Lottie = component_type("Lottie", "image")
AnimatedIcon = component_type("AnimatedIcon", "icon_button")
Ripple = component_type("Ripple", "utility")
Shimmer = component_type("Shimmer", "surface")
SpringAnimation = component_type("SpringAnimation", "utility")
SwipeAnimation = component_type("SwipeAnimation", "utility")

__all__ = ["AnimatedContainer", "AnimatedContent", "AnimatedIcon", "AnimatedVisibility", "Crossfade", "ExpandTransition", "FadeTransition", "Lottie", "MotionLayout", "Ripple", "RotationTransition", "ScaleTransition", "SharedElement", "Shimmer", "SlideTransition", "SpringAnimation", "SwipeAnimation"]
