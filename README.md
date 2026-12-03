<div align="center">

# 🧠 AI Anki Card Creator

### Gemini-powered flashcard creation inside Anki

[![Anki](https://img.shields.io/badge/Anki-Add--on-1E88E5?style=flat-square)](https://apps.ankiweb.net/)
[![Gemini API](https://img.shields.io/badge/Gemini-API-4285F4?style=flat-square&logo=google)](https://ai.google.dev/)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)

*An independent Anki add-on for turning Gemini conversations into editable flashcards.*

[About](#-about) • [Features](#-features) • [Installation](#-installation-and-setup) • [Usage](#-usage) • [Technology](#-technology-stack)

</div>

---

## 📖 About

AI Anki Card Creator adds a Gemini-powered workspace to Anki. It helps learners request cards in natural language, review the generated front and back fields, and insert selected cards into a chosen deck without manually copying content between tools.

The add-on uses the API key supplied by the local user. Keys are never committed to this repository.

## ✨ Features

- 💬 Gemini conversation panel inside Anki
- 📝 Persistent instructions for study rules, language, tone, and card format
- 🔢 Explicit card-count selector for exact generation requests
- ✏️ Editable preview of front, back, and tags before insertion
- 📚 Direct insertion into the selected Anki deck and note type
- 🧹 Preview-only clear action that never removes cards from a collection
- 🔁 Automatic retry and fallback to a lightweight Gemini model during temporary capacity issues

## 🚀 Installation and Setup

### ✅ Prerequisites

- [Anki](https://apps.ankiweb.net/) with add-on support
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

### ⚙️ Development Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/jguerradasilva/AIAnkiCardCreator.git
   ```

2. Copy the repository folder to the `addons21` directory of your Anki profile and rename it to `gemini_flashcards_addon`.

3. Restart Anki and open **Tools → Gemini Flashcards**.

4. Select **Configure API key**, paste your Gemini API key, choose a model, and optionally add permanent instructions.

> ⚠️ The API key is stored only in the local Anki profile configuration. Never commit it or share the local configuration file.

## 💻 Usage

1. Choose a deck, a note type with at least two fields, and the number of cards.
2. Describe the subject or paste your study content.
3. Send the request to Gemini.
4. Select **Extract cards from response** and review the editable table.
5. Insert the selected cards into Anki.

The first note field receives the card front, the second receives the back, and generated tags are applied to the note.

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

**Version:** 0.1.x | **Last Update:** December 2026

</div>