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
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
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
        self.resize(900, 680)
        self.previous_interaction_id: str | None = None
        self.active_model: str | None = None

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

        layout.addWidget(QLabel("Conversa"))
        self.chat = QTextEdit()
        self.chat.setReadOnly(True)
        layout.addWidget(self.chat, 2)
        self.prompt = QTextEdit()
        self.prompt.setPlaceholderText("Ex.: Sobre fotossíntese, com perguntas objetivas.")
        self.prompt.setFixedHeight(90)
        layout.addWidget(self.prompt)
        send = QPushButton("Enviar ao Gemini")
        send.clicked.connect(self.send_prompt)
        layout.addWidget(send)
        self.send_button = send

        layout.addWidget(QLabel("Cartões gerados — revise antes de inserir"))
        self.cards = QTableWidget(0, 3)
        self.cards.setHorizontalHeaderLabels(["Frente", "Verso", "Tags (separadas por espaço)"])
        self.cards.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.cards.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(self.cards, 2)
        actions = QHBoxLayout()
        parse = QPushButton("Extrair cartões da resposta")
        parse.clicked.connect(self.extract_cards)
        clear = QPushButton("Limpar cartões gerados")
        clear.clicked.connect(self.clear_cards)
        insert = QPushButton("Inserir cartões selecionados")
        insert.clicked.connect(self.insert_cards)
        actions.addWidget(parse)
        actions.addWidget(clear)
        actions.addWidget(insert)
        layout.addLayout(actions)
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
        mw.taskman.with_progress(
            lambda: create_interaction(
                api_key=config["api_key"],
                model=model,
                prompt=full_prompt,
                previous_interaction_id=self.previous_interaction_id,
            ),
            self.on_gemini_done,
            parent=self,
            label="Consultando o Gemini…",
            immediate=True,
            uses_collection=False,
        )

    def on_gemini_done(self, future: Future[GeminiReply]) -> None:
        self.send_button.setEnabled(True)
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

    def extract_cards(self) -> None:
        raw = self.chat.toPlainText()
        start = raw.rfind('{"cards"')
        if start < 0:
            showWarning("Nenhum bloco de cartões JSON foi encontrado na última resposta.", parent=self)
            return
        try:
            payload = json.JSONDecoder().raw_decode(raw[start:])[0]
            cards = payload["cards"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            showWarning(f"Não foi possível ler os cartões gerados: {exc}", parent=self)
            return
        self.cards.setRowCount(0)
        for card in cards:
            front, back = str(card.get("front", "")).strip(), str(card.get("back", "")).strip()
            if not front or not back:
                continue
            row = self.cards.rowCount()
            self.cards.insertRow(row)
            tags = " ".join(str(tag) for tag in card.get("tags", []))
            for column, value in enumerate((front, back, tags)):
                self.cards.setItem(row, column, QTableWidgetItem(value))
        self.cards.selectAll()
        expected = self.card_count.value()
        actual = self.cards.rowCount()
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
        selected = sorted({index.row() for index in self.cards.selectedIndexes()})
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
            note.fields[0] = self.cards.item(row, 0).text()
            note.fields[1] = self.cards.item(row, 1).text()
            note.tags = self.cards.item(row, 2).text().split()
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
