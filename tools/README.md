# tools/

Utvecklarverktyg som inte installeras på Pin.

- `make_mascot_frames.py <mapp med pose_01..48.png>` bygger om `dagag/mascot/frames_data.py` (kräver Pillow). Kör den när poserna ändras.
- `dagag/mascot/build.py` gör samma sak som `make_mascot_frames.py` i ren Python (utan Pillow) från `pose_pixels.json`; testerna kräver att resultatet är byte för byte lika med `frames_data`.
