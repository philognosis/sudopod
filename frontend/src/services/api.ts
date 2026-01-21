import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Data Sources
export const fetchDataSources = () => api.get('/sources')
export const createDataSource = (data: any) => api.post('/sources', data)
export const deleteDataSource = (id: string) => api.delete(`/sources/${id}`)
export const testConnection = (id: string) => api.post(`/sources/${id}/test`)
export const getTables = (id: string) => api.get(`/sources/${id}/tables`)
export const previewTable = (sourceId: string, tableName: string, limit = 10) =>
  api.get(`/sources/${sourceId}/preview/${tableName}?limit=${limit}`)

// Generation
export const trainAndSeed = (data: {
  source_id: string
  tables?: string[]
  row_multiplier?: number
  view_type?: string
}) => api.post('/generate/train-and-seed', data)

export const getProfiles = () => api.get('/profiles')

// Jobs
export const fetchJobs = () => api.get('/jobs')
export const getJob = (id: string) => api.get(`/jobs/${id}`)
export const getJobStatus = (id: string) => api.get(`/jobs/${id}/status`)
export const getGeneratedData = (jobId: string, table?: string, limit = 100) => {
  const params = new URLSearchParams()
  if (table) params.set('table', table)
  params.set('limit', limit.toString())
  return api.get(`/jobs/${jobId}/data?${params}`)
}
export const exportData = (jobId: string, format = 'json', table?: string) =>
  api.post(`/jobs/${jobId}/export`, { format, table })
export const cancelJob = (id: string) => api.post(`/jobs/${id}/cancel`)

// Health & Demo
export const healthCheck = () => api.get('/health')
export const setupDemo = () => api.post('/demo/setup')

export default api
