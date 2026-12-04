import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { alerts } from '../data/mockData'

const navItems = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/sites', label: 'Mining Sites' },
  { to: '/upload', label: 'Data Upload' },
  { to: '/forecasts', label: 'Forecasts' },
  { to: '/alerts', label: 'Alerts', badge: alerts.filter((a) => !a.resolved).length },
  { to: '/reports', label: 'Reports' },
  { to: '/models', label: 'Model Comparison' },
  { to: '/users', label: 'Users and Roles' },
]

export function AppLayout() {
  const location = useLocation()

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">MG</div>
          <div>
            <strong>MineGuard</strong>
            <span>Compliance Risk System</span>
          </div>
        </div>
        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => (isActive ? 'nav-item active' : 'nav-item')}
            >
              {item.label}
              {item.badge != null && item.badge > 0 && (
                <span className="nav-badge">{item.badge}</span>
              )}
            </NavLink>
          ))}
        </nav>
        <p className="sidebar-disclaimer">Decision support only. Not a legal finding.</p>
      </aside>
      <div className="main-column">
        <header className="top-bar">
          <div className="breadcrumbs">{breadcrumbFromPath(location.pathname)}</div>
          <div className="role-pill">Compliance Officer</div>
        </header>
        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

function breadcrumbFromPath(path: string): string {
  const map: Record<string, string> = {
    '/': 'Home / Dashboard',
    '/sites': 'Mining Sites',
    '/upload': 'Data Upload / New record',
    '/forecasts': 'Home / Forecasts',
    '/alerts': 'Home / Alerts',
    '/reports': 'Home / Reports',
    '/models': 'Home / Model Comparison',
    '/users': 'Home / Users and Roles',
  }
  if (path.startsWith('/sites/')) {
    const id = path.split('/')[2]
    return `Mining Sites / Mine Site ${id}`
  }
  return map[path] ?? 'MineGuard'
}
