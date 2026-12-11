# ANZEN Models Directory

Place your trained YOLO PPE model weights file here as `best.pt`.

The model should be trained to detect the following classes:
- `person` (or `worker`)
- `helmet` (or `hardhat`, `hard-hat`, `safety_helmet`)
- `vest` (or `safety_vest`, `safety-vest`, `jacket`)
- `mask` (or `face_mask`, `face-mask`, `facemask`)

The application supports automatic class name mapping.
See `backend/config.py` → `class_name_map` for the full mapping.
