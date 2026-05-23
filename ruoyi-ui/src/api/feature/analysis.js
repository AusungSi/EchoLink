import servicePython from "@/utils/request-python";

export function submitFeatureAnalysisTask(configData) {
  return servicePython({
    url: '/feature/analysis/submit',
    method: 'post',
    data: configData
  })
}

export function getFeatureAnalysisResult(path) {
  return servicePython({
    url: '/feature/analysis/result',
    method: 'get',
    params: {path:path}
  })
}
