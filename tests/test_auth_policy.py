from email.message import Message
from types import SimpleNamespace
import time
import unittest
from dreamer.server import Handler
from dreamer.store import Refusal


class AuthPolicyTests(unittest.TestCase):
    def test_expired_session_refuses_before_dispatch_and_valid_session_requires_csrf(self):
        handler=Handler.__new__(Handler)
        handler.server=SimpleNamespace(token='private-fixture-token',origin='http://127.0.0.1:8824',sessions={'expired':time.monotonic()-1,'valid':time.monotonic()+100})
        handler.headers=Message();handler.headers['Cookie']='hapa_dreamer=expired'
        with self.assertRaises(Refusal) as error:handler.authenticate(mutation=True)
        self.assertEqual(error.exception.code,'auth_required')
        handler.headers.replace_header('Cookie','hapa_dreamer=valid')
        with self.assertRaises(Refusal) as error:handler.authenticate(mutation=True)
        self.assertEqual(error.exception.code,'csrf_rejected')
        handler.headers['Origin']=handler.server.origin;handler.headers['Sec-Fetch-Site']='same-origin';handler.headers['X-Hapa-Intent']='dreamer-ui'
        handler.authenticate(mutation=True)
