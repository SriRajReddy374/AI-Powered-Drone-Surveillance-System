import React, { useState, useEffect } from 'react';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import { API_BASE_URL } from './config';

// ─── System Intro Component ──────────────────────────────────────────────
const SystemIntro = ({ isDemo, onComplete }) => {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.code === 'Space') {
        e.preventDefault();
        onComplete();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onComplete]);

  return (
    <div className="system-intro-wrapper">
      <video 
        autoPlay 
        className="intro-video" 
        onEnded={onComplete}
      >
        <source src={isDemo ? "./demo_surveillance.mp4" : `${API_BASE_URL}/intro_video`} type="video/mp4" />
        Your browser does not support the video tag.
      </video>
      <div className="intro-overlay">
         <div className="initializing-text">INITIALIZING SENTINEL SYSTEMS...</div>
         <div className="skip-hint">PRESS [SPACE] TO SKIP</div>
      </div>
      <style jsx>{`
        .system-intro-wrapper {
          position: fixed;
          top: 0; left: 0; right: 0; bottom: 0;
          background: black;
          z-index: 1000;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .intro-video {
          width: 100vw;
          height: 100vh;
          object-fit: cover;
        }
        .intro-overlay {
          position: absolute;
          bottom: 50px;
          left: 50px;
          color: #00f2ff;
          font-family: 'JetBrains Mono', monospace;
          font-weight: 800;
          letter-spacing: 5px;
          text-shadow: 0 0 10px rgba(0,242,255,0.5);
        }
        .initializing-text {
          animation: blink 1s infinite;
        }
        .skip-hint {
          font-size: 0.6rem;
          margin-top: 10px;
          opacity: 0.7;
          letter-spacing: 2px;
          color: #fff;
          text-shadow: none;
        }
        @keyframes blink {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.3; }
        }
      `}</style>
    </div>
  );
};

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false); // No longer auto-loading from local storage
  const [showIntro, setShowIntro] = useState(false);
  const [theme, setTheme] = useState('dark');

  useEffect(() => {
    // Apply theme to HTML root element
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const handleLogin = (userData) => {
    setUser(userData);
    setShowIntro(true);
  };

  const handleLogout = () => {
    setUser(null);
    setShowIntro(false);
  };

  const toggleTheme = () => {
    setTheme(prev => prev === 'dark' ? 'light' : 'dark');
  };

  if (loading) return null;

  return (
    <div className="app-container">
      {!user ? (
        <Login onLogin={handleLogin} />
      ) : showIntro ? (
        <SystemIntro isDemo={user?.isDemo} onComplete={() => setShowIntro(false)} />
      ) : (
        <Dashboard 
          user={user} 
          onLogout={handleLogout} 
          theme={theme} 
          toggleTheme={toggleTheme} 
        />
      )}
    </div>
  );
}

export default App;
