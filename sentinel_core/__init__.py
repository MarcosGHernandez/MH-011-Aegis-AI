"""
Sentinel Core Engine Package
Ultra-low latency computer vision and edge AI threat monitoring pipeline.
"""

from .rtsp_stream import RTSPStreamCapture
from .detector import ThreatDetector

__all__ = ["RTSPStreamCapture", "ThreatDetector"]
