// Read one owner-held object through Builder's resolver. No provider or owner writes.
const fs=require('node:fs/promises');
const path=require('node:path');
const crypto=require('node:crypto');
const LIMIT=16*1024*1024;
async function bounded(file,encoding){
 const handle=await fs.open(file,'r');
 try{const st=await handle.stat();if(!st.isFile()||st.size>LIMIT)throw Error('artwork_size_limit');
  const bytes=Buffer.alloc(st.size);let offset=0;
  while(offset<bytes.length){const r=await handle.read(bytes,offset,bytes.length-offset,offset);if(!r.bytesRead)throw Error('artwork_changed');offset+=r.bytesRead;}
  const extra=Buffer.alloc(1);if((await handle.read(extra,0,1,offset)).bytesRead)throw Error('artwork_grew');
  return encoding?bytes.toString(encoding):bytes;
 }finally{await handle.close();}
}
async function main(){
 if(process.env.HAPA_DREAMER_ROLE!=='artwork-reader')throw Error('worker_role_required');
 const [root,configFile]=process.argv.slice(2);if(!root||!configFile||process.argv.length!==4)throw Error('invalid_arguments');
 let raw='';for await(const chunk of process.stdin){raw+=chunk;if(Buffer.byteLength(raw)>16384)throw Error('reference_limit');}
 const ref=JSON.parse(raw);
 if(ref.kind!=='external-object'||!Number.isSafeInteger(ref.bytes)||ref.bytes<24||ref.bytes>LIMIT||!Number.isSafeInteger(ref.width)||!Number.isSafeInteger(ref.height)||ref.width*ref.height>4*1024*1024)throw Error('invalid_reference');
 const {createHellWeekStorage}=require(path.join(root,'electron/hell-week-storage.cjs'));
 const store=createHellWeekStorage({configFile,readFileImpl:bounded});
 const bytes=await store.read(ref);
 if(bytes.subarray(0,8).toString('hex')!=='89504e470d0a1a0a'||bytes.toString('ascii',12,16)!=='IHDR'||bytes.readUInt32BE(16)!==ref.width||bytes.readUInt32BE(20)!==ref.height)throw Error('invalid_image');
 if(crypto.createHash('sha256').update(bytes).digest('hex')!==ref.sha256)throw Error('artwork_digest_changed');
 process.stdout.write(bytes);
}
if(require.main===module)main().catch(()=>{process.stderr.write('{"error":"owner_artwork_unavailable"}');process.exitCode=1;});
module.exports={bounded};
