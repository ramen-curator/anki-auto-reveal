import json
import os
from typing import Any, Dict, List, Optional

from aqt import gui_hooks, mw
from aqt.qt import (
    QApplication,
    QCheckBox,
    QDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QTimer,
    QVBoxLayout,
)

LONGFORM_TAG = "longform"

DEFAULT_CONFIG: Dict[str, Any] = {
    "allowed_models": [],
    "allowed_decks": [],
    "delay_seconds": 7,
    "enabled": True,
}

_config_cache: Optional[Dict[str, Any]] = None
_timer: Optional[QTimer] = None
_timer_generation: int = 0


def get_config_path() -> Optional[str]:
    if not mw or not mw.pm:
        return None
    profile_folder = mw.pm.profileFolder()
    if not profile_folder:
        return None
    return os.path.join(profile_folder, "auto_reveal", "config.json")


def load_config() -> Dict[str, Any]:
    config = DEFAULT_CONFIG.copy()
    path = get_config_path()
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                config.update(saved)
        except Exception:
            pass
    return config


def save_config(config: Dict[str, Any]) -> None:
    path = get_config_path()
    if not path:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def get_config() -> Dict[str, Any]:
    global _config_cache
    if _config_cache is None:
        _config_cache = load_config()
    return _config_cache


def invalidate_config_cache() -> None:
    global _config_cache
    _config_cache = None


def cancel_timer(*_args: Any, **_kwargs: Any) -> None:
    global _timer, _timer_generation
    _timer_generation += 1
    if _timer is not None:
        try:
            _timer.stop()
            _timer.deleteLater()
        except RuntimeError:
            pass
        _timer = None


def _matches_deck(deck_names: List[str], allowed_decks: List[str]) -> bool:
    if not allowed_decks:
        return True
    for deck_name in deck_names:
        for allowed in allowed_decks:
            if deck_name == allowed or deck_name.startswith(f"{allowed}::"):
                return True
    return False


def _get_card_deck_names(card: Any) -> List[str]:
    names: List[str] = []
    if not mw or not mw.col:
        return names
    for did in (getattr(card, "did", 0), getattr(card, "odid", 0)):
        if did:
            try:
                name = mw.col.decks.name(did)
                if name and name not in names:
                    names.append(name)
            except Exception:
                pass
    return names


def _get_note_model_name(note: Any) -> str:
    try:
        model = note.note_type() if hasattr(note, "note_type") else note.model()
        return model.get("name", "") if isinstance(model, dict) else ""
    except Exception:
        return ""


def _has_longform_tag(note: Any) -> bool:
    if hasattr(note, "has_tag"):
        return bool(note.has_tag(LONGFORM_TAG))
    return any(tag.lower() == LONGFORM_TAG for tag in getattr(note, "tags", []))


def on_show_question(card: Any) -> None:
    global _timer

    cancel_timer()

    if not card or not mw or not mw.col:
        return

    config = get_config()
    if not config.get("enabled", True):
        return

    note = card.note()
    model_name = _get_note_model_name(note)
    deck_names = _get_card_deck_names(card)

    allowed_models = [
        m.strip()
        for m in config.get("allowed_models", [])
        if isinstance(m, str) and m.strip()
    ]
    allowed_decks = [
        d.strip()
        for d in config.get("allowed_decks", [])
        if isinstance(d, str) and d.strip()
    ]

    if allowed_models and model_name not in allowed_models:
        return
    if not _matches_deck(deck_names, allowed_decks):
        return

    try:
        delay_seconds = max(1.0, float(config.get("delay_seconds", 7)))
    except (TypeError, ValueError):
        delay_seconds = 7.0

    if _has_longform_tag(note):
        delay_seconds *= 2.0

    delay_ms = int(round(delay_seconds * 1000))
    expected_card_id = card.id
    generation = _timer_generation

    timer = QTimer(mw)
    timer.setSingleShot(True)

    def flip_if_still_valid() -> None:
        if generation != _timer_generation:
            return
        if not mw or mw.state != "review" or not mw.reviewer:
            return
        if mw.reviewer.state != "question":
            return
        current_card = mw.reviewer.card
        if not current_card or current_card.id != expected_card_id:
            return
        if QApplication.activeModalWidget() is not None:
            return
        mw.reviewer._showAnswer()

    timer.timeout.connect(flip_if_still_valid)
    timer.start(delay_ms)
    _timer = timer


def on_profile_will_close() -> None:
    cancel_timer()
    invalidate_config_cache()


class SettingsDialog(QDialog):
    def __init__(self, parent: Any = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Auto Reveal Settings")
        self.setMinimumWidth(440)

        config = get_config()
        layout = QVBoxLayout()

        self.label_models = QLabel(
            "Allowed note types (comma-separated, leave blank for all):"
        )
        layout.addWidget(self.label_models)

        self.input_models = QLineEdit()
        self.input_models.setPlaceholderText(
            "e.g., Basic, Cloze (leave blank for all note types)"
        )
        self.input_models.setText(", ".join(config.get("allowed_models", [])))
        layout.addWidget(self.input_models)

        self.label_deck = QLabel(
            "Allowed deck names (comma-separated, includes subdecks, leave blank for all):"
        )
        layout.addWidget(self.label_deck)

        self.input_deck = QLineEdit()
        self.input_deck.setPlaceholderText(
            "e.g., Japanese, English::Vocab (leave blank for all decks)"
        )
        self.input_deck.setText(", ".join(config.get("allowed_decks", [])))
        layout.addWidget(self.input_deck)

        self.label_delay = QLabel("Auto reveal delay (seconds, min 1):")
        layout.addWidget(self.label_delay)

        self.input_delay = QLineEdit()
        self.input_delay.setText(str(config.get("delay_seconds", 7)))
        layout.addWidget(self.input_delay)

        self.toggle_enabled = QCheckBox("Enable Auto Reveal")
        self.toggle_enabled.setChecked(bool(config.get("enabled", True)))
        layout.addWidget(self.toggle_enabled)

        self.save_button = QPushButton("Save Settings")
        self.save_button.clicked.connect(self.save)
        layout.addWidget(self.save_button)

        self.setLayout(layout)

    def save(self) -> None:
        models = [m.strip() for m in self.input_models.text().split(",") if m.strip()]
        decks = [d.strip() for d in self.input_deck.text().split(",") if d.strip()]
        try:
            raw_delay = max(1.0, float(self.input_delay.text().strip()))
            delay: Any = (
                int(raw_delay) if raw_delay.is_integer() else round(raw_delay, 2)
            )
        except (TypeError, ValueError):
            delay = 7

        config = get_config().copy()
        config["allowed_models"] = models
        config["allowed_decks"] = decks
        config["delay_seconds"] = delay
        config["enabled"] = self.toggle_enabled.isChecked()

        save_config(config)
        invalidate_config_cache()
        cancel_timer()
        self.accept()


def open_settings() -> None:
    dialog = SettingsDialog(mw)
    if hasattr(dialog, "exec"):
        dialog.exec()
    else:
        dialog.exec_()


def init_addon() -> None:
    gui_hooks.reviewer_did_show_question.append(on_show_question)
    gui_hooks.reviewer_did_show_answer.append(cancel_timer)
    gui_hooks.reviewer_will_end.append(cancel_timer)
    gui_hooks.state_will_change.append(cancel_timer)
    gui_hooks.profile_will_close.append(on_profile_will_close)

    action = mw.form.menuTools.addAction("Auto Reveal Settings")
    action.triggered.connect(open_settings)


init_addon()