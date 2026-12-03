from __future__ import annotations

import json
from concurrent.futures import Future
from html import escape
from typing import Any

from aqt import mw
from aqt.operations.note import add_note
from aqt.qt import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    Qt,
    QVBoxLayout,
    QWidget,
)
from aqt.utils import showInfo, showWarning

from .client import GeminiError, GeminiReply, create_interaction


FLASHCARD_INSTRUCTION = """\
Você é um assistente de estudo dentro do Anki. Responda ao pedido do usuário e,
quando ele pedir cartões, finalize a resposta com um bloco JSON válido, sem
Markdown, neste formato exato:
{"cards":[{"front":"pergunta curta", "back":"resposta clara", "tags":["tag"]}]}

Não inclua cartões se o usuário não tiver pedido cartões. Use HTML simples
(<b>, <i>, <br>, <ul>, <li>) somente quando melhorar a legibilidade. Cada
cartão deve avaliar uma única ideia e ser autocontido.
"""


def _config() -> dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def _save_config(config: dict[str, Any]) -> None:
    mw.addonManager.writeConfig(__name__, config)


class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configurar Gemini Flashcards")
        config = _config()
        layout = QFormLayout(self)
        self.api_key = QLineEdit(config.get("api_key", ""))
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText("Cole sua chave do Google AI Studio")
        self.model = QLineEdit(config.get("model", "gemini-3.8-flash"))
        self.instructions = QTextEdit(config.get("instructions", ""))
        self.instructions.setPlaceholderText(
            "Ex.: idioma, público, estrutura obrigatória, estilo e regras para os cartões."
        )
        self.instructions.setMinimumHeight(180)
        layout.addRow("Chave da API:", self.api_key)
        layout.addRow("Modelo:", self.model)
        layout.addRow("Instruções permanentes:", self.instructions)
        note = QLabel(
            "A chave fica apenas na configuração local do Anki deste computador. "
            "O uso é cobrado na conta/projeto associado a ela."
        )
        note.setWordWrap(True)
        layout.addRow(note)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def accept(self) -> None:
        key = self.api_key.text().strip()
        if not key:
            showWarning("Informe uma chave da Gemini API.", parent=self)
            return
        config = _config()
        config.update(
            {
                "api_key": key,
                "model": self.model.text().strip(),
                "instructions": self.instructions.toPlainText().strip(),
            }
        )
        _save_config(config)
        super().accept()


class GeminiFlashcardsDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle("Gemini Flashcards")
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.resize(900, 680)
        self.previous_interaction_id: str | None = None
        self.active_model: str | None = None
        self.conversation_generation = 0

        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.deck = QComboBox()
        self.note_type = QComboBox()
        self.card_count = QSpinBox()
        self.card_count.setRange(1, 50)
        self.card_count.setValue(_config().get("card_count", 5))
        controls.addWidget(QLabel("Baralho:"))
        controls.addWidget(self.deck, 1)
        controls.addWidget(QLabel("Tipo de nota:"))
        controls.addWidget(self.note_type, 1)
        controls.addWidget(QLabel("Cartões:"))
        controls.addWidget(self.card_count)
        settings = QPushButton("Configurar chave")
        settings.clicked.connect(self.open_settings)
        controls.addWidget(settings)
        layout.addLayout(controls)

        splitter = QSplitter(Qt.Orientation.Vertical)
        conversation_panel = QWidget()
        conversation_layout = QVBoxLayout(conversation_panel)
        conversation_layout.setContentsMargins(0, 0, 0, 0)
        conversation_layout.addWidget(QLabel("Conversa"))
        self.chat = QTextEdit()
        self.chat.setReadOnly(True)
        conversation_layout.addWidget(self.chat, 2)
        self.prompt = QTextEdit()
        self.prompt.setPlaceholderText("Ex.: Sobre fotossíntese, com perguntas objetivas.")
        self.prompt.setFixedHeight(90)
        conversation_layout.addWidget(self.prompt)
        send = QPushButton("Enviar ao Gemini")
        send.clicked.connect(self.send_prompt)
        chat_actions = QHBoxLayout()
        chat_actions.addWidget(send)
        clear_chat = QPushButton("Limpar conversa")
        clear_chat.clicked.connect(self.clear_conversation)
        chat_actions.addWidget(clear_chat)
        conversation_layout.addLayout(chat_actions)
        self.send_button = send

        cards_panel = QWidget()
        cards_layout = QVBoxLayout(cards_panel)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.addWidget(QLabel("Cartões gerados — revise antes de inserir"))
        self.cards = QTableWidget(0, 4)
        self.cards.setHorizontalHeaderLabels(["Selecionar", "Frente", "Verso", "Tags (separadas por espaço)"])
        self.cards.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.cards.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.cards.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        cards_layout.addWidget(self.cards, 2)
        actions = QHBoxLayout()
        clear = QPushButton("Limpar cartões gerados")
        clear.clicked.connect(self.clear_cards)
        insert = QPushButton("Inserir cartões selecionados")
        insert.clicked.connect(self.insert_cards)
        actions.addWidget(clear)
        actions.addWidget(insert)
        cards_layout.addLayout(actions)
        splitter.addWidget(conversation_panel)
        splitter.addWidget(cards_panel)
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([400, 200])
        layout.addWidget(splitter, 1)
        self.reload_choices()

    def reload_choices(self) -> None:
        config = _config()
        self.deck.clear()
        self.deck.addItems(sorted(deck["name"] for deck in mw.col.decks.all()))
        self.deck.setCurrentText(config.get("deck_name", "Default"))
        self.note_type.clear()
        self.note_type.addItems(sorted(notetype["name"] for notetype in mw.col.models.all()))
        self.note_type.setCurrentText(config.get("note_type", "Basic"))

    def open_settings(self) -> None:
        if SettingsDialog(self).exec():
            self.append_chat("Sistema", "Configuração salva.")

    def append_chat(self, speaker: str, text: str) -> None:
        self.chat.append(f"<p><b>{escape(speaker)}:</b><br>{escape(text)}</p>")

    def clear_conversation(self) -> None:
        self.conversation_generation += 1
        self.previous_interaction_id = None
        self.active_model = None
        self.chat.clear()
        self.prompt.clear()

    def send_prompt(self) -> None:
        prompt = self.prompt.toPlainText().strip()
        config = _config()
        if not prompt:
            return
        if not config.get("api_key"):
            self.open_settings()
            return
        config["card_count"] = self.card_count.value()
        _save_config(config)
        self.append_chat("Você", prompt)
        self.prompt.clear()
        self.send_button.setEnabled(False)

        permanent_instructions = config.get("instructions", "").strip()
        full_prompt = FLASHCARD_INSTRUCTION
        if permanent_instructions:
            full_prompt += f"\n\nInstruções permanentes do usuário:\n{permanent_instructions}"
        requested_count = self.card_count.value()
        full_prompt += (
            f"\n\nPedido do usuário:\n{prompt}"
            f"\n\nGere exatamente {requested_count} cartões no JSON final. "
            "Não gere menos nem mais cartões."
        )
        model = self.active_model or config.get("model", "gemini-3.8-flash")
        interaction_id = self.previous_interaction_id
        generation = self.conversation_generation
        mw.taskman.with_progress(
            lambda: create_interaction(
                api_key=config["api_key"],
                model=model,
                prompt=full_prompt,
                previous_interaction_id=interaction_id,
            ),
            lambda future: self.on_gemini_done(future, generation, requested_count),
            parent=self,
            label="Consultando o Gemini…",
            immediate=True,
            uses_collection=False,
        )

    def on_gemini_done(
        self, future: Future[GeminiReply], generation: int, requested_count: int
    ) -> None:
        self.send_button.setEnabled(True)
        if generation != self.conversation_generation:
            return
        try:
            reply = future.result()
        except GeminiError as exc:
            showWarning(str(exc), parent=self)
            return
        except Exception as exc:
            showWarning(f"Erro inesperado ao consultar o Gemini: {exc}", parent=self)
            return
        self.previous_interaction_id = reply.interaction_id or self.previous_interaction_id
        previous_model = self.active_model or _config().get("model", "gemini-3.8-flash")
        self.active_model = reply.model
        if reply.model != previous_model:
            self.append_chat("Sistema", f"O modelo {previous_model} estava cheio; resposta gerada por {reply.model}.")
        self.append_chat("Gemini", reply.text)
        self.extract_cards(reply.text, requested_count)

    def extract_cards(self, raw: str, expected: int) -> None:
        cards = None
        decoder = json.JSONDecoder()
        for index, char in enumerate(raw):
            if char != "{":
                continue
            try:
                payload, _ = decoder.raw_decode(raw[index:])
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict) and isinstance(payload.get("cards"), list):
                cards = payload["cards"]
                break
        if cards is None:
            showWarning("Não foi possível identificar cartões válidos na resposta do Gemini. Peça para gerar novamente.", parent=self)
            return
        valid_cards = []
        for card in cards:
            if not isinstance(card, dict):
                continue
            front, back = str(card.get("front", "")).strip(), str(card.get("back", "")).strip()
            if not front or not back:
                continue
            tags = card.get("tags", [])
            if not isinstance(tags, list):
                tags = []
            valid_cards.append((front, back, " ".join(str(tag) for tag in tags)))
        for front, back, tags in valid_cards:
            row = self.cards.rowCount()
            self.cards.insertRow(row)
            checkbox = QTableWidgetItem()
            checkbox.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            checkbox.setCheckState(Qt.CheckState.Checked)
            self.cards.setItem(row, 0, checkbox)
            for column, value in enumerate((front, back, tags), start=1):
                self.cards.setItem(row, column, QTableWidgetItem(value))
        actual = len(valid_cards)
        if actual != expected:
            showWarning(
                f"O Gemini retornou {actual} cartão(ões), mas foram solicitados {expected}. "
                "Peça para gerar novamente antes de inserir.",
                parent=self,
            )

    def clear_cards(self) -> None:
        """Clear the editable preview only; notes already added to Anki remain intact."""
        self.cards.setRowCount(0)

    def insert_cards(self) -> None:
        selected = [
            row for row in range(self.cards.rowCount())
            if self.cards.item(row, 0).checkState() == Qt.CheckState.Checked
        ]
        if not selected:
            showWarning("Selecione ao menos um cartão para inserir.", parent=self)
            return
        deck_name, note_type_name = self.deck.currentText(), self.note_type.currentText()
        config = _config()
        config.update(
            {
                "deck_name": deck_name,
                "note_type": note_type_name,
                "card_count": self.card_count.value(),
            }
        )
        _save_config(config)
        notetype = mw.col.models.by_name(note_type_name)
        if not notetype or len(notetype["flds"]) < 2:
            showWarning("Escolha um tipo de nota com pelo menos dois campos.", parent=self)
            return
        deck_id = mw.col.decks.id_for_name(deck_name)
        if deck_id is None:
            showWarning("O baralho escolhido não existe mais. Atualize a lista e tente novamente.", parent=self)
            return
        notes = []
        for row in selected:
            note = mw.col.new_note(notetype)
            note.fields[0] = self.cards.item(row, 1).text()
            note.fields[1] = self.cards.item(row, 2).text()
            note.tags = self.cards.item(row, 3).text().split()
            notes.append(note)
        self.insert_next(notes, deck_id, 0)

    def insert_next(self, notes: list[Any], deck_id: Any, position: int) -> None:
        if position == len(notes):
            showInfo(f"{len(notes)} cartão(ões) inserido(s) no Anki.", parent=self)
            return
        add_note(parent=self, note=notes[position], target_deck_id=deck_id).success(
            lambda _: self.insert_next(notes, deck_id, position + 1)
        ).run_in_background()


_dialog: GeminiFlashcardsDialog | None = None


def show_dialog() -> None:
    global _dialog
    if _dialog is None:
        _dialog = GeminiFlashcardsDialog(mw)
    _dialog.reload_choices()
    _dialog.show()
    _dialog.raise_()
    _dialog.activateWindow()


def _add_menu_action() -> None:
    action = mw.form.menuTools.addAction("Gemini Flashcards…")
    action.triggered.connect(show_dialog)


_add_menu_action()
