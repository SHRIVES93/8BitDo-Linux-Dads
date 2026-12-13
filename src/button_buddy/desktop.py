"""Quote one executable path for a freedesktop Exec field."""


def desktop_arg(path):
    value = str(path).replace("%", "%%")
    if any(ch in value for ch in "\n\r\0"):
        raise ValueError("Invalid character in the desktop executable path.")
    value = "".join("\\" + c if c in '"$\\' + chr(96) else c for c in value)
    return '"' + value.replace("\\", "\\\\") + '"'
