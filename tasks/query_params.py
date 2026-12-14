from django.utils.dateparse import parse_date


class QueryParamError(ValueError):
    """Некорректное значение query-параметра."""


def _clean(params, name):
    value = params.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def choice_param(params, name, allowed, default=None):
    value = _clean(params, name)
    if value is None:
        return default
    if value not in allowed:
        raise QueryParamError(
            f"Недопустимое значение параметра '{name}': {value!r}. "
            f"Допустимо: {', '.join(sorted(allowed))}"
        )
    return value


def int_param(params, name, default=None, min_value=None, max_value=None):
    value = _clean(params, name)
    if value is None:
        return default
    try:
        number = int(value)
    except ValueError:
        raise QueryParamError(f"Параметр '{name}' должен быть целым числом")
    if min_value is not None and number < min_value:
        raise QueryParamError(
            f"Параметр '{name}' должен быть не меньше {min_value}"
        )
    if max_value is not None and number > max_value:
        raise QueryParamError(
            f"Параметр '{name}' должен быть не больше {max_value}"
        )
    return number


def bool_param(params, name, default=None):
    value = _clean(params, name)
    if value is None:
        return default
    lowered = value.lower()
    if lowered in ("true", "1", "yes"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise QueryParamError(f"Параметр '{name}' должен быть true или false")


def date_param(params, name, default=None):
    value = _clean(params, name)
    if value is None:
        return default
    parsed = parse_date(value)
    if parsed is None:
        raise QueryParamError(
            f"Параметр '{name}': ожидается дата в формате YYYY-MM-DD"
        )
    return parsed


def text_param(params, name, max_length=None):
    value = _clean(params, name)
    if value is not None and max_length is not None and len(value) > max_length:
        raise QueryParamError(
            f"Параметр '{name}' длиннее {max_length} символов"
        )
    return value


def ordering_param(params, name, allowed, default):
    value = _clean(params, name)
    if value is None:
        return [default]
    fields = [part.strip() for part in value.split(",") if part.strip()]
    if not fields or any(field not in allowed for field in fields):
        raise QueryParamError(f"Недопустимое поле сортировки в параметре '{name}'")
    return fields
