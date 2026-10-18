"""AI and Computer Vision modules for SmarterFit."""

from smarter_fit.ai.assessment import PostureAssessment
from smarter_fit.ai.detector import PersonDetectionModule
from smarter_fit.ai.pipeline import SmartFit
from smarter_fit.ai.service import Video_loader

__all__ = [
    "PostureAssessment",
    "PersonDetectionModule",
    "SmartFit",
    "Video_loader",
]
