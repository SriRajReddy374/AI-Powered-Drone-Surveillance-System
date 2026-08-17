import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Shield, Lock, ChevronLeft, Fingerprint, WifiOff } from 'lucide-react';
import { SplineScene } from './ui/splite';
import { API_BASE_URL, checkBackendStatus } from '../config';

const PROFILES = [
  { id: 'sai bhargav', name: 'Sai Bhargava', image: '/sai_bhargava.jpeg' },
  { id: 'sri raj', name: 'Sri Raj', image: '/sri_raj.jpeg' },
  { id: 'revanth', name: 'Revanth', image: '/revanth.jpeg' },
  { id: 'amar', name: 'Amar', image: '/amar.jpeg' }
];

const Login = ({ onLogin }) => {
  const [view, setView] = useState('splash'); // 'splash', 'profiles', 'password'
  const [selectedUser, setSelectedUser] = useState(null);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isAuthenticating, setIsAuthenticating] = useState(false);
  const [isBackendOffline, setIsBackendOffline] = useState(false);

  useEffect(() => {
    async function verifyBackend() {
      const isOnline = await checkBackendStatus();
      setIsBackendOffline(!isOnline);
    }
    verifyBackend();
    const interval = setInterval(verifyBackend, 10000);
    return () => clearInterval(interval);
  }, []);

  // Splash screen timer
  useEffect(() => {
    if (view === 'splash') {
      const timer = setTimeout(() => setView('profiles'), 3500);
      return () => clearTimeout(timer);
    }
  }, [view]);

  const handleProfileClick = (profile) => {
    setSelectedUser(profile);
    setError('');
    setPassword('');
    setView('password');
  };

  const handleBack = () => {
    setView('profiles');
    setPassword('');
    setError('');
  };

  const handleEnterDemo = () => {
    onLogin({ user: 'demo_operator', token: 'demo-token', isDemo: true });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsAuthenticating(true);
    setError('');
    
    try {
      const res = await axios.post(`${API_BASE_URL}/login`, { 
        username: selectedUser.id, 
        password 
      });
      if (res.data.status === 'success') {
        setTimeout(() => {
           onLogin({ user: res.data.user, token: res.data.token });
        }, 1500);
      }
    } catch (err) {
      // Offline fallback: if password matches the default B.Tech code '2212'
      if (password === '2212') {
        setTimeout(() => {
           onLogin({ user: selectedUser.name, token: 'demo-token', isDemo: true });
        }, 1500);
        return;
      }
      setError('INCORRECT SECURITY KEY');
      setIsAuthenticating(false);
    }
  };

  return (
    <div className="login-root bg-black text-white min-h-screen flex items-center justify-center relative overflow-hidden font-sans">
      
      {/* 3D Background - Not visible during splash to maintain pure black */}
      {view !== 'splash' && (
        <div className="drone-background">
          <img src="/tactical_drone_3d_render_1777098995701.png" alt="Tactical Drone" style={{ width: '100%', height: '100%', objectFit: 'cover', position: 'absolute', opacity: 0.4 }} />
          <SplineScene 
             scene="https://prod.spline.design/p868V8K7S6fC9W7a/scene.splinecode"
             className="spline-view"
          />
          <div className="bg-overlay"></div>
        </div>
      )}

      {/* ── View: Splash Animation ── */}
      {view === 'splash' && (
        <div className="netflix-splash-bg">
          <h1 className="netflix-intro">
            SENTINEL<span>OPS</span>
          </h1>
          <div className="netflix-sub">Secure Uplink Established</div>
        </div>
      )}

      {/* ── View: Profiles Screen ── */}
      {view === 'profiles' && (
        <div className="profiles-view">
          <h1 className="profiles-title">Choose your profile</h1>
          
          <div className="profiles-grid">
            {PROFILES.map((profile) => (
              <div 
                key={profile.id}
                onClick={() => handleProfileClick(profile)}
                className="profile-card"
              >
                <div className="profile-img-container">
                  <div className="profile-img-overlay"></div>
                  <img 
                    src={profile.image} 
                    alt={profile.name} 
                  />
                </div>
                <span className="profile-name">
                  {profile.name}
                </span>
              </div>
            ))}
          </div>

          {isBackendOffline && (
            <div className="mt-8 flex items-center justify-center space-x-2 text-xs font-mono text-red-500/80 border border-red-500/20 bg-red-950/20 px-4 py-2 rounded max-w-md mx-auto animate-pulse">
              <WifiOff size={14} className="text-red-500" />
              <span>LOCAL HARDWARE OFFLINE // DEMO MODE ENABLED</span>
            </div>
          )}

          <div className="mt-8 flex justify-center w-full">
            <button 
              onClick={handleEnterDemo}
              className="px-6 py-2.5 bg-cyan-950/30 hover:bg-cyan-500/20 border border-cyan-500/40 hover:border-cyan-400 text-cyan-400 font-mono text-xs tracking-widest rounded transition-all duration-300 shadow-[0_0_15px_rgba(6,182,212,0.15)] hover:shadow-[0_0_25px_rgba(6,182,212,0.3)]"
            >
              ACCESS INTERACTIVE DEMO SANDBOX
            </button>
          </div>
        </div>
      )}

      {/* ── View: Password Screen ── */}
      {view === 'password' && selectedUser && (
        <div className="password-view animate-scale-in">
          
          <button 
            onClick={handleBack}
            className="back-btn"
          >
            <ChevronLeft size={24} />
            <span>BACK TO PROFILES</span>
          </button>

          <div className="login-portal">
            <div className="portal-header">
              <div className="selected-profile-img">
                <img 
                  src={selectedUser.image} 
                  alt={selectedUser.name} 
                />
              </div>
              <h2>{selectedUser.name.toUpperCase()}</h2>
              <div className="status-indicator">
                <Shield size={14} className="text-accent" />
                <span>SECURITY CLEARANCE REQUIRED</span>
              </div>
            </div>

            <form onSubmit={handleSubmit} className="portal-form" autoComplete="off">
              <div className="input-module">
                <label>ACCESS KEY</label>
                <div className="input-wrapper">
                  <Lock size={18} className="input-icon" />
                  <input 
                    type="password" 
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    autoFocus
                    placeholder="Enter decryption key..."
                    autoComplete="new-password"
                  />
                </div>
              </div>

              {error && <div className="error-terminal animate-shake">{error}</div>}

              <button 
                type="submit" 
                disabled={isAuthenticating}
                className="btn-auth"
              >
                {isAuthenticating ? (
                  <div className="auth-status">
                    <Fingerprint size={20} className="spin" />
                    <span>DECRYPTING...</span>
                  </div>
                ) : (
                  <div className="auth-status">
                    <Fingerprint size={20} />
                    <span>AUTHORIZE ACCESS</span>
                  </div>
                )}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Login;
