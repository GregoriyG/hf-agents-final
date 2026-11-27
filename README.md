# GAIA agent — Hugging Face Agents Course, Unit 4

Claude (Opus 5.5) with server-side web search and web fetch answers the 20 GAIA level-1 questions of the course.

- `hub.py fetch` — download questions and attached files
- `solve.py` — answer questions, save each answer to `data/answers.json`
- `hub.py show` / `hub.py submit --code-url URL --yes` — review and submit

Attachments: images and PDFs go to the model directly, Excel is converted to CSV, audio is transcribed locally with mlx-whisper.
