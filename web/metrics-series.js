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
