# FixMate AI — Setup Guide

## Prerequisites
- **Python 3.11+** (verified with Python 3.13.5)
- **Node.js 18+** & **npm** (verified with Node v25.6.0, npm 11.8.0)
- **Git** & **VS Code**
- **WSL 2 (Ubuntu)** (optional for Ubuntu/WSL diagnostics)
- **Groq API Key** from [console.groq.com](https://console.groq.com/)
- **Hindsight**: either **Hindsight Cloud** API key (`hsk_...`) OR local `hindsight-embed` daemon

## Option A: Run Local Hindsight Daemon (`hindsight-embed`) with Groq
```powershell
cd D:\FixMate-AI\backend
.\.venv\Scripts\hindsight-embed.exe profile create default --port 8888 --env HINDSIGHT_API_LLM_PROVIDER=groq --env HINDSIGHT_API_LLM_API_KEY=YOUR_GROQ_KEY
.\.venv\Scripts\hindsight-embed.exe daemon start
```
In `D:\FixMate-AI\backend\.env`:
```env
HINDSIGHT_BASE_URL=http://localhost:8888
HINDSIGHT_MODE=embed
GROQ_API_KEY=YOUR_GROQ_KEY
GROQ_MODEL=llama-3.3-70b-versatile
```

## Option B: Use Hindsight Cloud
In `D:\FixMate-AI\backend\.env`:
```env
HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io
HINDSIGHT_API_KEY=hsk_your_api_key_here
HINDSIGHT_MODE=cloud
GROQ_API_KEY=YOUR_GROQ_KEY
GROQ_MODEL=llama-3.3-70b-versatile
```

## Running the Full Stack
1. Backend: `cd D:\FixMate-AI\backend; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000`
2. Frontend: `cd D:\FixMate-AI\frontend; npm run dev`
3. Open `http://localhost:5173` in your browser.
