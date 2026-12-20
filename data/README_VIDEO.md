# Sample Traffic Footage (`sample_traffic.mp4` / `sample_traffic.jpg`)

- `sample_traffic.jpg` is included in this folder as a ready-to-upload static traffic test image for `POST /detect-violations` and `http://127.0.0.1:8000/detect.html`.
- To test **video** violation detection, place any short traffic clip (MP4/AVI/MOV/WEBM, **30 seconds or shorter**) here as `data/sample_traffic.mp4` and upload it on the **Violation AI** page (`/detect.html`).
- For speed on CPU, SafeRide samples roughly 1 frame per second (capped at 12 frames per clip) and rejects clips longer than ~32 seconds.
