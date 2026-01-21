import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Dashboard } from './pages/Dashboard'
import { DataSources } from './pages/DataSources'
import { Jobs } from './pages/Jobs'
import { JobDetail } from './pages/JobDetail'

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/sources" element={<DataSources />} />
          <Route path="/jobs" element={<Jobs />} />
          <Route path="/jobs/:jobId" element={<JobDetail />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}

export default App
