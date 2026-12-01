import { pipeline, env } from './vendor/transformers.min.js';
env.allowLocalModels=true;
env.allowRemoteModels=false;
env.localModelPath=new URL('./models/',import.meta.url).href;
env.useBrowserCache=false;
env.useCustomCache=true;
env.backends.onnx.wasm.wasmPaths=new URL('./vendor/',import.meta.url).href;
env.backends.onnx.wasm.numThreads=1;
let modelBytes;
env.customCache={
 async match(request){
  let url=typeof request==='string'?request:request.url;
  if(!url.includes('/food101/onnx/model_quantized.onnx'))return undefined;
  if(!modelBytes){let parts=[];for(let i=0;i<5;i++){postMessage({type:'progress',message:'首次加载本地识图模型 '+Math.round(i/5*100)+'%（约 55 MB，包含运行组件）'});let r=await fetch(new URL('./models/food101/onnx/model.part'+i,import.meta.url));if(!r.ok)throw Error('识图模型加载失败');parts.push(new Uint8Array(await r.arrayBuffer()))}let total=parts.reduce((n,p)=>n+p.length,0);modelBytes=new Uint8Array(total);let at=0;for(let p of parts){modelBytes.set(p,at);at+=p.length}}
  return new Response(modelBytes,{headers:{'content-type':'application/octet-stream','content-length':String(modelBytes.length)}})
 },async put(){}
};
let classifier, classifierPromise;
self.onmessage=async e=>{let {id,image}=e.data;try{postMessage({id,type:'progress',message:classifier?'正在本机分析照片…':'正在准备本地识图，首次加载可能需要一些时间…'});classifier=classifier||await (classifierPromise ||= pipeline('image-classification','food101',{dtype:'q8',device:'wasm'}));let predictions=await classifier(image,{top_k:3});postMessage({id,type:'result',predictions})}catch(err){postMessage({id,type:'error',message:'本地识图暂时无法运行。可重试或输入食物名称估算，照片仍可保存。'});classifier=null;classifierPromise=null}};
