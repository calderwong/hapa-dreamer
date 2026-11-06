"""Attribution-aware Turn metrics; native records are never deleted or rewritten."""
import re
from collections import Counter, defaultdict
from .metrics import dbread, path, day, words, result, metric
from .store import Refusal

VERSION='turn-attribution-v1'
# Exact observed runner commands, corroborated against the sealed Hermes sessions.
# Do not infer automation from repetition alone or classify every CLI input as a bot.
DISPATCHES={'work kanban task t_1fdec1ea','work kanban task t_59137dd2'}
CONTEXT_PREFIXES=('<environment_context','<developer_instructions','<recommended_plugins>',
                  '<in-app-browser-context','# In app browser:','# AGENTS.md','<skill>',
                  'The following new messages from the user and assistant were ',
                  'The assistant wants to run this command in the following ')

def attribution(source,native,prefix):
    text=prefix.lstrip()
    if text.startswith('<heartbeat>'):return 'automation','Harness heartbeat envelope'
    if text.startswith('<goal_context>'):return 'automation','Harness goal continuation'
    if text.startswith('<subagent_notification'):return 'automation','Agent notification envelope'
    if text.startswith('Automation:') and 'Automation ID:' in text:return 'automation','Named scheduled automation envelope'
    if source=='Hermes' and text.strip() in DISPATCHES:return 'automation','Verified repeated Hermes Kanban launcher command'
    if native=='injected_context' or text.startswith(CONTEXT_PREFIXES):return 'context','Injected harness or imported context'
    if native=='operator_attested_human_side':return 'human','Native operator-attested human attribution'
    return 'unresolved','User role without verified human or automation origin'


def collect(app):
    with dbread(path(app,'turns-ledger')) as db:
        edition=dict(db.execute('SELECT * FROM reading_editions ORDER BY created_at DESC LIMIT 1').fetchone())
        rows=db.execute('''SELECT u.ordinal,u.kind_ordinal,u.source,m.source_time,m.role,m.attribution,
          CASE WHEN m.role='user' THEN substr(m.body,1,512) END AS prefix,
          w.words,CASE WHEN w.words IS NULL THEN m.body ELSE NULL END AS missing_body
          FROM reading_units u JOIN reading_members r ON r.edition=u.edition AND r.unit_ordinal=u.ordinal
          JOIN corpus_messages m ON m.message_id=r.message_id
          LEFT JOIN corpus_text_weights w ON w.message_id=m.message_id
          WHERE u.edition=? AND u.kind='T' AND m.role IN ('user','assistant')
          ORDER BY u.ordinal,r.position''',(edition['edition'],))
        items={};missing_bytes=0
        for row in rows:
            item=items.setdefault(row['ordinal'],{'id':str(row['ordinal']),'turn':row['kind_ordinal'],'name':'Turn '+str(row['kind_ordinal']),'source':row['source'],'date':None,'input_words':0,'ai_words':0,'responses':0,'origin':'unresolved','origin_reason':'No input attribution available'})
            if row['role']=='user':
                if item['date'] is None:item['date']=day(row['source_time'])
                origin,reason=attribution(row['source'],row['attribution'],row['prefix'] or '')
                if item.get('_input_seen') and item['origin']!=origin:origin,reason='unresolved','Mixed input attribution in this Turn'
                item.update(origin=origin,origin_reason=reason,_input_seen=True)
            wc=row['words']
            if wc is None:
                text=row['missing_body'] or '';missing_bytes+=len(text.encode())
                if missing_bytes>96*1024*1024:raise Refusal('word_scan_limit','New message word counts exceed this refresh allowance; prior measurements retained.')
                wc=words(text)
            item['input_words' if row['role']=='user' else 'ai_words']+=wc
            if row['role']=='assistant':item['responses']+=1
    values=list(items.values());daily={};origins=Counter();reasons=Counter()
    for i in values:
        i.pop('_input_seen',None);origins[i['origin']]+=1;reasons[(i['origin'],i['origin_reason'])]+=1
        if not i['date']:continue
        bucket=daily.setdefault(i['date'],dict.fromkeys(['all_turns','conversation_turns','human_turns','unresolved_turns','automation_turns','context_turns','conversation_input_words','conversation_ai_words','attributed_human_words'],0))
        bucket['all_turns']+=1;bucket[i['origin']+'_turns']+=1
        if i['origin'] in ('human','unresolved'):
            bucket['conversation_turns']+=1;bucket['conversation_input_words']+=i['input_words'];bucket['conversation_ai_words']+=i['ai_words']
        if i['origin']=='human':bucket['attributed_human_words']+=i['input_words']
    conversation=[i for i in values if i['origin'] in ('human','unresolved')]
    return result([
        metric('conversation_turns','Conversation inputs (human + unresolved)',len(conversation)),
        metric('human_turns','Attributed human inputs',origins['human']),
        metric('unresolved_turns','Unresolved input origin',origins['unresolved']),
        metric('automation_turns','Automation inputs',origins['automation']),
        metric('context_turns','Harness / imported context',origins['context']),
        metric('count','All captured Turn records',len(values)),
        metric('conversation_input_words','Conversation input words',sum(i['input_words'] for i in conversation),'words'),
        metric('conversation_ai_words','Conversation response words',sum(i['ai_words'] for i in conversation),'words'),
        metric('attributed_human_words','Attributed human words',sum(i['input_words'] for i in values if i['origin']=='human'),'words'),
    ],values,[{'day':d,**v} for d,v in sorted(daily.items())],
      definition_version=VERSION,
      scope='Captured Ledger Turn records, separated by input origin. Conversation inputs include attributed humans and unresolved user-role inputs; they are not a verified human total. Automation and harness context remain counted and inspectable. Native records are unchanged.',
      source_at=edition['created_at'],
      coverage={'edition':edition['edition'],'undated':sum(i['date'] is None for i in values),'without_response':sum(not i['responses'] for i in values),'attribution':[{'origin':o,'reason':r,'count':n} for (o,r),n in sorted(reasons.items())]},
      activity_basis='Input message date, Pacific calendar day. Default: conversation inputs, with automation and harness context shown separately. Response words belong to the input date; unresolved origin is not proof of a human author.',
      columns=['turn','name','date','source','origin','origin_reason','input_words','ai_words','responses'])
