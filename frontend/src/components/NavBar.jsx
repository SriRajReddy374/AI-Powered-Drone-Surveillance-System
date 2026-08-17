import React from 'react';
import { 
  Shield, Home, Radio, Upload, BarChart3, Settings, LogOut, Sun, Moon, Users
} from 'lucide-react';

const navItems = [
  { id: 'home', label: 'Home', icon: Home },
  { id: 'live', label: 'Live', icon: Radio },
  { id: 'upload', label: 'Upload', icon: Upload },
  { id: 'graphs', label: 'Graphs', icon: BarChart3 },
  { id: 'settings', label: 'Settings', icon: Settings },
  { id: 'users', label: 'Users', icon: Users },
];

const NavBar = ({ activePage, setActivePage, user, onLogout, theme, toggleTheme }) => {
  return (
    <nav className="top-navbar">
      <div className="nav-brand" onClick={() => setActivePage('home')}>
        <Shield size={22} className="brand-icon" />
        <span className="brand-name">SentinelOps</span>
      </div>

      <div className="nav-links">
        {navItems.map(item => (
          <button 
            key={item.id}
            className={`nav-link ${activePage === item.id ? 'active' : ''}`}
            onClick={() => setActivePage(item.id)}
          >
            <item.icon size={16} />
            <span>{item.label}</span>
          </button>
        ))}
      </div>

      <div className="nav-right">
        <button className="nav-theme-btn" onClick={toggleTheme}>
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </button>
        <div className="nav-user">
          <span className="nav-username">{user?.user?.toUpperCase() || 'OPERATOR'}</span>
          <span className="nav-role">[LVL 2]</span>
        </div>
        <button className="nav-logout-btn" onClick={onLogout}>Logout</button>
      </div>
    </nav>
  );
};

export default NavBar;
