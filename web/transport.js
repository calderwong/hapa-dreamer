'use strict';
// One typed pre-dispatch recovery; ambiguous mutations are never replayed.
let sessionPromise=null;
async function session(){if(!sessionPromise)sessionPromise=fetch('/v1/session',{method:'POST',headers:{'X-Hapa-Intent':'dreamer-ui'}}).then(async r=>{if(!r.ok)throw Error('Cannot establish a private local session.');}).finally(()=>{sessionPromise=null;});return sessionPromise;}
async function api(path,body,requestKey,retried=false){const options={headers:{}};if(body!==undefined){options.method='POST';options.headers={'Content-Type':'application/json','X-Hapa-Intent':'dreamer-ui','Idempotency-Key':requestKey||crypto.randomUUID()};options.body=JSON.stringify(body);}
 const r=await fetch(path,options);const result=await r.json();if(r.status===401&&result.pre_dispatch_auth_rejection&&!retried){await session();return api(path,body,options.headers['Idempotency-Key'],true);}if(!r.ok){const error=Error(result.message||result.error||'Request unavailable');error.code=result.error;throw error;}return result;}
