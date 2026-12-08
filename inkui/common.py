"""Strict JSON and stable local fingerprints (not Kristal semantic identities)."""
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile


class InkuiError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InkuiError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def digest(value):
    return "sha256:" + hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def bytes_digest(value):
    return "sha256:" + hashlib.sha256(value).hexdigest()


def loads(text):
    def pairs(entries):
        out = {}
        for key, value in entries:
            require(key not in out, f"Clé JSON dupliquée : {key}")
            out[key] = value
        return out

    def invalid(value):
        raise InkuiError(f"Nombre JSON non fini : {value}")

    def finite_float(value):
        result = float(value)
        require(math.isfinite(result), "Nombre JSON hors limites")
        return result

    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid, parse_float=finite_float)
    except (ValueError, TypeError) as exc:
        raise InkuiError(str(exc)) from exc


def read_json(path):
    return loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".inkui-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
