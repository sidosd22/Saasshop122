"""
Localize message boxes for legacy literal (French) strings.

Many views pass literal French text to QMessageBox. Routing the text and title
of each call through the translator lets Arabic and English users see the
catalog translation when one exists, and the original text otherwise.
"""
from PySide6.QtWidgets import QMessageBox

_INSTALLED = False
_MESSAGE_METHODS = ("warning", "critical", "information", "question")


def install(translator) -> None:
    """Wrap the static QMessageBox helpers once, using the given translator."""
    global _INSTALLED
    if _INSTALLED:
        return

    def _localize(args, kwargs):
        args = list(args)
        # Static signature: (parent, title, text, ...). Only positional strings
        # at index 1 and 2 are user-facing copy.
        for index in (1, 2):
            if len(args) > index and isinstance(args[index], str):
                args[index] = translator.translate_text(args[index])
        for key in ("title", "text"):
            if isinstance(kwargs.get(key), str):
                kwargs[key] = translator.translate_text(kwargs[key])
        return args, kwargs

    for name in _MESSAGE_METHODS:
        original = getattr(QMessageBox, name)

        def make_wrapper(orig):
            def wrapper(*args, **kwargs):
                new_args, new_kwargs = _localize(args, kwargs)
                return orig(*new_args, **new_kwargs)
            return staticmethod(wrapper)

        setattr(QMessageBox, name, make_wrapper(original))
    _INSTALLED = True
