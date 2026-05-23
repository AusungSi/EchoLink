import servicePython from "@/utils/request-python";

export function submitFeatureExtractionTask(configData) {
  return servicePython({
    url: '/feature/extraction/submit',
    method: 'post',
    data: configData
  })
}
