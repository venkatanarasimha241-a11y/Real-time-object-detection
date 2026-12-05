# AI Face Detection & Recognition Models

This project uses two lightweight, production-proven OpenCV Zoo ONNX models:

1. **YuNet (`face_detection_yunet_2023mar.onnx`)**: Fast CNN face + 5-landmark detector.
2. **SFace (`face_recognition_sface_2021dec.onnx`)**: Pretrained 128-D face embedding extractor using landmark-aligned crops and cosine similarity.

Both models are loaded through abstract interfaces in `ai/recognition/` and `ai/embeddings/` so you can swap in InsightFace, ArcFace, or FaceNet later without modifying APIs or department routing.
