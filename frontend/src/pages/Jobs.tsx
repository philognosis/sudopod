import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Layers, Clock, CheckCircle, AlertCircle, XCircle,
  Loader2, ArrowRight, RefreshCw, Trophy
} from 'lucide-react'
import { format } from 'date-fns'
import { Button } from '../components/Button'
import { Card, CardContent, CardHeader } from '../components/Card'
import { useStore, Job } from '../store'
import * as api from '../services/api'

function getStatusConfig(status: string) {
  switch (status) {
    case 'completed':
      return {
        icon: CheckCircle,
        color: 'text-emerald-400',
        bg: 'bg-emerald-400/10',
        border: 'border-emerald-400/30',
        label: 'Completed'
      }
    case 'running':
      return {
        icon: Loader2,
        color: 'text-amber-400',
        bg: 'bg-amber-400/10',
        border: 'border-amber-400/30',
        label: 'Running',
        animate: true
      }
    case 'failed':
      return {
        icon: AlertCircle,
        color: 'text-red-400',
        bg: 'bg-red-400/10',
        border: 'border-red-400/30',
        label: 'Failed'
      }
    case 'cancelled':
      return {
        icon: XCircle,
        color: 'text-gray-400',
        bg: 'bg-gray-400/10',
        border: 'border-gray-400/30',
        label: 'Cancelled'
      }
    default:
      return {
        icon: Clock,
        color: 'text-blue-400',
        bg: 'bg-blue-400/10',
        border: 'border-blue-400/30',
        label: 'Queued'
      }
  }
}

export function Jobs() {
  const navigate = useNavigate()
  const { jobs, setJobs, setError } = useStore()
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    loadJobs()
    // Poll for updates
    const interval = setInterval(loadJobs, 5000)
    return () => clearInterval(interval)
  }, [])

  const loadJobs = async () => {
    try {
      const response = await api.fetchJobs()
      setJobs(response.data)
    } catch (err: any) {
      setError(err.message)
    }
  }

  const handleRefresh = async () => {
    setIsLoading(true)
    await loadJobs()
    setIsLoading(false)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Generation Jobs</h1>
          <p className="text-gray-500">Track synthetic data generation progress</p>
        </div>
        <Button
          variant="secondary"
          onClick={handleRefresh}
          isLoading={isLoading}
          leftIcon={<RefreshCw className="w-4 h-4" />}
        >
          Refresh
        </Button>
      </div>

      {/* Jobs List */}
      {jobs.length === 0 ? (
        <Card>
          <CardContent className="text-center py-12">
            <Layers className="w-16 h-16 mx-auto mb-4 text-gray-600" />
            <h3 className="text-lg font-semibold mb-2">No Jobs Yet</h3>
            <p className="text-gray-500 mb-6">
              Start generating synthetic data from the Dashboard
            </p>
            <Button onClick={() => navigate('/')}>
              Go to Dashboard
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {jobs.map((job: Job) => {
            const statusConfig = getStatusConfig(job.status)
            const Icon = statusConfig.icon

            return (
              <motion.div
                key={job.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
              >
                <Card
                  hover
                  className={`${statusConfig.border} ${statusConfig.bg}`}
                >
                  <CardContent>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className={`
                          w-12 h-12 rounded-xl flex items-center justify-center
                          ${statusConfig.bg}
                        `}>
                          <Icon className={`
                            w-6 h-6 ${statusConfig.color}
                            ${statusConfig.animate ? 'animate-spin' : ''}
                          `} />
                        </div>

                        <div>
                          <div className="flex items-center gap-3">
                            <span className="font-mono text-sm text-gray-500">
                              {job.id.substring(0, 8)}...
                            </span>
                            <span className={`
                              px-2 py-0.5 rounded-full text-xs font-medium
                              ${statusConfig.bg} ${statusConfig.color}
                            `}>
                              {statusConfig.label}
                            </span>
                            {job.pipeline_status?.sudo_won && (
                              <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-400/10 text-amber-400">
                                <Trophy className="w-3 h-3" />
                                Sudo Won!
                              </span>
                            )}
                          </div>

                          <div className="flex items-center gap-4 mt-1 text-sm text-gray-500">
                            <span>
                              Created: {format(new Date(job.created_at), 'MMM d, HH:mm')}
                            </span>
                            {job.pipeline_status && (
                              <>
                                <span>
                                  {job.pipeline_status.tables_completed} / {job.pipeline_status.total_tables} tables
                                </span>
                                <span>
                                  {job.pipeline_status.total_rows_generated.toLocaleString()} rows
                                </span>
                              </>
                            )}
                          </div>
                        </div>
                      </div>

                      <Button
                        variant="ghost"
                        onClick={() => navigate(`/jobs/${job.id}`)}
                        rightIcon={<ArrowRight className="w-4 h-4" />}
                      >
                        View Details
                      </Button>
                    </div>

                    {/* Progress bar for running jobs */}
                    {job.status === 'running' && job.pipeline_status && (
                      <div className="mt-4">
                        <div className="flex items-center justify-between text-sm mb-2">
                          <span className="text-gray-400">
                            Stage: {job.pipeline_status.current_stage}
                          </span>
                          <span className="text-amber-400 font-mono">
                            {Math.round((job.pipeline_status.tables_completed / job.pipeline_status.total_tables) * 100)}%
                          </span>
                        </div>
                        <div className="h-2 bg-dark-700 rounded-full overflow-hidden">
                          <motion.div
                            className="h-full bg-gradient-to-r from-amber-400 to-amber-500"
                            initial={{ width: 0 }}
                            animate={{
                              width: `${(job.pipeline_status.tables_completed / job.pipeline_status.total_tables) * 100}%`
                            }}
                            transition={{ duration: 0.5 }}
                          />
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </motion.div>
            )
          })}
        </div>
      )}
    </div>
  )
}
