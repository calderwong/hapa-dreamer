import json,time,unittest
from datetime import datetime,timezone
from unittest.mock import patch
from dreamer import card_custody
from dreamer.service import Dreamer
from dreamer.store import Refusal
import test_card_publication


class PublicationAuthorizationTests(unittest.TestCase):
    setUp=test_card_publication.CardPublicationTests.setUp
    call=test_card_publication.CardPublicationTests.call

    def grant(self,key,action='stage',**extra):
        p={'run_id':self.rid,'source':self.source,'action':'authorize_publication','publication_action':action,
           'actor':'Fixture operator','reason':'Explicit one-attempt synthetic owner scope',
           'deadline':datetime.fromtimestamp(time.time()+3600,timezone.utc).isoformat(),**extra}
        return card_custody.operate(self.app,p,key)

    def entry(self):return self.app.run(self.rid)['units'][0]['result']['custody'][self.source['id']]

    def test_expired_import_stays_expired_separate_stage_is_one_attempt(self):
        manifest=self.app.run(self.rid)['manifest'];future=time.time()+90000
        with patch('dreamer.card_custody.time.time',return_value=future):
            self.call('check','auth-origin')
            with self.assertRaises(Refusal):self.call('stage','auth-expired-import')
            before=self.app.queue()['items']
            with patch('dreamer.card_custody.invoke',side_effect=AssertionError('Authorization dispatched')):
                result=self.grant('auth-one')
                self.assertEqual(self.grant('auth-one'),result)
            self.assertEqual(self.app.run(self.rid)['manifest'],manifest)
            self.assertEqual(self.app.queue()['items'],before)
            self.call('stage','auth-stage','pending')
            self.app=Dreamer(self.data)
            e=self.entry();self.assertEqual(e['publication_authorizations'][0]['consumed'],1)
            self.assertEqual(e['publication_attempts'][0]['authorization_id'],result['authorization']['id'])
            self.call('check','auth-staged','pending')
            with self.assertRaises(Refusal) as caught:self.call('send','auth-no-send')
            self.assertEqual(caught.exception.code,'publication_authorization_exhausted')
            self.assertEqual(self.app.run(self.rid)['manifest'],manifest)

    def test_revocation_owner_change_queue_pause_and_limits(self):
        self.call('check','auth-gates-origin')
        with self.assertRaises(Refusal):self.grant('auth-no-zone',deadline='2026-11-06T12:00:00')
        with self.assertRaises(Refusal):self.grant('auth-other-source',source={**self.source,'revision':2})
        first=self.grant('auth-gates-first')
        with self.assertRaises(Refusal):self.grant('auth-no-overlap')
        with patch('dreamer.card_custody.publication_configuration',return_value={**self.pc,'reason':'Changed route'}):
            with self.assertRaises(Refusal) as caught:self.call('stage','auth-drift')
            self.assertEqual(caught.exception.code,'publication_owner_changed')
        card_custody.operate(self.app,{'run_id':self.rid,'source':self.source,'action':'revoke_publication','authorization_id':first['authorization']['id'],'actor':'Second operator','reason':'Withdraw this exact grant'},'auth-revoke')
        self.app=Dreamer(self.data)
        with self.assertRaises(Refusal) as caught:self.call('stage','auth-revoked')
        self.assertEqual(caught.exception.code,'publication_authorization_exhausted')
        from test_queue_control import decide
        decide(self.app,'pause','auth-pause')
        with self.assertRaises(Refusal):self.grant('auth-paused')
        self.assertEqual(self.entry()['publication_authorizations'][0]['consumed'],0)
        self.assertEqual(self.entry().get('publication_attempts',[]),[])

    def test_two_lost_results_retain_explicit_grants_and_lifetime_attempts(self):
        base=time.time()+90000
        for i,action in enumerate(['stage','send']):
            with patch('dreamer.card_custody.time.time',return_value=base+i*80):
                self.call('check','auth-loss-check-'+action,'not_staged' if i==0 else 'pending')
                self.grant('auth-loss-grant-'+action,action)
                with patch('dreamer.card_custody.invoke',side_effect=SystemExit(73)):
                    with self.assertRaises(SystemExit):card_custody.operate(self.app,{'run_id':self.rid,'source':self.source,'action':action},'auth-loss-'+action)
            self.app=Dreamer(self.data)
        with patch('dreamer.card_custody.time.time',return_value=base+160):
            self.call('check','auth-loss-reconciled','acknowledged')
        e=self.entry();self.assertEqual([a['consumed'] for a in e['publication_authorizations']],[1,1]);self.assertEqual(len(e['publication_attempts']),2)
        self.assertEqual(e['checks'],3);self.assertTrue(self.app.store.verify_history()['ok'])

    def test_deadline_reserve_and_lifetime_cap_survive_new_grants(self):
        base=time.time()+90000
        with patch('dreamer.card_custody.time.time',return_value=base):
            self.call('check','auth-time-origin','pending');self.grant('auth-time-grant','send')
        with patch('dreamer.card_custody.time.time',return_value=base+3590):
            self.call('check','auth-time-last-check','pending')
            with self.assertRaises(Refusal) as caught:self.call('send','auth-too-late','pending')
            self.assertEqual(caught.exception.code,'publication_reserve_insufficient')
        with patch('dreamer.card_custody.time.time',return_value=base+3601):
            with self.assertRaises(Refusal) as caught:self.call('send','auth-expired','pending')
            self.assertEqual(caught.exception.code,'publication_authorization_exhausted')
            for i in range(3):
                self.call('check','auth-cap-check-'+str(i),'pending')
                self.grant('auth-cap-grant-'+str(i),'send')
                self.call('send','auth-cap-send-'+str(i),'pending')
            with self.assertRaises(Refusal) as caught:self.grant('auth-cap-fourth','send')
            self.assertEqual(caught.exception.code,'custody_budget_exhausted')
        self.assertEqual(len(self.entry()['publication_attempts']),3)
