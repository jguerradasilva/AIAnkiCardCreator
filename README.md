<div align="center">

# 🧠 AI Anki Card Creator

### Gemini-powered flashcard creation inside Anki

[![Anki](https://img.shields.io/badge/Anki-Add--on-1E88E5?style=flat-square)](https://apps.ankiweb.net/)
[![Gemini API](https://img.shields.io/badge/Gemini-API-4285F4?style=flat-square&logo=google)](https://ai.google.dev/)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)

*An independent Anki add-on for turning Gemini conversations into editable flashcards.*

[About](#-about) • [Features](#-features) • [Installation](#-installation-and-setup) • [Usage](#-usage) • [Versions](#-version-history)

</div>

---

## 📖 About

AI Anki Card Creator adds a Gemini-powered workspace to Anki. It helps learners request cards in natural language, review the generated front and back fields, and insert selected cards into a chosen deck without manually copying content between tools.

### Architecture

```mermaid
flowchart LR
    User --> Dialog[Anki add-on dialog]
    Dialog --> Client[Gemini API client]
    Client --> Gemini[Google Gemini API]
    Gemini --> Client
    Client --> Dialog
    Dialog --> Collection[Anki collection]
```

### Trade-offs & next steps

- Generated cards need human review for accuracy before they are added to a collection.
- The add-on depends on a network connection and a third-party API; availability and costs depend on the provider.
- The API key is stored in local add-on configuration as plain text. A future improvement could explore secure credential storage.
- Automated tests for response parsing and retry behavior would help protect future changes.

The add-on uses the API key supplied by the local user. Keys are never committed to this repository.

## ✨ Features

- 💬 Gemini conversation panel inside Anki
- 📝 Persistent instructions for study rules, language, tone, and card format
- 🔢 Explicit card-count selector for exact generation requests
- ✏️ Editable preview of front, back, and tags before insertion
- 📚 Direct insertion into the selected Anki deck and note type
- 🧹 Preview-only clear action that never removes cards from a collection
- 🔁 Automatic retry and fallback to a lightweight Gemini model during temporary capacity issues
- 🗨️ Clear the conversation and start a fresh Gemini context
- ✅ Automatically extract cards and choose which ones to insert with checkboxes
- ↕️ Resize or maximize the window and adjust the conversation and card preview areas

## 🚀 Installation and Setup

### ✅ Prerequisites

- [Anki](https://apps.ankiweb.net/) with add-on support
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

### 📥 Install in Anki

1. Download `GeminiFlashcards-0.1.8.ankiaddon` from the [latest release](https://github.com/jguerradasilva/AIAnkiCardCreator/releases/latest).
2. In Anki, open **Tools → Add-ons → Install from file** and select the downloaded file.
3. Restart Anki, then open **Tools → Gemini Flashcards**.
4. Choose **Configurar chave**, enter your Gemini API key and model, and optionally add permanent instructions.

The add-on interface is currently in Portuguese. The key is stored in Anki's local add-on configuration as plain text; keep that configuration private. Requests are sent to Google and may incur charges according to your API project's plan.

### ⚙️ Development Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/jguerradasilva/AIAnkiCardCreator.git
   ```

2. In Anki, open **Tools → Add-ons → View Files**, then copy the repository folder into the folder that opens and rename it to `gemini_flashcards_addon`. Do not copy the `.git` directory or private configuration into a distributable package.

3. Restart Anki and open **Tools → Gemini Flashcards**.

4. Select **Configurar chave**, paste your Gemini API key, choose a model, and optionally add permanent instructions.

> ⚠️ The API key is stored only in the local Anki profile configuration. Never commit it or share the local configuration file.

## 💻 Usage

1. Choose a deck, a note type with at least two fields, and the number of cards.
2. Describe the subject or paste your study content.
3. Send the request to Gemini.
4. Review the cards automatically added to the editable table. All new cards are checked by default; uncheck any you do not want to insert.
5. Select **Inserir cartões selecionados** to add the checked cards to Anki.

Use **Limpar conversa** to start a fresh conversation, or **Limpar cartões gerados** to clear the preview. Drag the divider between the conversation and the preview to adjust their sizes.

The first note field receives the card front, the second receives the back, and generated tags are applied to the note.

## 📝 Version History

| Version | Improvements |
|---|---|
| 0.1.8 | Added a checked-by-default selection box for each card; only checked cards are inserted. |
| 0.1.7 | Added minimize and maximize controls and a draggable divider between conversation and card preview. |
| 0.1.6 | Added conversation clearing and automatic extraction of cards from Gemini responses. |
| 0.1.5 | Added a button to clear the card preview. |
| 0.1.4 | Added a card-count selector and a warning when the returned count differs. |
| 0.1.3 | Added automatic fallback to a lighter Gemini model after repeated 503 errors. |
| 0.1.2 | Added persistent user instructions for the Gemini conversation. |
| 0.1.1 | Added retry with backoff for temporary Gemini 503 errors. |
| 0.1.0 | Initial add-on: Gemini chat, editable card preview, and Anki note insertion. |

Earlier version numbers describe development packages and may not be available as GitHub releases.

## 📁 Project Structure

```text
AIAnkiCardCreator/
├── __init__.py       # Add-on entry point
├── dialog.py         # Anki user interface and card insertion flow
├── client.py         # Gemini Interactions API client
├── config.json       # Safe default configuration
├── manifest.json     # Add-on metadata
└── README.md
```

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Add-on implementation |
| Anki API | Desktop integration and note creation |
| PyQt | Native interface components |
| Gemini API | Conversational generation and structured card content |

## 📚 Documentation and Resources

- [Anki Manual](https://docs.ankiweb.net/)
- [Anki Add-on Development](https://addon-docs.ankiweb.net/)
- [Gemini API Documentation](https://ai.google.dev/gemini-api/docs)

## 🤝 Contributing

Contributions are welcome. Please open an issue to discuss substantial changes, create a focused branch, and submit a pull request with a clear description.

## 📄 License

No license has been specified yet. All rights are reserved unless the repository owner adds a license file.

## 👤 Author

**Developed by:** [@jguerradasilva](https://github.com/jguerradasilva)

- LinkedIn: [jguerradasilva](https://www.linkedin.com/in/jguerradasilva/)
- GitHub: [@jguerradasilva](https://github.com/jguerradasilva)

## 📊 Project Status

![Status](https://img.shields.io/badge/Status-Active-success?style=flat-square)
![Maintenance](https://img.shields.io/badge/Maintained-Yes-green?style=flat-square)

<div align="center">

### ⭐ If this project was useful, consider giving it a star!

**Version:** 0.1.8 | **Last Update:** December 2026

</div>
