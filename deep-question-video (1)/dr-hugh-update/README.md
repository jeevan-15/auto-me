# Dr. Hugh Explains: one-click daily videos

Funny, doodle-animated answers to everyday "why does this happen?" questions, hosted by Dr. Hugh.

**Daily use:** Actions > *Make today's video* > Run workflow. Download the `video-N` artifact within 3 days,
read `review_before_upload.md`, then upload `final_video.mp4`, `thumbnail.png` and `metadata.txt` yourself.

**Run options:** `custom_topic` (your own question), `tone_override`, `your_take` (your opinion, recommended).

**Customise** in `config.py`: `CHANNEL_NAME`, `CATEGORIES`, `VOICE`, `VOICE_SPEED`, colours, `FEEDS`.
Dr. Hugh's pose images are in `assets/`. Doodle icons are in `doodles.py`.

**Keep** your own `history.json`: it is the memory that stops repeated questions.

**Test without an API key:** `python download_models.py && python main.py --selftest`
(the sample repeats one short episode to reach full length).

**Free stack:** GitHub Actions, Gemini free tier, Kokoro voice, Pillow + FFmpeg. Free tiers can change.
Font: Patrick Hand (SIL Open Font License, `assets/OFL.txt`).
