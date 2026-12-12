import json
import subprocess
import sys
import unittest

import lp_rr_check
from lp_rr_check import cli


class Stream:
    def __init__(self):
        self.value = ''

    def write(self, value):
        self.value += value


class Cases(unittest.TestCase):
    def test_file_cases(self):
        with open('tests/cases.json', encoding='utf-8') as source:
            cases = json.load(source)
        for case in cases:
            with self.subTest(name=case['name']):
                result = subprocess.run([sys.executable, '-B', '-m', 'lp_rr_check', 'samples/cases/' + case['name'] + '.txt'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (case['exit'], case['stdout'].encode(), case['stderr'].encode()))

    def test_memory_cases(self):
        base = b'LP 10 loc-a.sample.test.'
        cases = {
            'too-large': (b'A' * 2049, 'too-large'),
            'exact-cap': (b'A' * 2048, 'bad-type'),
            'too-large-nul': (b'A' * 2048 + b'\x00', 'too-large'),
            'nul-byte': (base + b'\x00\n', 'bad-encoding'),
            'bad-utf8': (b'\xff\x0a', 'bad-encoding'),
            'bad-utf8-with-cr': (b'\xff\x0d', 'bad-encoding'),
            'vt-glued': (b'LP 10\x0bloc-a.sample.test.\n', 'bad-shape'),
            'ff-glued': (b'LP 10\x0cloc-a.sample.test.\n', 'bad-shape'),
            'u2028-glued': ('LP 10\u2028loc-a.sample.test.\n'.encode(), 'bad-shape'),
            'vt-after-type': (b'LP\x0b10 loc-a.sample.test.\n', 'bad-preference'),
            'ff-after-type': (b'LP\x0c10 loc-a.sample.test.\n', 'bad-preference'),
            'crlf': (base + b'\r\n', 'extra-line'),
            'lone-cr': (b'\r', 'extra-line'),
            'mid-cr': (b'LP 10\r loc-a.sample.test.\n', 'extra-line'),
        }
        for name, (data, error) in cases.items():
            with self.subTest(name=name):
                stdout, stderr = Stream(), Stream()
                old_stdout, old_stderr = sys.stdout, sys.stderr
                try:
                    sys.stdout, sys.stderr = stdout, stderr
                    result = cli.main(['memory'], opener=lambda path, flags: 1, reader=lambda fd, size: data[:size], closer=lambda fd: None)
                finally:
                    sys.stdout, sys.stderr = old_stdout, old_stderr
                self.assertEqual((result, stdout.value, stderr.value), (1, 'error ' + error + '\n', ''))

    def test_cli_cases(self):
        for width in ('40', '80'):
            for arg in ('--help', '-h'):
                with self.subTest(name='help-columns', width=width, arg=arg):
                    env = {'COLUMNS': width}
                    result = subprocess.run([sys.executable, '-B', '-m', 'lp_rr_check', arg], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
                    self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'usage: lp-rr-check <file>\n', b''))
        cases = {'usage-none': [], 'usage-two': ['a', 'b'], 'usage-help-extra': ['--help', 'a'], 'usage-unknown': ['--nope'], 'usage-short-unknown': ['-x'], 'usage-empty': [''], 'usage-dash': ['-'], 'usage-newline': ['a\nb'], 'usage-cr': ['a\rb'], 'usage-nul': ['a\x00b']}
        for name, args in cases.items():
            with self.subTest(name=name):
                stdout, stderr = Stream(), Stream()
                old_stdout, old_stderr = sys.stdout, sys.stderr
                try:
                    sys.stdout, sys.stderr = stdout, stderr
                    result = cli.main(args)
                finally:
                    sys.stdout, sys.stderr = old_stdout, old_stderr
                self.assertEqual((result, stdout.value, stderr.value), (2, '', 'lp-rr-check: usage error\n'))
        for path in ('samples/missing-file', '.'):
            with self.subTest(name=path):
                result = subprocess.run([sys.executable, '-B', '-m', 'lp_rr_check', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'lp-rr-check: unreadable\n'))

    def test_modules(self):
        for module in ('lp_rr_check', 'lp_rr_check.cli'):
            for sample, code, output in (('clean', 0, b'preference: 10\nname: loc-a.sample.test.\n'), ('failing', 1, b'error bad-name\n')):
                with self.subTest(module=module, sample=sample):
                    result = subprocess.run([sys.executable, '-B', '-m', module, 'samples/' + sample + '.txt'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    self.assertEqual((result.returncode, result.stdout, result.stderr), (code, output, b''))

    def test_walk_git_dir(self):
        self.assertEqual(lp_rr_check.survey([('.git', True, False), ('file', False, False)]), [])
        for dirs, files in ((['__pycache__'], []), ([], ['__pycache__'])):
            script = ("import os\n"
                      "os.walk = lambda *args, **kwargs: [('.', %r, %r)]\n"
                      "os.path.isdir = lambda path: os.path.basename(path) in %r\n"
                      "source = open('check', encoding='utf-8').read()\n"
                      "exec(source.split(\"python3 -B - <<'PY'\\n\", 1)[1].split('\\nPY\\n', 1)[0])\n") % (dirs, files, dirs)
            result = subprocess.run([sys.executable, '-B', '-c', script], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b'', b'__pycache__ found\n'))

    def test_walk_git_symlink(self):
        with self.assertRaises(ValueError):
            lp_rr_check.survey([('.git', True, True), ('file', False, False)])


if __name__ == '__main__':
    unittest.main()
