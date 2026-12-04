import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './components/AppLayout'
import { AlertsPage } from './pages/Alerts'
import { Dashboard } from './pages/Dashboard'
import { DataUpload } from './pages/DataUpload'
import { Forecasts } from './pages/Forecasts'
import { MiningSites } from './pages/MiningSites'
import { ModelComparison } from './pages/ModelComparison'
import { Reports } from './pages/Reports'
import { SiteDetail } from './pages/SiteDetail'
import { UsersRoles } from './pages/UsersRoles'

export default function App() {
  return (
    <BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/$/, '') || undefined}>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="sites" element={<MiningSites />} />
          <Route path="sites/:siteId" element={<SiteDetail />} />
          <Route path="upload" element={<DataUpload />} />
          <Route path="forecasts" element={<Forecasts />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="reports" element={<Reports />} />
          <Route path="models" element={<ModelComparison />} />
          <Route path="users" element={<UsersRoles />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
