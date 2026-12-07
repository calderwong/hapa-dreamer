'use strict';
// Calendar grouping sums actual captured events. It never invents missing days.
function metricBucket(day,period){
 const d=new Date(day+'T12:00:00Z');
 if(period==='week')d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);
 if(period==='month')d.setUTCDate(1);
 return d.toISOString().slice(0,10);
}
function metricSeries(rows,period){
 const buckets=new Map();
 for(const row of rows){const key=metricBucket(row.day,period);let b=buckets.get(key);if(!b){b={day:key,recorded_days:0};buckets.set(key,b);}b.recorded_days++;
  for(const [k,v] of Object.entries(row))if(typeof v==='number'&&!k.endsWith('_average'))b[k]=(b[k]||0)+v;
 }
 return [...buckets.values()].sort((a,b)=>a.day.localeCompare(b.day)).map(b=>({...b,
  input_average:b.conversation_turns?b.conversation_input_words/b.conversation_turns:null,
  ai_average:b.conversation_turns?b.conversation_ai_words/b.conversation_turns:null,
  human_average:b.human_turns?b.attributed_human_words/b.human_turns:null}));
}
if(typeof module!=='undefined')module.exports={metricBucket,metricSeries};

// Library inventory and source-date coverage are different populations. Never
// turn missing measurement data into zero, or sum overlapping parent records.
function libraryTelemetry(groups,edition,counts,today){
 const by=Object.fromEntries(groups.map(g=>[g.id,g]));
 const value=(id,key)=>by[id]?.metrics?.find(m=>m.key===key)?.value??null;
 const authored=counts?Object.fromEntries(['narrative_entry','chapter','book','volume','synopsis'].map(k=>[k,counts[k]??0])):null;
 const day=by.turns?.activity?.find(r=>r.day===today);
 return {by,authored,chapterEdition:edition||null,
  totals:{turns:value('turns','count'),chapters:value('chapters','count'),volumes:value('volumes','count'),entries:authored?.narrative_entry??null},
  words:{input:value('turns','conversation_input_words'),response:value('turns','conversation_ai_words'),chapters:value('chapters','words'),volumes:value('volumes','words')},
  conversations:value('turns','conversation_turns'),today:day||null,
  sourceRange:Object.fromEntries(['chapters','volumes'].map(id=>{const rows=by[id]?.content_history?.day||[];return[id,rows.length?[rows[0].day,rows.at(-1).day]:null];}))};
}
if(typeof module!=='undefined')module.exports.libraryTelemetry=libraryTelemetry;
