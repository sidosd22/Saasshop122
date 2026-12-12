"""Startup order for a new customer: the activation screen must come before the login."""
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.main import ensure_licence_before_login
from frigo_gestion_pro.app.ui.license_view import ACTIVATION_SUCCESS_MESSAGE


def test_licensed_machine_does_not_show_the_activation_screen():
    shown = []

    assert ensure_licence_before_login(lambda: True, lambda: shown.append(True)) is True
    assert shown == []


def test_activation_screen_is_shown_once_and_startup_continues_after_activation():
    state = {"licensed": False, "shown": 0}

    def show_activation():
        state["shown"] += 1
        state["licensed"] = True  # the customer pastes a valid key

    assert ensure_licence_before_login(lambda: state["licensed"], show_activation) is True
    assert state["shown"] == 1


def test_startup_stops_when_the_activation_screen_is_closed_without_a_key():
    shown = []

    assert ensure_licence_before_login(lambda: False, lambda: shown.append(True)) is False
    assert shown == [True]


def test_activation_success_message_is_filled_in_every_language():
    translator = get_translator()
    previous_language = translator.get_language()
    try:
        for language in ("fr", "ar", "en"):
            translator.set_language(language)
            template = translator.get(ACTIVATION_SUCCESS_MESSAGE)
            assert "{edition}" in template and "{company}" in template, language
            message = translator.get(ACTIVATION_SUCCESS_MESSAGE, edition="Pro", company="Acme SARL")
            assert "{" not in message and "}" not in message, language
            assert "Pro" in message and "Acme SARL" in message, language
    finally:
        translator.set_language(previous_language)


def test_activation_screen_texts_are_translated_to_arabic_and_english():
    translator = get_translator()
    previous_language = translator.get_language()
    french_texts = (
        "Licence requise",
        "Fermer",
        "Identification machine matérielle, activation cryptographique Ed25519 et statut de licence",
        "Aucune licence valide n'est activée. Veuillez activer votre licence pour utiliser FrigoManager.",
    )
    try:
        for language in ("ar", "en"):
            translator.set_language(language)
            for french in french_texts:
                assert translator.translate_text(french) != french, (language, french)
    finally:
        translator.set_language(previous_language)
