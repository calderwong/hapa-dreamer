// Public prototype: no access to a live Dreamer service or any owner records.
window.fetch=async function(path,init={}){
 const reply=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json'}});
 const url=new URL(path,location.href), method=init.method||'GET';
 if(url.origin!==location.origin)return reply({message:'No external requests in this preview.'},403);
 if(url.pathname==='/v1/session'&&method==='POST')return reply({});
 if(method==='GET'){
  if(url.pathname==='/v1/dreamer/metrics')return reply({groups:[],enabled:false,observer_error:'No service is connected in this public preview.'});
  if(url.pathname==='/v1/dreamer/overview')return reply({sources:[],synopsis:[],record_counts:{},dashboard:{intentions:[]}});
  if(['/v1/dreamer/evidence','/v1/dreamer/records','/v1/dreamer/ledger/search'].includes(url.pathname))return reply({items:[],next_cursor:null});
 }
 return reply({message:'Unavailable in this offline preview.'},403);
};
