// Classic worker lets the local MediaPipe bundle load its WASM glue with importScripts.
let detector
onmessage=async ({data})=>{
 try{
  if(data.init){
   const {HandLandmarker,FilesetResolver}=await import('./vision/vision_bundle.mjs')
   detector=await HandLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/vision'),{baseOptions:{modelAssetPath:'/vision/hand.task'},runningMode:'VIDEO',numHands:1})
   postMessage({ready:true})
  }else{
   const lm=detector.detectForVideo(data.image,data.now).landmarks[0]
   postMessage({lm,now:data.now})
  }
 }catch(e){postMessage({error:String(e)})}
 finally{data.image?.close()}
}
