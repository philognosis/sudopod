import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Database, Zap, ArrowRight, Plus, Sparkles,
  FileText, Clock, CheckCircle, AlertCircle
} from 'lucide-react'
import { Button } from '../components/Button'
import { Card, CardContent, CardHeader } from '../components/Card'
import { PipelineProgress } from '../components/PipelineProgress'
import { useStore } from '../store'
import * as api from '../services/api'
import wsService from '../services/websocket'

export function Dashboard() {
  const navigate = useNavigate()
  const {
    dataSources, setDataSources,
    selectedSource, selectSource,
    selectedTables, setSelectedTables,
    activeJob, setActiveJob,
    pipelineStatus,
    isLoading, setLoading,
    error, setError
  } = useStore()

  const [tables, setTables] = useState<string[]>([])
  const [rowMultiplier, setRowMultiplier] = useState(1)
  const [viewType, setViewType] = useState('dev_test')
  const [isStarting, setIsStarting] = useState(false)

  // Load data sources on mount
  useEffect(() => {
    loadDataSources()
    wsService.connect()

    return () => {
      // Don't disconnect on unmount to maintain connection
    }
  }, [])

  // Load tables when source is selected
  useEffect(() => {
    if (selectedSource) {
      loadTables(selectedSource.id)
    }
  }, [selectedSource])

  const loadDataSources = async () => {
    try {
      setLoading(true)
      const response = await api.fetchDataSources()
      setDataSources(response.data)
    } catch (err: any) {
      setError(err.message || 'Failed to load data sources')
    } finally {
      setLoading(false)
    }
  }

  const loadTables = async (sourceId: string) => {
    try {
      const response = await api.getTables(sourceId)
      setTables(response.data.tables || [])
    } catch (err: any) {
      setError(err.message || 'Failed to load tables')
    }
  }

  const handleTrainAndSeed = async () => {
    if (!selectedSource) return

    try {
      setIsStarting(true)
      setError(null)

      const response = await api.trainAndSeed({
        source_id: selectedSource.id,
        tables: selectedTables.length > 0 ? selectedTables : undefined,
        row_multiplier: rowMultiplier,
        view_type: viewType,
      })

      const job = response.data
      setActiveJob(job)

      // Subscribe to updates via WebSocket
      if (job.pipeline_status?.job_id) {
        wsService.subscribe(job.pipeline_status.job_id)
      }

      // Navigate to job detail
      navigate(`/jobs/${job.job_id}`)
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to start generation')
    } finally {
      setIsStarting(false)
    }
  }

  const setupDemo = async () => {
    try {
      setLoading(true)
      await api.setupDemo()
      await loadDataSources()
    } catch (err: any) {
      setError(err.message || 'Failed to setup demo')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Hero Section */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-dark-700 to-dark-800 border border-white/5"
      >
        {/* Background pattern */}
        <div className="absolute inset-0 bg-grid-pattern bg-[size:30px_30px] opacity-30" />

        <div className="relative p-8">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-3xl font-bold mb-2">
                Welcome to <span className="gradient-text">Synthetix Foundry</span>
              </h1>
              <p className="text-gray-400 max-w-2xl">
                Generate realistic synthetic data that preserves patterns and relationships
                while protecting privacy. Connect your data, train, and seed - it's that simple.
              </p>
            </div>
            <Sparkles className="w-12 h-12 text-accent-primary animate-pulse" />
          </div>

          <div className="mt-6 flex gap-4">
            <Button
              onClick={() => navigate('/sources')}
              leftIcon={<Plus className="w-4 h-4" />}
            >
              Add Data Source
            </Button>
            {dataSources.length === 0 && (
              <Button
                variant="secondary"
                onClick={setupDemo}
                isLoading={isLoading}
              >
                Setup Demo
              </Button>
            )}
          </div>
        </div>
      </motion.div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Configuration */}
        <div className="lg:col-span-2 space-y-6">
          {/* Source Selection */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Database className="w-5 h-5 text-accent-primary" />
                <h2 className="font-semibold">Select Data Source</h2>
              </div>
            </CardHeader>
            <CardContent>
              {dataSources.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <Database className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>No data sources configured</p>
                  <Button
                    variant="secondary"
                    className="mt-4"
                    onClick={() => navigate('/sources')}
                  >
                    Add Data Source
                  </Button>
                </div>
              ) : (
                <div className="space-y-3">
                  {dataSources.map((source) => (
                    <button
                      key={source.id}
                      onClick={() => selectSource(source)}
                      className={`
                        w-full p-4 rounded-xl text-left transition-all
                        ${selectedSource?.id === source.id
                          ? 'bg-accent-primary/20 border border-accent-primary/30'
                          : 'glass hover:bg-dark-600'
                        }
                      `}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className={`
                            w-10 h-10 rounded-xl flex items-center justify-center
                            ${selectedSource?.id === source.id
                              ? 'bg-accent-primary'
                              : 'bg-dark-600'
                            }
                          `}>
                            <Database className="w-5 h-5" />
                          </div>
                          <div>
                            <div className="font-medium">{source.name}</div>
                            <div className="text-sm text-gray-500">{source.type}</div>
                          </div>
                        </div>
                        {selectedSource?.id === source.id && (
                          <CheckCircle className="w-5 h-5 text-accent-primary" />
                        )}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Table Selection */}
          {selectedSource && tables.length > 0 && (
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <FileText className="w-5 h-5 text-accent-primary" />
                    <h2 className="font-semibold">Select Tables</h2>
                  </div>
                  <button
                    onClick={() => setSelectedTables(
                      selectedTables.length === tables.length ? [] : tables
                    )}
                    className="text-sm text-accent-primary hover:text-accent-secondary"
                  >
                    {selectedTables.length === tables.length ? 'Deselect All' : 'Select All'}
                  </button>
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                  {tables.map((table) => (
                    <button
                      key={table}
                      onClick={() => {
                        if (selectedTables.includes(table)) {
                          setSelectedTables(selectedTables.filter(t => t !== table))
                        } else {
                          setSelectedTables([...selectedTables, table])
                        }
                      }}
                      className={`
                        px-3 py-2 rounded-lg text-sm font-mono text-left transition-all
                        ${selectedTables.includes(table)
                          ? 'bg-accent-primary/20 border border-accent-primary/30 text-accent-primary'
                          : 'bg-dark-700 hover:bg-dark-600 text-gray-400'
                        }
                      `}
                    >
                      {table}
                    </button>
                  ))}
                </div>
                <p className="mt-3 text-sm text-gray-500">
                  {selectedTables.length === 0
                    ? 'All tables will be processed'
                    : `${selectedTables.length} table(s) selected`
                  }
                </p>
              </CardContent>
            </Card>
          )}

          {/* Generation Settings */}
          {selectedSource && (
            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Zap className="w-5 h-5 text-accent-primary" />
                  <h2 className="font-semibold">Generation Settings</h2>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {/* Row Multiplier */}
                <div>
                  <label className="block text-sm text-gray-400 mb-2">
                    Row Multiplier
                  </label>
                  <div className="flex items-center gap-4">
                    <input
                      type="range"
                      min="0.5"
                      max="5"
                      step="0.5"
                      value={rowMultiplier}
                      onChange={(e) => setRowMultiplier(parseFloat(e.target.value))}
                      className="flex-1 accent-accent-primary"
                    />
                    <span className="w-12 text-center font-mono text-accent-primary">
                      {rowMultiplier}x
                    </span>
                  </div>
                </div>

                {/* View Type */}
                <div>
                  <label className="block text-sm text-gray-400 mb-2">
                    Privacy View
                  </label>
                  <div className="flex gap-2">
                    {[
                      { value: 'dev_test', label: 'Dev/Test', desc: 'Banded values' },
                      { value: 'analytics', label: 'Analytics', desc: 'DP-protected' },
                    ].map((option) => (
                      <button
                        key={option.value}
                        onClick={() => setViewType(option.value)}
                        className={`
                          flex-1 p-3 rounded-xl text-left transition-all
                          ${viewType === option.value
                            ? 'bg-accent-primary/20 border border-accent-primary/30'
                            : 'bg-dark-700 hover:bg-dark-600'
                          }
                        `}
                      >
                        <div className="font-medium">{option.label}</div>
                        <div className="text-xs text-gray-500">{option.desc}</div>
                      </button>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Right: Action & Status */}
        <div className="space-y-6">
          {/* Train & Seed Button */}
          <Card glow={!!selectedSource}>
            <CardContent className="text-center py-8">
              <div className="w-20 h-20 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-accent-primary to-accent-secondary flex items-center justify-center shadow-lg shadow-accent-primary/30">
                <Zap className="w-10 h-10 text-white" />
              </div>
              <h3 className="text-xl font-bold mb-2">Train & Seed</h3>
              <p className="text-sm text-gray-500 mb-6">
                {selectedSource
                  ? `Ready to generate synthetic data from "${selectedSource.name}"`
                  : 'Select a data source to begin'
                }
              </p>
              <Button
                size="lg"
                onClick={handleTrainAndSeed}
                disabled={!selectedSource}
                isLoading={isStarting}
                rightIcon={<ArrowRight className="w-4 h-4" />}
                className="w-full"
              >
                {isStarting ? 'Starting...' : 'Start Generation'}
              </Button>
            </CardContent>
          </Card>

          {/* Error Display */}
          {error && (
            <Card className="border-red-400/30 bg-red-400/5">
              <CardContent>
                <div className="flex items-center gap-2 text-red-400">
                  <AlertCircle className="w-5 h-5" />
                  <span className="font-medium">Error</span>
                </div>
                <p className="mt-2 text-sm text-gray-400">{error}</p>
              </CardContent>
            </Card>
          )}

          {/* Active Pipeline */}
          {pipelineStatus && (
            <Card>
              <CardContent>
                <PipelineProgress status={pipelineStatus} />
              </CardContent>
            </Card>
          )}

          {/* Quick Stats */}
          <Card>
            <CardHeader>
              <h3 className="font-semibold">Quick Stats</h3>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-gray-400">
                  <Database className="w-4 h-4" />
                  <span>Data Sources</span>
                </div>
                <span className="font-mono text-accent-primary">
                  {dataSources.length}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-gray-400">
                  <Clock className="w-4 h-4" />
                  <span>Active Jobs</span>
                </div>
                <span className="font-mono text-amber-400">
                  {activeJob ? 1 : 0}
                </span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
