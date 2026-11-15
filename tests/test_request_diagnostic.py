import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from dreamer.server import Handler


class RequestDiagnosticTests(unittest.TestCase):
    def test_latest_error_omits_exception_text_and_request_secrets(self):
        with TemporaryDirectory() as directory:
            handler=object.__new__(Handler)
            handler.server=SimpleNamespace(app=SimpleNamespace(store=SimpleNamespace(root=Path(directory))))
            handler.path='/v1/dreamer/agent-work/submit?secret=never-persist-this'
            replies=[]
            handler.respond=lambda *args:replies.append(args)
            def fail():raise RuntimeError('sensitive-content-must-not-be-recorded')
            handler.host_gate=fail
            handler.handle_request(True)
            handler.handle_request(True)
            files=list(Path(directory).iterdir())
            self.assertEqual([p.name for p in files],['last-request-error.json'])
            raw=files[0].read_text();report=json.loads(raw)
            self.assertNotIn('sensitive-content',raw)
            self.assertNotIn('never-persist-this',raw)
            self.assertEqual(report['type'],'RuntimeError')
            self.assertEqual(files[0].stat().st_mode & 0o777,0o600)
            self.assertLess(len(raw.encode()),8192)
            self.assertEqual(replies[-1][0],503)
