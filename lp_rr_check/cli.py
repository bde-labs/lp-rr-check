import os
import sys


def ascii_digit(char: str) -> bool:
    return '0' <= char <= '9'


def ascii_letter(char: str) -> bool:
    return 'a' <= char <= 'z' or 'A' <= char <= 'Z'


def tokens(line: str) -> list:
    result = []
    token = ''
    quoted = False
    escaped = False
    for char in line:
        if escaped:
            token += char
            escaped = False
        elif char == '\\':
            token += char
            escaped = True
        elif char == '"':
            token += char
            quoted = not quoted
        elif char in ' \t' and not quoted:
            if token:
                result.append(token)
                token = ''
        else:
            token += char
    if token:
        result.append(token)
    return result


def name_value(token: str) -> object:
    labels = []
    label = []
    quoted = False
    i = 0
    while i < len(token):
        char = token[i]
        if char == '"':
            quoted = not quoted
        elif char == '\\':
            i += 1
            if i == len(token):
                return None
            char = token[i]
            if ascii_digit(char):
                digits = token[i:i + 3]
                if len(digits) != 3 or not all(ascii_digit(c) for c in digits):
                    return None
                value = int(digits)
                if value > 255:
                    return None
                label.append(value)
                i += 2
            else:
                if ord(char) > 127:
                    return None
                label.append(ord(char))
        elif char == '.' and not quoted:
            if not label or len(label) > 63:
                return None
            labels.append(label)
            label = []
        else:
            if ord(char) > 127 or ord(char) < 32 or ord(char) == 127:
                return None
            label.append(ord(char))
        i += 1
    if quoted or label or not labels or token[-1] != '.':
        return None
    if 1 + sum(len(part) + 1 for part in labels) > 255:
        return None
    rendered = []
    for part in labels:
        text = ''
        for value in part:
            char = chr(value)
            if ascii_letter(char) or ascii_digit(char) or char in '-_':
                text += char
            else:
                text += '\\%03d' % value
        rendered.append(text)
    return '.'.join(rendered) + '.'


def evaluate(data: bytes) -> str:
    if len(data) > 2048:
        return 'error too-large\n'
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return 'error bad-encoding\n'
    if '\x00' in line:
        return 'error bad-encoding\n'
    if '\r' in line or line.count('\n') > 1 or ('\n' in line and not line.endswith('\n')):
        return 'error extra-line\n'
    if line.endswith('\n'):
        line = line[:-1]
    if any(c in line for c in '();') or '\\#' in line:
        return 'error bad-shape\n'
    parts = tokens(line)
    if parts and all(ascii_letter(c) or ascii_digit(c) for c in parts[0]) and any(ascii_letter(c) for c in parts[0]):
        if parts[0].lower() != 'lp':
            return 'error bad-type\n'
        parts = parts[1:]
    if len(parts) != 2:
        return 'error bad-shape\n'
    preference, name = parts
    if len(preference) > 5 or not preference or not all(ascii_digit(c) for c in preference):
        return 'error bad-preference\n'
    value = int(preference)
    if value > 65535:
        return 'error bad-preference\n'
    result = name_value(name)
    if result is None:
        return 'error bad-name\n'
    return 'preference: %d\nname: %s\n' % (value, result)


def main(argv: list = None, opener: type(os.open) = os.open,
         reader: type(os.read) = os.read, closer: type(os.close) = os.close) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ('--help', '-h'):
        sys.stdout.write('usage: lp-rr-check <file>\n')
        return 0
    if len(argv) != 1 or not argv[0] or argv[0].startswith('-') or any(c in argv[0] for c in '\n\r\x00'):
        sys.stderr.write('lp-rr-check: usage error\n')
        return 2
    try:
        fd = opener(argv[0], os.O_RDONLY)
        try:
            data = reader(fd, 2049)
        finally:
            closer(fd)
    except OSError:
        sys.stderr.write('lp-rr-check: unreadable\n')
        return 2
    result = evaluate(data)
    sys.stdout.write(result)
    return 1 if result.startswith('error ') else 0


if __name__ == '__main__':
    raise SystemExit(main())
