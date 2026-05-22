import { useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'

const nav = [
  { to: '/dashboard', label: 'Dashboard',  icon: '▦'  },
  { to: '/sectors',   label: 'Sectors',    icon: '⊞'  },
  { to: '/companies', label: 'Companies',  icon: '◈'  },
  { to: '/dynamics',  label: 'Dynamics',   icon: '⟳'  },
  { to: '/utah',      label: 'Utah',       icon: '◎'  },
  { to: '/insights',  label: 'Insights',   icon: '✦'  },
  { to: '/search',    label: 'Search',     icon: '⌕'  },
]

// Bottom nav shows the 5 most-used items on mobile
const bottomNav = [
  { to: '/dashboard', label: 'Dashboard', icon: '▦'  },
  { to: '/companies', label: 'Companies', icon: '◈'  },
  { to: '/sectors',   label: 'Sectors',   icon: '⊞'  },
  { to: '/insights',  label: 'Insights',  icon: '✦'  },
  { to: '/search',    label: 'Search',    icon: '⌕'  },
]

export default function Layout({ children }) {
  const [menuOpen, setMenuOpen] = useState(false)
  const location = useLocation()

  // Close drawer on nav
  function handleNavClick() { setMenuOpen(false) }

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">

      {/* ── Desktop sidebar ─────────────────────────────────────── */}
      <aside className="hidden md:flex w-56 bg-slate-900 text-slate-100 flex-col shrink-0">
        <div className="px-5 py-5 border-b border-slate-700">
          <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">Market Intel</p>
          <p className="text-base font-bold leading-tight mt-0.5">Market Intelligence</p>
          <p className="text-xs text-slate-500 mt-0.5">2026 B2B Map</p>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
          {nav.map(({ to, label, icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-indigo-600 text-white'
                    : 'text-slate-300 hover:bg-slate-700 hover:text-white'
                }`
              }
            >
              <span className="text-base leading-none">{icon}</span>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="px-5 py-4 border-t border-slate-700 text-xs text-slate-500">
          v1.0.0 · pgvector ready
        </div>
      </aside>

      {/* ── Mobile overlay drawer ────────────────────────────────── */}
      {menuOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          {/* backdrop */}
          <div
            className="fixed inset-0 bg-black/50"
            onClick={() => setMenuOpen(false)}
          />
          {/* drawer */}
          <aside className="relative z-50 w-64 bg-slate-900 text-slate-100 flex flex-col h-full shadow-xl">
            <div className="px-5 py-5 border-b border-slate-700 flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">Market Intel</p>
                <p className="text-base font-bold leading-tight mt-0.5">Market Intelligence</p>
              </div>
              <button
                onClick={() => setMenuOpen(false)}
                className="text-slate-400 hover:text-white text-xl leading-none p-1"
              >
                ✕
              </button>
            </div>
            <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
              {nav.map(({ to, label, icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={handleNavClick}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-3 rounded-md text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-300 hover:bg-slate-700 hover:text-white'
                    }`
                  }
                >
                  <span className="text-base leading-none">{icon}</span>
                  {label}
                </NavLink>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* ── Main content area ────────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">

        {/* Mobile top bar */}
        <header className="md:hidden flex items-center gap-3 px-4 py-3 bg-slate-900 text-white shrink-0">
          <button
            onClick={() => setMenuOpen(true)}
            className="text-slate-300 hover:text-white p-1 -ml-1"
            aria-label="Open menu"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-bold leading-none">Market Intelligence</p>
            <p className="text-xs text-slate-400 mt-0.5">
              {nav.find(n => location.pathname.startsWith(n.to))?.label || 'Market Intel'}
            </p>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto pb-20 md:pb-0">
          {children}
        </main>

        {/* Mobile bottom nav */}
        <nav className="md:hidden fixed bottom-0 left-0 right-0 z-30 bg-slate-900 border-t border-slate-700 flex">
          {bottomNav.map(({ to, label, icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex-1 flex flex-col items-center justify-center py-2 gap-0.5 text-xs font-medium transition-colors ${
                  isActive ? 'text-indigo-400' : 'text-slate-400 hover:text-slate-200'
                }`
              }
            >
              <span className="text-lg leading-none">{icon}</span>
              <span className="text-[10px]">{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  )
}
