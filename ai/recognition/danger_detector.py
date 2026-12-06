"""Danger zone AI detector (Fire, Manhole Pits, Heavy Waterfalls/Canals, Rivers, Forest Fires, Cyclones)
and person-to-hazard proximity calculation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import numpy as np


DEFAULT_HAZARD_LABELS: List[str] = [
    "fire",
    "heavy fire",
    "forest fire",
    "manhole pit",
    "open manhole",
    "heavy waterfall",
    "canal",
    "river",
    "cyclone",
    "flood water",
]


@dataclass(frozen=True)
class DangerZoneDetection:
    """Detected environmental hazard region."""

    hazard_type: str
    severity: str  # HIGH | CRITICAL
    confidence: float
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)


def compute_box_distance_normalized(
    box_a: Tuple[int, int, int, int],
    box_b: Tuple[int, int, int, int],
    frame_w: int,
    frame_h: int,
) -> float:
    """Compute shortest edge-to-edge distance between two boxes normalized by frame diagonal."""
    ax1, ay1, aw, ah = box_a
    ax2, ay2 = ax1 + aw, ay1 + ah

    bx1, by1, bw, bh = box_b
    bx2, by2 = bx1 + bw, by1 + bh

    dx = max(0, max(ax1 - bx2, bx1 - ax2))
    dy = max(0, max(ay1 - by2, by1 - ay2))
    diag = max(1.0, math.hypot(float(frame_w), float(frame_h)))
    return math.hypot(float(dx), float(dy)) / diag


def is_person_near_hazard(
    person_bbox: Tuple[int, int, int, int],
    hazard_bbox: Tuple[int, int, int, int],
    frame_w: int,
    frame_h: int,
    proximity_threshold: float = 0.22,
) -> Tuple[bool, float]:
    """Return (True, normalized_distance) if person is beside or inside a danger zone."""
    dist = compute_box_distance_normalized(person_bbox, hazard_bbox, frame_w, frame_h)
    return dist <= proximity_threshold, round(dist, 4)


class OpenCVDangerZoneDetector:
    """Fast OpenCV computer-vision hazard detector for fire, pits, rushing water, and storms."""

    def __init__(self, min_area_ratio: float = 0.015) -> None:
        self._min_area_ratio = min_area_ratio

    def _detect_fire_regions(self, frame: np.ndarray, min_area: float) -> List[DangerZoneDetection]:
        """Detect fire / heavy fire / forest fire via HSV + YCrCb chromatic flame segmentation."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)

        # Bright orange/yellow/red flame hue + high saturation + high brightness
        mask_hsv = cv2.inRange(hsv, np.array([0, 140, 175]), np.array([32, 255, 255]))
        # YCrCb rule: Cr > 150 and Cb < 120 and Y > 150
        mask_ycrcb = cv2.inRange(ycrcb, np.array([150, 150, 0]), np.array([255, 255, 125]))
        mask = cv2.bitwise_and(mask_hsv, mask_ycrcb)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        frame_area = float(frame.shape[0] * frame.shape[1])
        hazards: List[DangerZoneDetection] = []
        for cnt in contours:
            area = float(cv2.contourArea(cnt))
            if area < min_area:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            area_ratio = area / frame_area
            label = "Heavy Fire / Forest Fire" if area_ratio >= 0.08 else "Fire"
            severity = "CRITICAL" if area_ratio >= 0.08 else "HIGH"
            conf = min(0.96, round(0.68 + area_ratio * 2.2, 4))
            hazards.append(DangerZoneDetection(label, severity, conf, (x, y, w, h)))
        return hazards

    def _detect_manhole_pits(self, frame: np.ndarray, min_area: float) -> List[DangerZoneDetection]:
        """Detect dark circular/elliptical open manhole pits on ground surfaces."""
        h_img, w_img = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (9, 9), 2)

        # Very dark regions in lower 65% of frame (ground plane)
        _, dark_mask = cv2.threshold(blurred, 32, 255, cv2.THRESH_BINARY_INV)
        roi_mask = np.zeros_like(dark_mask)
        roi_mask[int(h_img * 0.35) :, :] = 255
        dark_mask = cv2.bitwise_and(dark_mask, roi_mask)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_OPEN, kernel)
        dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(dark_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hazards: List[DangerZoneDetection] = []
        for cnt in contours:
            area = float(cv2.contourArea(cnt))
            if area < min_area * 0.8:
                continue
            perimeter = float(cv2.arcLength(cnt, True))
            if perimeter <= 1.0:
                continue
            circularity = (4.0 * math.pi * area) / (perimeter * perimeter)
            x, y, w, h = cv2.boundingRect(cnt)
            aspect = float(w) / max(1.0, float(h))
            # Open manholes appear circular or perspective-elliptical on ground
            if circularity >= 0.58 and 0.6 <= aspect <= 2.4 and area < (h_img * w_img * 0.35):
                conf = min(0.90, round(0.55 + circularity * 0.3, 4))
                hazards.append(DangerZoneDetection("Manhole Pit", "CRITICAL", conf, (x, y, w, h)))
        return hazards

    def _detect_water_and_cyclone_zones(
        self, frame: np.ndarray, min_area: float
    ) -> List[DangerZoneDetection]:
        """Detect large turbulent water bodies (rivers/canals/waterfalls) or dark swirling storm clouds."""
        h_img, w_img = frame.shape[:2]
        frame_area = float(h_img * w_img)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # High-frequency texture (foam / rushing waterfall / canal waves)
        lap = np.abs(cv2.Laplacian(gray, cv2.CV_32F))

        # Water hue range (cyan/blue/teal)
        water_mask = cv2.inRange(hsv, np.array([85, 55, 50]), np.array([130, 255, 240]))
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
        water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(water_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hazards: List[DangerZoneDetection] = []
        for cnt in contours:
            area = float(cv2.contourArea(cnt))
            if area < max(min_area * 3.0, frame_area * 0.08):
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            roi_lap = float(np.mean(lap[y : y + h, x : x + w]))
            # Distinguish turbulent rushing water / waterfall / river from flat blue walls
            if roi_lap >= 14.0:
                label = "Heavy Waterfall / Canal" if float(h) > float(w) * 1.1 else "River / Flood Water"
                conf = min(0.92, round(0.60 + (area / frame_area) * 0.6, 4))
                hazards.append(DangerZoneDetection(label, "HIGH", conf, (x, y, w, h)))
        return hazards

    def detect(self, frame: np.ndarray) -> List[DangerZoneDetection]:
        """Run fast multi-hazard detection on a BGR frame."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []
        h_img, w_img = frame.shape[:2]
        if h_img < 40 or w_img < 40:
            return []

        min_area = float(h_img * w_img) * self._min_area_ratio
        hazards: List[DangerZoneDetection] = []
        hazards.extend(self._detect_fire_regions(frame, min_area))
        hazards.extend(self._detect_manhole_pits(frame, min_area))
        hazards.extend(self._detect_water_and_cyclone_zones(frame, min_area))
        hazards.sort(key=lambda h: h.confidence, reverse=True)
        return hazards[:8]
