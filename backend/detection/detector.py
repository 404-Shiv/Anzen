"""
ANZEN PPE Detector
==================
YOLO-based object detection for PPE items.

Key concepts:
- Loads a YOLO model from a configurable file path (models/best.pt)
- Runs inference on video frames to detect PPE items
- Returns structured Detection objects with class name, confidence, and bounding box
- Applies confidence threshold filtering
- Maps model class names to standardized ANZEN names via configurable mapping
"""

import logging
from pathlib import Path
from ultralytics import YOLO

logger = logging.getLogger(__name__)


class Detection:
    """
    Represents a single detected object in a frame.

    Attributes:
        class_name: Standardized name (e.g., 'helmet', 'vest', 'mask', 'person')
        confidence: Detection confidence score (0.0 to 1.0)
        bbox: Bounding box coordinates [x1, y1, x2, y2]
        raw_class: Original class name from the model before mapping
    """

    def __init__(self, class_name: str, confidence: float, bbox: list[int], raw_class: str = ""):
        self.class_name = class_name
        self.confidence = confidence
        self.bbox = bbox
        self.raw_class = raw_class or class_name

    def to_dict(self) -> dict:
        return {
            "class_name": self.class_name,
            "confidence": round(self.confidence, 4),
            "bbox": self.bbox,
        }


class PPEDetector:
    """
    YOLO-based PPE object detector.

    Loads a custom-trained YOLO model and performs inference on video frames
    to detect PPE items (helmet, vest, mask) and persons.

    Usage:
        detector = PPEDetector(model_path="models/best.pt", confidence=0.5)
        detections = detector.detect(frame)  # Returns list[Detection]
    """

    def __init__(
        self,
        model_path: str,
        confidence_threshold: float = 0.50,
        class_name_map: dict[str, str] | None = None,
    ):
        """
        Initialize the PPE detector.

        Args:
            model_path: Path to the YOLO model weights file (.pt)
            confidence_threshold: Minimum confidence for valid detections
            class_name_map: Optional mapping from model class names to ANZEN names
        """
        self.model_path = Path(model_path)
        self.confidence_threshold = confidence_threshold
        self.class_name_map = class_name_map or {}
        self.model: YOLO | None = None
        self.model_loaded = False
        self.model_classes: dict[int, str] = {}  # id → class name from model

        self._load_model()

    def _load_model(self):
        """
        Load the YOLO model from disk.
        If the model file doesn't exist, log a clear error and continue
        (detections will return empty results).
        """
        if not self.model_path.exists():
            logger.error(
                f"PPE model not found at: {self.model_path}\n"
                f"  → Add your trained YOLO PPE model weights to: {self.model_path}\n"
                f"  → The model should be trained to detect: helmet, vest, mask, person"
            )
            self.model_loaded = False
            return

        try:
            # Load the YOLO model using Ultralytics
            self.model = YOLO(str(self.model_path))
            self.model_loaded = True

            # Extract class names from the loaded model
            # model.names is a dict: {0: 'class_0', 1: 'class_1', ...}
            if hasattr(self.model, "names"):
                self.model_classes = self.model.names
                logger.info(f"Model classes: {self.model_classes}")

            logger.info(f"PPE model loaded successfully from: {self.model_path}")

        except Exception as e:
            logger.error(f"Failed to load PPE model: {e}")
            self.model_loaded = False

    def detect(self, frame, confidence_threshold: float | None = None) -> list[Detection]:
        """
        Run YOLO inference on a single video frame.

        Args:
            frame: OpenCV frame (numpy array, BGR format)
            confidence_threshold: Override default threshold for this detection

        Returns:
            List of Detection objects for all objects found above the confidence threshold.
            Returns empty list if model is not loaded.

        How it works:
            1. Pass the frame to YOLO model.predict()
            2. For each detected box, extract class ID, confidence, and bbox
            3. Map the model's class name to a standardized ANZEN name
            4. Filter by confidence threshold
            5. Return structured Detection objects
        """
        if not self.model_loaded or self.model is None:
            return []

        threshold = confidence_threshold or self.confidence_threshold

        try:
            # Run YOLO inference on the frame
            # verbose=False suppresses per-frame logging
            # stream=False since we process one frame at a time
            results = self.model.predict(
                source=frame,
                conf=threshold,
                verbose=False,
            )

            detections: list[Detection] = []

            # Process results — results is a list with one element per input image
            for result in results:
                if result.boxes is None:
                    continue

                # Iterate over each detected bounding box
                for box in result.boxes:
                    # Extract class ID and look up the class name
                    class_id = int(box.cls[0])
                    raw_class_name = self.model_classes.get(class_id, f"class_{class_id}")

                    # Map to standardized ANZEN name using the class name map
                    # Normalize to lowercase for matching
                    standardized_name = self._map_class_name(raw_class_name)

                    # Extract confidence score
                    confidence = float(box.conf[0])

                    # Extract bounding box coordinates [x1, y1, x2, y2]
                    bbox = box.xyxy[0].tolist()
                    bbox = [int(coord) for coord in bbox]

                    detections.append(Detection(
                        class_name=standardized_name,
                        confidence=confidence,
                        bbox=bbox,
                        raw_class=raw_class_name,
                    ))

            return detections

        except Exception as e:
            logger.error(f"Detection error: {e}")
            return []

    def _map_class_name(self, raw_name: str) -> str:
        """
        Map a model's raw class name to a standardized ANZEN PPE name.

        Uses the configurable class_name_map. If no mapping is found,
        returns the lowercase version of the raw name.
        """
        normalized = raw_name.lower().strip()
        return self.class_name_map.get(normalized, normalized)

    def reload_model(self):
        """Reload the model (e.g., after model file is updated)."""
        self.model = None
        self.model_loaded = False
        self._load_model()
