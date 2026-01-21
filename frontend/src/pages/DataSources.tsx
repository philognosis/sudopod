import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Database, Plus, Trash2, CheckCircle, AlertCircle,
  Server, FileText, X, RefreshCw
} from 'lucide-react'
import { Button } from '../components/Button'
import { Card, CardContent, CardHeader } from '../components/Card'
import { useStore } from '../store'
import * as api from '../services/api'

const SOURCE_TYPES = [
  { value: 'postgresql', label: 'PostgreSQL', icon: Server },
  { value: 'mysql', label: 'MySQL', icon: Server },
  { value: 'sqlite', label: 'SQLite', icon: Database },
  { value: 'mssql', label: 'SQL Server', icon: Server },
  { value: 'local_file', label: 'Local File', icon: FileText },
]

export function DataSources() {
  const { dataSources, setDataSources, addDataSource, removeDataSource, setError } = useStore()

  const [showModal, setShowModal] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [testResults, setTestResults] = useState<Record<string, { success: boolean; message: string }>>({})

  // Form state
  const [formData, setFormData] = useState({
    name: '',
    type: 'postgresql',
    host: 'localhost',
    port: '5432',
    database: '',
    username: '',
    password: '',
    file_path: '',
  })

  useEffect(() => {
    loadDataSources()
  }, [])

  const loadDataSources = async () => {
    try {
      setIsLoading(true)
      const response = await api.fetchDataSources()
      setDataSources(response.data)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  const handleCreate = async () => {
    try {
      setIsLoading(true)

      const data: any = {
        name: formData.name,
        type: formData.type,
        connection: {},
      }

      if (formData.type === 'local_file') {
        data.file_path = formData.file_path
      } else if (formData.type === 'sqlite') {
        data.connection.database = formData.file_path || formData.database
      } else {
        data.connection = {
          host: formData.host,
          port: parseInt(formData.port),
          database: formData.database,
          username: formData.username,
          password: formData.password,
        }
      }

      const response = await api.createDataSource(data)
      addDataSource(response.data)
      setShowModal(false)
      resetForm()
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message)
    } finally {
      setIsLoading(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this data source?')) return

    try {
      await api.deleteDataSource(id)
      removeDataSource(id)
    } catch (err: any) {
      setError(err.message)
    }
  }

  const handleTest = async (id: string) => {
    try {
      setTestResults((prev) => ({
        ...prev,
        [id]: { success: false, message: 'Testing...' }
      }))

      const response = await api.testConnection(id)
      setTestResults((prev) => ({
        ...prev,
        [id]: {
          success: response.data.success,
          message: response.data.message || response.data.error
        }
      }))
    } catch (err: any) {
      setTestResults((prev) => ({
        ...prev,
        [id]: { success: false, message: err.message }
      }))
    }
  }

  const resetForm = () => {
    setFormData({
      name: '',
      type: 'postgresql',
      host: 'localhost',
      port: '5432',
      database: '',
      username: '',
      password: '',
      file_path: '',
    })
  }

  const setupDemo = async () => {
    try {
      setIsLoading(true)
      await api.setupDemo()
      await loadDataSources()
    } catch (err: any) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Data Sources</h1>
          <p className="text-gray-500">Connect to databases and files</p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={loadDataSources}
            isLoading={isLoading}
            leftIcon={<RefreshCw className="w-4 h-4" />}
          >
            Refresh
          </Button>
          <Button
            onClick={() => setShowModal(true)}
            leftIcon={<Plus className="w-4 h-4" />}
          >
            Add Source
          </Button>
        </div>
      </div>

      {/* Sources List */}
      {dataSources.length === 0 ? (
        <Card>
          <CardContent className="text-center py-12">
            <Database className="w-16 h-16 mx-auto mb-4 text-gray-600" />
            <h3 className="text-lg font-semibold mb-2">No Data Sources</h3>
            <p className="text-gray-500 mb-6">
              Connect a database or upload files to get started
            </p>
            <div className="flex justify-center gap-4">
              <Button onClick={() => setShowModal(true)}>
                Add Data Source
              </Button>
              <Button variant="secondary" onClick={setupDemo}>
                Setup Demo
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {dataSources.map((source) => {
            const typeConfig = SOURCE_TYPES.find(t => t.value === source.type)
            const Icon = typeConfig?.icon || Database
            const testResult = testResults[source.id]

            return (
              <motion.div
                key={source.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
              >
                <Card hover>
                  <CardContent>
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-12 rounded-xl bg-dark-600 flex items-center justify-center">
                          <Icon className="w-6 h-6 text-accent-primary" />
                        </div>
                        <div>
                          <h3 className="font-semibold">{source.name}</h3>
                          <p className="text-sm text-gray-500">
                            {typeConfig?.label || source.type}
                          </p>
                        </div>
                      </div>
                      <button
                        onClick={() => handleDelete(source.id)}
                        className="p-2 rounded-lg hover:bg-dark-600 text-gray-500 hover:text-red-400 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>

                    {/* Test result */}
                    {testResult && (
                      <div className={`
                        mb-4 p-3 rounded-lg text-sm
                        ${testResult.success
                          ? 'bg-emerald-400/10 text-emerald-400 border border-emerald-400/20'
                          : 'bg-red-400/10 text-red-400 border border-red-400/20'
                        }
                      `}>
                        <div className="flex items-center gap-2">
                          {testResult.success ? (
                            <CheckCircle className="w-4 h-4" />
                          ) : (
                            <AlertCircle className="w-4 h-4" />
                          )}
                          <span className="truncate">{testResult.message}</span>
                        </div>
                      </div>
                    )}

                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => handleTest(source.id)}
                      className="w-full"
                    >
                      Test Connection
                    </Button>
                  </CardContent>
                </Card>
              </motion.div>
            )
          })}
        </div>
      )}

      {/* Add Modal */}
      <AnimatePresence>
        {showModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
            onClick={() => setShowModal(false)}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="w-full max-w-lg glass-strong rounded-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center justify-between p-6 border-b border-white/5">
                <h2 className="text-lg font-semibold">Add Data Source</h2>
                <button
                  onClick={() => setShowModal(false)}
                  className="p-2 rounded-lg hover:bg-dark-600"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="p-6 space-y-4">
                {/* Name */}
                <div>
                  <label className="block text-sm text-gray-400 mb-2">Name</label>
                  <input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none"
                    placeholder="My Database"
                  />
                </div>

                {/* Type */}
                <div>
                  <label className="block text-sm text-gray-400 mb-2">Type</label>
                  <div className="grid grid-cols-3 gap-2">
                    {SOURCE_TYPES.map((type) => (
                      <button
                        key={type.value}
                        onClick={() => setFormData({ ...formData, type: type.value })}
                        className={`
                          p-3 rounded-xl text-sm transition-all
                          ${formData.type === type.value
                            ? 'bg-accent-primary/20 border border-accent-primary/30'
                            : 'bg-dark-700 hover:bg-dark-600 border border-transparent'
                          }
                        `}
                      >
                        <type.icon className="w-5 h-5 mx-auto mb-1" />
                        {type.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Connection fields */}
                {formData.type === 'local_file' || formData.type === 'sqlite' ? (
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">
                      File Path
                    </label>
                    <input
                      type="text"
                      value={formData.file_path}
                      onChange={(e) => setFormData({ ...formData, file_path: e.target.value })}
                      className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none font-mono text-sm"
                      placeholder="./data/myfile.csv"
                    />
                  </div>
                ) : (
                  <>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm text-gray-400 mb-2">Host</label>
                        <input
                          type="text"
                          value={formData.host}
                          onChange={(e) => setFormData({ ...formData, host: e.target.value })}
                          className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none"
                          placeholder="localhost"
                        />
                      </div>
                      <div>
                        <label className="block text-sm text-gray-400 mb-2">Port</label>
                        <input
                          type="text"
                          value={formData.port}
                          onChange={(e) => setFormData({ ...formData, port: e.target.value })}
                          className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none"
                          placeholder="5432"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Database</label>
                      <input
                        type="text"
                        value={formData.database}
                        onChange={(e) => setFormData({ ...formData, database: e.target.value })}
                        className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none"
                        placeholder="mydb"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm text-gray-400 mb-2">Username</label>
                        <input
                          type="text"
                          value={formData.username}
                          onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                          className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm text-gray-400 mb-2">Password</label>
                        <input
                          type="password"
                          value={formData.password}
                          onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                          className="w-full px-4 py-2.5 rounded-xl bg-dark-700 border border-white/10 focus:border-accent-primary/50 outline-none"
                        />
                      </div>
                    </div>
                  </>
                )}
              </div>

              <div className="flex justify-end gap-3 p-6 border-t border-white/5">
                <Button variant="ghost" onClick={() => setShowModal(false)}>
                  Cancel
                </Button>
                <Button onClick={handleCreate} isLoading={isLoading}>
                  Create
                </Button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
