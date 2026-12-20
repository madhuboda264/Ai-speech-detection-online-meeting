# AI Interview Monitor 🎙️

AI Interview Monitor is an online interview tool.

It supports live video and audio calls.

It connects an interviewer and a candidate.

It also checks the candidate speech.

## Main features ✨

- Create an interview room.
- Join with a room ID.
- Use a camera and microphone.
- Share the screen.
- Make a live speech transcript.
- Correct grammar mistakes.
- Check for possible AI text.
- Show results to the interviewer.

## How it works 🔄

1. The interviewer opens the app.
2. The interviewer creates a room.
3. The app creates a room ID.
4. The interviewer shares the ID.
5. The candidate opens the app.
6. The candidate enters the room ID.
7. Both users allow camera access.
8. Both users allow microphone access.
9. WebRTC connects both browsers.
10. The candidate starts speaking.
11. The browser creates a transcript.
12. The transcript goes to the server.
13. The server corrects the grammar.
14. The server checks the text for AI signals.
15. The interviewer sees the result.

## AI text detection 🤖

The detector uses a RoBERTa model.

It also uses GPT 2 models.

It checks writing patterns.

It checks text predictability.

It combines all detection results.

The result is only an estimate.

It should not decide a candidate result alone.

Short text may not give a reliable result.

## Grammar correction 📝

The app first tries LanguageTool.

It can use a local T5 model.

It also has simple fallback rules.

The original text is preserved.

The corrected text is shown separately.

## Technologies used 🛠️

- Python
- Flask
- Flask Socket.IO
- Eventlet
- WebRTC
- Web Speech API
- PyTorch
- Hugging Face Transformers
- LanguageTool
- HTML
- CSS
- JavaScript
- Docker

## Important files 📁

- `app.py` runs the web server.
- `ai_detector_v2.py` checks AI text.
- `grammar_corrector.py` corrects grammar.
- `templates/index.html` contains the page.
- `static/js/meeting.js` controls the meeting.
- `static/css/style.css` styles the page.
- `Dockerfile` builds the app image.
- `requirements.txt` lists local packages.
- `requirements-cloud.txt` lists cloud packages.

## Run locally 🚀

Install Python 3.10 or newer.

Open a terminal in the project folder.

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install the packages:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
python app.py
```

Open `http://localhost:5000`.

Use two browser windows to test it.

## Docker 🐳

Build the Docker image:

```bash
docker build -t ai-interview-monitor .
```

Run the Docker container:

```bash
docker run -p 7860:7860 ai-interview-monitor
```

Open `http://localhost:7860`.

## Notes ⚠️

Speech recognition depends on the browser.

Chrome and Edge usually work best.

Camera access needs browser permission.

Microphone access needs browser permission.

Public use normally needs HTTPS.

Rooms are stored only in memory.

Rooms disappear after a server restart.

There is no login system.

There is no database.

There are no saved reports.

Set `SECRET_KEY` before production use.
