# TheChat

A local-first, privacy-focused chatbot powered by the **Groq API** and built with **Flutter**.

## ✨ Features

- **Groq API Integration** — Blazing-fast LLM inference via Groq Cloud (Llama 3.3 70B, Llama 3.1 8B, Gemma 2, and more).
- **Streaming Responses** — Real-time token-by-token output using Server-Sent Events (SSE).
- **Cross-Platform** — Runs on Windows, Android, Web, macOS, and Linux.
- **Local Storage** — All conversations stored locally on-device using Hive (no server, no tracking).
- **Markdown Rendering** — Rich text formatting for code blocks, lists, bold, and more.
- **Dark Mode** — Toggle between light and dark themes.
- **Conversation Search** — Quickly find past chats by title.
- **Multi-Model Support** — Switch between available Groq models in Settings.

## 🚀 Getting Started

### Prerequisites

- [Flutter SDK](https://flutter.dev/docs/get-started/install) (3.x+)
- A free [Groq API Key](https://console.groq.com/keys)
- (Windows only) Visual Studio Build Tools with C++ workload

### Install & Run

```bash
# Clone the repository
git clone https://github.com/TheClairvoyantBeing/TheChat.git
cd TheChat

# Install dependencies
flutter pub get

# Run on Windows Desktop
flutter run -d windows

# Run on Chrome (Web)
flutter run -d chrome

# Run on Android (connect device first)
flutter run -d <device-id>
```

### Configure

1. Launch the app.
2. Click the **Settings** icon (⚙️).
3. Paste your **Groq API Key** (`gsk_...`).
4. Choose your preferred model.
5. Click **Save & Close** — you're ready to chat!

## 🏗️ Build for Release

```bash
# Windows .exe → build\windows\x64\runner\Release\
flutter build windows

# Android APK → build\app\outputs\flutter-apk\app-release.apk
flutter build apk

# Web → build\web\
flutter build web
```

> **Windows note:** Copy the entire `Release\` folder when distributing — it includes required DLLs and assets.

## 📂 Project Structure

```
lib/
├── main.dart              # App entry point & theme configuration
├── models/                # Hive data models (Conversation, Message, AppSettings)
├── providers/             # State management (ChatProvider)
├── services/              # Business logic
│   ├── groq_service.dart  # Groq API client (streaming chat completions)
│   ├── storage_service.dart # Hive local persistence
│   └── token_service.dart # Context window management
└── screens/               # UI screens (Home, Settings)
```

## 🌐 FastAPI SSE Server & Web Client (Merged from PulseChat)

In addition to the cross-platform Flutter app (`lib/`), this repository includes a lightweight Python SSE backend (`server/`) and browser client (`web_client/`) supporting Groq, Ollama, OpenAI-compatible APIs, and SQLite WAL persistence:

```bash
# Windows
run.bat

# Linux / macOS
chmod +x run.sh && ./run.sh
```

Then open `http://127.0.0.1:8000` in your browser.

## 📖 Documentation

- [Setup Guide](docs/SETUP.md) — Installation and prerequisites
- [Architecture](docs/ARCHITECTURE.md) — System design and data flow
- [Build Guide](docs/BUILD.md) — Release build instructions

## 🔒 Privacy

- Your API key is stored **locally** on your device only.
- All chat history lives in local Hive databases — nothing is sent to any server except Groq's API for inference.
- No analytics, no tracking, no telemetry.

## License

MIT

## Repository Standardization

This repository was standardized on 2026-09-05 under the ownership of [TheClairvoyantBeing](https://github.com/TheClairvoyantBeing).

### Changes applied

- Added a consistent `.gitignore` hygiene section covering IDE metadata (`.idea/`, `.vscode/`), Python caches, Node dependencies, build output, virtual environments, coverage output, `.env` files, and `reviews.md`.
- Ensured `requirements.txt` exists. Existing dependency declarations were preserved; repositories without detected Python dependencies contain a clearly marked placeholder.
- Standardized the repository license to the GNU Affero General Public License v3 (AGPLv3), with TheClairvoyantBeing as the copyright holder. AGPLv3 requires corresponding source to remain available when covered software is distributed or provided as a network service.
- This section records the repository-level maintenance changes; existing project-specific setup, usage, architecture, and development documentation remains above.
