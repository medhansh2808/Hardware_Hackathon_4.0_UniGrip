// Local COCO bottle detector. Cap location is a separate geometric estimate.
let model
onmessage=async ({data:image})=>{
 try{
  if(!model){
   const {ObjectDetector,FilesetResolver}=await import('./vision/vision_bundle.mjs')
   model=await ObjectDetector.createFromOptions(await FilesetResolver.forVisionTasks('/vision'),{
     baseOptions:{modelAssetPath:'/vision/bottle.tflite'},runningMode:'IMAGE',scoreThreshold:.36,categoryAllowlist:['bottle'],maxResults:1})
  }
  const d=model.detect(image).detections[0]
  postMessage(d?{box:d.boundingBox,score:d.categories[0].score}:{})
 }catch(e){postMessage({error:String(e)})}finally{image.close()}
}
