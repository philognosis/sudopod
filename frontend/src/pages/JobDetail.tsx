import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowLeft, Download, Eye, Trophy, RefreshCw,
  Clock, CheckCircle, AlertCircle, XCircle, Database
} from 'lucide-react'
import { format } from 'date-fns'
import { Button } from '../components/Button'
import { Card, CardContent, CardHeader } from '../components/Card'
import { PipelineProgress } from '../components/PipelineProgress'
import { useStore, PipelineStatus } from '../store'
import * as api from '../services/api'
import wsService from '../services/websocket'

export function JobDetail() {
  const { jobId } = useParams<{ jobId: string }>()
  const navigate = useNavigate()
  const { updatePipelineStatus, setError } = useStore()

  const [job, setJob] = useState<any>(null)
  const [pipelineStatus, setPipelineStatus] = useState<PipelineStatus | null>(null)
  const [generatedData, setGeneratedData] = useState<any>(null)
  const [selectedTable, setSelectedTable] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isExporting, setIsExporting] = useState(false)

  useEffect(() => {
    if (jobId) {
      loadJob()
      wsService.connect()
      wsService.subscribe(jobId)

      // Poll for updates
      const interval = setInterval(loadJob, 3000)
      return () => clearInterval(interval)
    }
  }, [jobId])

  const loadJob = async () => {
    if (!jobId) return

    try {
      const jobResponse = await api.getJob(jobId)
      setJob(jobResponse.data)

      const statusResponse = await api.getJobStatus(jobId)
      setPipelineStatus(statusResponse.data)
      updatePipelineStatus(statusResponse.data)

      // Load generated data if completed
      if (statusResponse.data.sudo_won) {
        const dataResponse = await api.getGeneratedData(jobId)
        setGeneratedData(dataResponse.data)
      }
    } catch (err: any) {
      if (err.response?.status !== 404) {
        setError(err.message)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const handleExport = async (format: string) => {
    if (!jobId) return

    try {
      setIsExporting(true)
      const response = await api.exportData(jobId, format)
      // Show success message
      alert(`Data exported to: ${response.data.path}`)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setIsExporting(false)
    }
  }

  const loadTableData = async (tableName: string) => {
    if (!jobId) return

    try {
      const response = await api.getGeneratedData(jobId, tableName, 50)
      setGeneratedData(response.data)
      setSelectedTable(tableName)
    } catch (err: any) {
      setError(err.message)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-accent-primary" />
      </div>
    )
  }

  if (!job || !pipelineStatus) {
    return (
      <Card>
        <CardContent className="text-center py-12">
          <AlertCircle className="w-16 h-16 mx-auto mb-4 text-gray-600" />
          <h3 className="text-lg font-semibold mb-2">Job Not Found</h3>
          <Button onClick={() => navigate('/jobs')} variant="secondary">
            Back to Jobs
          </Button>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            onClick={() => navigate('/jobs')}
            leftIcon={<ArrowLeft className="w-4 h-4" />}
          >
            Back
          </Button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold">Job Details</h1>
              {pipelineStatus.sudo_won && (
                <span className="flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium bg-gradient-to-r from-amber-400/20 to-amber-500/20 text-amber-400 border border-amber-400/30">
                  <Trophy className="w-4 h-4" />
                  Sudo Won!
                </span>
              )}
            </div>
            <p className="text-gray-500 font-mono text-sm">{jobId}</p>
          </div>
        </div>

        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={loadJob}
            leftIcon={<RefreshCw className="w-4 h-4" />}
          >
            Refresh
          </Button>
          {pipelineStatus.sudo_won && (
            <>
              <Button
                variant="secondary"
                onClick={() => handleExport('json')}
                isLoading={isExporting}
                leftIcon={<Download className="w-4 h-4" />}
              >
                Export JSON
              </Button>
              <Button
                onClick={() => handleExport('csv')}
                isLoading={isExporting}
                leftIcon={<Download className="w-4 h-4" />}
              >
                Export CSV
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Pipeline Progress */}
        <div className="lg:col-span-2">
          <Card>
            <CardContent>
              <PipelineProgress status={pipelineStatus} />
            </CardContent>
          </Card>
        </div>

        {/* Right: Info & Data Preview */}
        <div className="space-y-6">
          {/* Job Info */}
          <Card>
            <CardHeader>
              <h3 className="font-semibold">Job Information</h3>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between">
                <span className="text-gray-400">Status</span>
                <span className={`
                  px-2 py-0.5 rounded-full text-xs font-medium
                  ${pipelineStatus.sudo_won ? 'bg-emerald-400/10 text-emerald-400' :
                    pipelineStatus.overall_status === 'in_progress' ? 'bg-amber-400/10 text-amber-400' :
                    pipelineStatus.overall_status === 'failed' ? 'bg-red-400/10 text-red-400' :
                    'bg-blue-400/10 text-blue-400'}
                `}>
                  {pipelineStatus.sudo_won ? 'Completed' : pipelineStatus.overall_status}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Source</span>
                <span className="text-white">{pipelineStatus.source_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Tables</span>
                <span className="font-mono text-accent-primary">
                  {pipelineStatus.tables_completed} / {pipelineStatus.total_tables}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Rows Generated</span>
                <span className="font-mono text-accent-success">
                  {pipelineStatus.total_rows_generated.toLocaleString()}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Created</span>
                <span className="text-white">
                  {format(new Date(job.created_at), 'MMM d, HH:mm')}
                </span>
              </div>
            </CardContent>
          </Card>

          {/* Data Preview */}
          {pipelineStatus.sudo_won && generatedData && (
            <Card>
              <CardHeader>
                <h3 className="font-semibold">Generated Data</h3>
              </CardHeader>
              <CardContent>
                {generatedData.tables ? (
                  <div className="space-y-2">
                    {Object.entries(generatedData.tables).map(([tableName, info]: [string, any]) => (
                      <button
                        key={tableName}
                        onClick={() => loadTableData(tableName)}
                        className={`
                          w-full p-3 rounded-xl text-left transition-all flex items-center justify-between
                          ${selectedTable === tableName
                            ? 'bg-accent-primary/20 border border-accent-primary/30'
                            : 'bg-dark-700 hover:bg-dark-600'
                          }
                        `}
                      >
                        <div className="flex items-center gap-2">
                          <Database className="w-4 h-4 text-gray-400" />
                          <span className="font-mono text-sm">{tableName}</span>
                        </div>
                        <span className="text-xs text-gray-500">
                          {info.row_count.toLocaleString()} rows
                        </span>
                      </button>
                    ))}
                  </div>
                ) : generatedData.data ? (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm text-accent-primary">
                        {selectedTable}
                      </span>
                      <span className="text-xs text-gray-500">
                        Showing {generatedData.data.length} of {generatedData.total_rows} rows
                      </span>
                    </div>

                    <div className="max-h-64 overflow-auto rounded-lg bg-dark-700 p-3">
                      <pre className="text-xs font-mono text-gray-300">
                        {JSON.stringify(generatedData.data.slice(0, 3), null, 2)}
                      </pre>
                    </div>

                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => {
                        setGeneratedData(null)
                        setSelectedTable(null)
                        loadJob()
                      }}
                      leftIcon={<ArrowLeft className="w-3 h-3" />}
                    >
                      Back to Tables
                    </Button>
                  </div>
                ) : null}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
