import json,time,unittest
from unittest.mock import patch
from dreamer import card_custody
from dreamer.service import Dreamer
from dreamer.store import Refusal
import test_card_custody


class CardPublicationTests(unittest.TestCase):
    def setUp(self):
        test_card_custody.CardCustodyTests.setUp(self)
        self.pc={'files':{},'actions':['stage','send'],'reason':'Synthetic owner scope'}
        p=patch('dreamer.card_custody.publication_configuration',return_value=self.pc)
        p.start();self.addCleanup(p.stop)

    def call(self,action,key,state='not_staged',prior=0):
        report={'ok':True,'exists':True,'receipt':{'cardId':'native'},'source':self.source,'action':action,
                'publication':{'state':state,'precedingUnacknowledged':prior,'eventId':'exact-event','eventDigest':'exact-digest','durableAcknowledgement':state=='acknowledged'}}
        with patch('dreamer.card_custody.invoke',return_value=report):
            return card_custody.operate(self.app,{'run_id':self.rid,'source':self.source,'action':action},key)

    def test_stage_then_exact_send_and_queue_receipt(self):
        self.call('check','pub-check');self.call('stage','pub-stage','pending')
        with self.assertRaises(Refusal):self.call('send','pub-no-fresh','acknowledged')
        self.call('check','pub-staged-check','pending');result=self.call('send','pub-send','acknowledged')
        with patch('dreamer.card_custody.invoke',side_effect=AssertionError('replayed')):
            self.assertEqual(self.call('send','pub-send','acknowledged'),result)
        entry=self.app.run(self.rid)['units'][0]['result']['custody'][self.source['id']]
        self.assertEqual([x['action'] for x in entry['publication_attempts']],['stage','send'])
        self.assertEqual(entry['attempts'],[])
        self.assertTrue(self.app.queue()['items'][0]['body']['custody_receipt']['publication']['durableAcknowledgement'])

    def test_backlog_pause_registration_and_expiry_do_not_dispatch(self):
        self.call('check','pub-blocked-check','pending',1435)
        with self.assertRaises(Refusal) as caught:self.call('send','pub-blocked-send')
        self.assertEqual(caught.exception.code,'publication_order_held')
        self.call('check','pub-clear-check')
        with patch('dreamer.card_custody.publication_configuration',side_effect=Refusal('publication_held','Owner gate')):
            with self.assertRaises(Refusal):self.call('stage','pub-native-gate')
        with patch('dreamer.card_custody.time.time',return_value=time.time()+90000):
            with self.assertRaises(Refusal):self.call('stage','pub-expired')
        from test_queue_control import decide
        decide(self.app,'pause','pub-queue-pause')
        with self.assertRaises(Refusal):self.call('stage','pub-paused')
        self.assertEqual(self.call('check','pub-paused-read')['state'],'origin_verified')

    def test_uncertain_stage_and_send_require_readback_keep_attempts(self):
        base=time.time();self.call('check','pub-before-loss')
        for i,action in enumerate(['stage','send']):
            with patch('dreamer.card_custody.time.time',return_value=base+i*80):
                if i:self.call('check','pub-between','pending')
                with patch('dreamer.card_custody.invoke',side_effect=SystemExit(73)):
                    with self.assertRaises(SystemExit):card_custody.operate(self.app,{'run_id':self.rid,'source':self.source,'action':action},'pub-lost-'+action)
            self.app=Dreamer(self.data)
        with patch('dreamer.card_custody.time.time',return_value=base+160):
            with self.assertRaises(Refusal):self.call('send','pub-no-blind-retry')
            self.call('check','pub-final-reconcile','acknowledged')
        e=self.app.run(self.rid)['units'][0]['result']['custody'][self.source['id']]
        self.assertEqual(len(e['publication_attempts']),2);self.assertTrue(self.app.store.verify_history()['ok'])
