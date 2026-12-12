"""Image, avatar, and media presentation components."""
from .display import AsyncImage, Avatar, Image
from ._catalog import component_type

AvatarGroup = component_type("AvatarGroup", "row")
AvatarBadge = component_type("AvatarBadge", "badge")
ImageViewer = component_type("ImageViewer", "image")
ImageGallery = component_type("ImageGallery", "row")
ImageCarousel = component_type("ImageCarousel", "row")
VideoPlayer = component_type("VideoPlayer", "media")
AudioPlayer = component_type("AudioPlayer", "media")
MediaControls = component_type("MediaControls", "toolbar")
Thumbnail = component_type("Thumbnail", "image")
CoverImage = component_type("CoverImage", "image")
QRCode = component_type("QRCode", "image")
Barcode = component_type("Barcode", "image")
MapView = component_type("MapView", "surface")

__all__ = ["AsyncImage", "AudioPlayer", "Avatar", "AvatarBadge", "AvatarGroup", "Barcode", "CoverImage", "Image", "ImageCarousel", "ImageGallery", "ImageViewer", "MapView", "MediaControls", "QRCode", "Thumbnail", "VideoPlayer"]
