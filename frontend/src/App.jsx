import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Sectors from './pages/Sectors'
import Dynamics from './pages/Dynamics'
import UtahPage from './pages/UtahPage'
import Insights from './pages/Insights'
import SearchPage from './pages/SearchPage'
import Companies from './pages/Companies'
import CompanyDetail from './pages/CompanyDetail'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/sectors" element={<Sectors />} />
        <Route path="/companies" element={<Companies />} />
        <Route path="/companies/:id" element={<CompanyDetail />} />
        <Route path="/dynamics" element={<Dynamics />} />
        <Route path="/utah" element={<UtahPage />} />
        <Route path="/insights" element={<Insights />} />
        <Route path="/search" element={<SearchPage />} />
      </Routes>
    </Layout>
  )
}
