import wasm from '@jitl/quickjs-wasmfile-release-sync/wasm';
import {createCandidate} from './candidate.mjs';
let vm=null;
self.onmessage=async({data})=>{
    try{
        if(!data||typeof data.id!=='number')throw Error('MESSAGE_INVALID');
        if(data.op==='load'){
            if(vm)throw Error('ALREADY_LOADED');
            vm=await createCandidate(wasm.buffer);const state=vm.load(data.fixture);
            self.postMessage({id:data.id,ok:true,state});
        }else if(data.op==='event')self.postMessage({id:data.id,ok:true,state:vm.event(data.node,data.type,data.value)});
        else if(data.op==='tick')self.postMessage({id:data.id,ok:true,state:vm.tick()});
        else if(data.op==='evaluate')self.postMessage({id:data.id,ok:true,value:vm.evaluate(data.source,data.milliseconds||100)});
        else throw Error('MESSAGE_INVALID');
    }catch(error){console.error('Synthetic worker failure:',String(error.message).slice(0,160));self.postMessage({id:data?.id,ok:false,error:['GUEST_EXECUTION_FAILED','GUEST_OUTPUT_LIMIT'].includes(error.message)?error.message:'PROBE_FAILED'});}
};
