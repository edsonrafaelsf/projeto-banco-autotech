import re

from flask import request


class APIError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def json_object():
    value = request.get_json(silent=True)
    if not isinstance(value, dict):
        raise APIError("Envie um objeto JSON válido.")
    return value


def text(value, field, minimum=1, maximum=500):
    if not isinstance(value, str):
        raise APIError("Informe %s." % field)
    value = value.strip()
    if len(value) < minimum or len(value) > maximum:
        raise APIError("%s deve ter entre %d e %d caracteres." % (field.capitalize(), minimum, maximum))
    return value


def email_address(value):
    address = text(value, "um e-mail válido", 3, 254).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", address):
        raise APIError("Informe um e-mail válido.")
    return address


def password(value):
    if not isinstance(value, str) or len(value) < 8:
        raise APIError("A senha deve ter no mínimo 8 caracteres.")
    return value


def positive_integer(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise APIError("%s deve ser um inteiro maior que zero." % field.capitalize())
    return value


def optional_phone(value):
    if value is None:
        return None
    phone = text(value, "um telefone válido", 1, 30)
    if not re.fullmatch(r"[0-9+().\-\s]+", phone):
        raise APIError("Informe um telefone válido com até 30 caracteres.")
    return phone
