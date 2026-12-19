// Local COCO bottle detector. Cap location is a separate geometric estimate.
let model
onmessage=async ({data:image})=>{
 try{
  if(!model){
   const {ObjectDetector,FilesetResolver}=await import('./vision/vision_bundle.mjs')
   model=await ObjectDetector.createFromOptions(await FilesetResolver.forVisionTasks('/vision'),{
     baseOptions:{modelAssetPath:'/vision/bottle.tflite'},runningMode:'IMAGE',scoreThreshold:.36,categoryAllowlist:['bottle'],maxResults:2})
  }
  const hits=model.detect(image).detections
  if(hits.length>1){postMessage({ambiguous:true});return}
  const d=hits[0]
  postMessage(d?{box:d.boundingBox,score:d.categories[0].score}:{})
 }catch(e){postMessage({error:String(e)})}finally{image.close()}
}
