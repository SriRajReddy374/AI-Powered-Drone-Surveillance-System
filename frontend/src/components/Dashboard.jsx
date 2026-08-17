import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import NavBar from './NavBar';
import {
  Activity, AlertTriangle, Users, Car, Shield, Radio, Upload,
  BarChart3, Settings, Clock, ChevronRight, Play, Square, 
  Monitor, Cpu, Eye, Crosshair, Bell, FileVideo, Zap,
  ArrowRight, UploadCloud, CheckCircle, XCircle, RefreshCw,
  Pause, Download
} from 'lucide-react';
import { API_BASE_URL, WS_BASE_URL } from '../config';

const API = API_BASE_URL;

// ─── HOME PAGE ──────────────────────────────────────────────
const HomePage = ({ setActivePage }) => {
  const features = [
    { id: 'live', icon: Radio, color: '#ef4444', title: 'Live Surveillance Feed', desc: 'Real-time detection & tracking from camera with YOLOv8 + DeepSORT tracking system.' },
    { id: 'upload', icon: UploadCloud, color: '#f59e0b', title: 'Analyze Aerial Footage', desc: 'Upload video for human, object & weapon detection with persistent object tracking across frames.' },
    { id: 'graphs', icon: BarChart3, color: '#10b981', title: 'Model Performance', desc: 'Training metrics, detection accuracy analysis, alert distribution & real-time session statistics.' },
    { id: 'settings', icon: Settings, color: '#8b5cf6', title: 'System Configuration', desc: 'Configure AI models, DeepSORT tracking & detection parameters for optimal performance.' },
  ];
  const arch = [
    { icon: Monitor, label: 'Camera / Video', color: '#3b82f6' },
    { icon: Zap, label: 'YOLOv8', color: '#f59e0b' },
    { icon: Crosshair, label: 'DeepSORT', color: '#ef4444' },
    { icon: Eye, label: 'Classifier', color: '#10b981' },
    { icon: Bell, label: 'Alert System', color: '#8b5cf6' },
  ];
  return (
    <div className="page-content animate-fade-in">
      <div className="features-grid">
        {features.map(f => (
          <div key={f.id} className="feature-card" onClick={() => setActivePage(f.id)}>
            <div className="feature-icon" style={{ background: f.color + '18', color: f.color }}><f.icon size={24} /></div>
            <div className="feature-info"><h3>{f.title}</h3><p>{f.desc}</p></div>
            <ChevronRight size={20} className="feature-arrow" />
          </div>
        ))}
      </div>
      <div className="arch-section">
        <h4 className="section-label">SYSTEM ARCHITECTURE</h4>
        <div className="arch-flow">
          {arch.map((a, i) => (
            <React.Fragment key={i}>
              <div className="arch-node">
                <div className="arch-icon" style={{ background: a.color + '18', color: a.color }}><a.icon size={22} /></div>
                <span>{a.label}</span>
              </div>
              {i < arch.length - 1 && <ArrowRight size={18} className="arch-arrow" />}
            </React.Fragment>
          ))}
        </div>
        <div className="arch-footer">AI DRONE SURVEILLANCE v2.4 // YOLOv8 + DeepSORT + ALERT SYSTEM</div>
      </div>
    </div>
  );
};

// ─── LIVE PAGE ──────────────────────────────────────────────
const LivePage = ({ user, stats, isRunning, isPaused, filter, onStart, onStop, onPause, onResume, onFilter, alerts, wsStatus, streamUrl, setStreamUrl, streamTimestamp }) => {
  const [sourceType, setSourceType] = useState('camera'); // 'camera' or 'drone'
  const [webcamIdx, setWebcamIdx] = useState('0');
  const toggles = [
    { key: 'human', label: 'Personnel', desc: 'Authorized & unauthorized detection', color: '#10b981' },
    { key: 'vehicle', label: 'Vehicles', desc: 'Cars, trucks & transport objects', color: '#f59e0b' },
    { key: 'pose', label: 'Pose Estimation', desc: 'Skeletal tracking & actions', color: '#8b5cf6' },
    { key: 'both', label: 'All Targets', desc: 'Combined detection mode', color: '#3b82f6' },
  ];
  return (
    <div className="page-content animate-fade-in">
      <div className="page-title-row">
        <h2>Surveillance Feed</h2>
        {isRunning && <span className="live-badge">● LIVE {isPaused && "(PAUSED)"}</span>}
      </div>
      <p className="page-subtitle">Real-time aerial monitoring — Camera → YOLOv8 + DeepSORT</p>
      <div className="live-layout">
        <div className="live-feed-panel">
          <div className="feed-toolbar">
            <div className="feed-status-dot" style={{ background: wsStatus === 'connected' ? '#10b981' : '#ef4444' }} />
            {!isRunning ? (
              <div className="feed-start-controls">
                <select value={sourceType} onChange={e => setSourceType(e.target.value)} className="hw-select">
                  <option value="camera">Local Hardware</option>
                  <option value="drone">Remote Stream / YouTube</option>
                </select>
                
                {sourceType === 'camera' ? (
                  <select value={webcamIdx} onChange={e => setWebcamIdx(e.target.value)} className="hw-select" style={{ marginLeft: '8px' }}>
                    <option value="0">Camera 0</option><option value="1">Camera 1</option>
                  </select>
                ) : (
                  <input 
                    className="hw-input" 
                    style={{ marginLeft: '8px', width: '220px', height: '36px', fontSize: '12px' }}
                    value={streamUrl} 
                    onChange={e => setStreamUrl(e.target.value)} 
                    placeholder="Enter M3U8, RTSP, or YouTube URL" 
                  />
                )}
                
                <button className="btn-start" onClick={() => onStart(sourceType === 'camera' ? webcamIdx : streamUrl)} style={{ marginLeft: '8px' }}>
                  <Play size={14} /> Start {sourceType === 'camera' ? 'Camera' : 'Analysis'}
                </button>
              </div>
            ) : (
              <div className="feed-active-controls">
                {isPaused ? (
                  <button className="btn-resume" onClick={onResume}><Play size={14} /> Resume</button>
                ) : (
                  <button className="btn-pause" onClick={onPause}><Pause size={14} /> Pause</button>
                )}
                <button className="btn-stop" onClick={onStop}><Square size={14} /> Stop Feed</button>
              </div>
            )}
          </div>
          <div className="feed-viewport">
            {isRunning ? (
              user?.isDemo ? (
                <video 
                  key={isPaused ? "paused" : "playing"}
                  src="./demo_surveillance.mp4" 
                  autoPlay={!isPaused} 
                  loop 
                  muted 
                  className="feed-img" 
                  style={{ width: '100%', height: '100%', objectFit: 'cover' }} 
                />
              ) : (
                <img src={`${API}/video_feed?t=${streamTimestamp}`} alt="Live Feed" className="feed-img" />
              )
            ) : (
              <div className="feed-offline-msg">
                <Monitor size={48} />
                <span>CAMERA DISCONNECTED</span>
                <span className="feed-sub">Select a camera and start the feed</span>
              </div>
            )}
          </div>
        </div>
        <div className="live-sidebar">
          <div className="sidebar-card">
            <h4 className="card-label">DETECTION CONTROLS</h4>
            {toggles.map(t => (
              <div key={t.key} className="toggle-row" onClick={() => onFilter(t.key)}>
                <div className="toggle-info">
                  <div className="toggle-dot" style={{ background: t.color }} />
                  <div><div className="toggle-name">{t.label}</div><div className="toggle-desc">{t.desc}</div></div>
                </div>
                <div className={`toggle-switch ${filter === t.key ? 'on' : ''}`}><div className="toggle-knob" /></div>
              </div>
            ))}
          </div>
          <div className="sidebar-card">
            <h4 className="card-label">STREAM INFO</h4>
            <div className="info-row"><span>Status</span><span className={isRunning ? 'text-green' : 'text-red'}>{isRunning ? (isPaused ? 'PAUSED' : 'ONLINE') : 'OFFLINE'}</span></div>
            <div className="info-row"><span>FPS</span><span>{stats.fps?.toFixed(1) || '0.0'}</span></div>
            <div className="info-row"><span>Active Tracks</span><span>{stats.active_tracks}</span></div>
            <div className="info-row"><span>Total Alerts</span><span className="text-red">{stats.total_alerts}</span></div>
          </div>
          {alerts.length > 0 && (
            <div className="sidebar-card">
              <h4 className="card-label">RECENT ALERTS</h4>
              {alerts.slice(0, 5).map((a, i) => (
                <div key={i} className="mini-alert">
                  <AlertTriangle size={12} style={{ color: '#ef4444' }} />
                  <span>{a.class_name} — {a.threat_level}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// ─── UPLOAD PAGE ────────────────────────────────────────────
const UploadPage = ({ isRunning, isPaused, onStart, onStop, onPause, onResume, onDownload, filter, onFilter, stats, alerts, streamTimestamp }) => {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState(null);
  const [error, setError] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const fileRef = useRef();

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    const f = e.dataTransfer?.files?.[0];
    if (f) setFile(f);
  }, []);

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true); setError('');
    
    if (isRunning) return;
    
    if (user?.isDemo) {
      setTimeout(async () => {
        setUploaded({ filename: file.name, path: 'mock_path/' + file.name });
        setAnalyzing(true);
        await onStart('mock_path/' + file.name);
        setAnalyzing(false);
        setUploading(false);
      }, 1500);
      return;
    }

    const form = new FormData();
    form.append('file', file);
    try {
      const res = await axios.post(`${API}/upload`, form);
      setUploaded(res.data);
      setAnalyzing(true);
      await onStart(res.data.path);
      setAnalyzing(false);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed');
    }
    setUploading(false);
  };

  const toggles = [
    { key: 'human', label: 'Personnel', desc: 'Authorized & unauthorized personnel', color: '#10b981' },
    { key: 'vehicle', label: 'Objects', desc: 'Vehicles, baggage & perimeter objects', color: '#f59e0b' },
    { key: 'pose', label: 'Pose Estimation', desc: 'Skeletal tracking & actions', color: '#8b5cf6' },
    { key: 'both', label: 'All Classes', desc: 'Full spectrum detection', color: '#3b82f6' },
  ];

  return (
    <div className="page-content animate-fade-in">
      <h2>Analyze Aerial Footage</h2>
      <p className="page-subtitle">Upload surveillance video for AI-powered detection, classification & persistent object tracking</p>
      <div className="upload-layout">
        <div className="upload-main">
          {!isRunning ? (
            <>
              <div className="upload-card">
                <h4 className="card-label">UPLOAD VIDEO</h4>
                <div className="dropzone" onDrop={handleDrop} onDragOver={e => e.preventDefault()} onClick={() => fileRef.current?.click()}>
                  <input ref={fileRef} type="file" accept="video/*" hidden onChange={e => setFile(e.target.files?.[0])} />
                  {file ? (
                    <div className="drop-selected"><FileVideo size={32} /><span>{file.name}</span><span className="drop-size">{(file.size / 1048576).toFixed(1)} MB</span></div>
                  ) : (
                    <div className="drop-prompt"><UploadCloud size={36} /><span>Drop your aerial surveillance video here</span><span className="drop-hint">or click to browse files</span><span className="drop-formats">MP4 · AVI · MKV · MOV · WMV · FLV · WEBM</span></div>
                  )}
                </div>
                {error && <div className="upload-error"><XCircle size={14} /> {error}</div>}
                {uploaded && <div className="upload-success"><CheckCircle size={14} /> Uploaded: {uploaded.filename}</div>}
                
                <button className="btn-upload-action" onClick={handleUpload} disabled={!file || uploading || analyzing}>
                  {uploading ? <><RefreshCw size={14} className="spin" /> Uploading...</> : 
                   analyzing ? <><RefreshCw size={14} className="spin" /> Starting Detection...</> : 
                   <><Upload size={14} /> Upload & Start Detection</>}
                </button>

                {uploaded && !isRunning && (
                    <button className="btn-download-secondary" onClick={onDownload} style={{ marginTop: '12px' }}>
                        <Download size={14} /> Download Processed Video
                    </button>
                )}
              </div>
            </>
          ) : (
            <div className="upload-card">
              <div className="feed-toolbar">
                <span className="live-badge">● ANALYZING {isPaused && "(PAUSED)"}</span>
                <div className="feed-active-controls">
                    {isPaused ? (
                        <button className="btn-resume" onClick={onResume}><Play size={14} /> Resume</button>
                    ) : (
                        <button className="btn-pause" onClick={onPause}><Pause size={14} /> Pause</button>
                    )}
                    <button className="btn-stop" onClick={onStop}><Square size={14} /> Stop Analysis</button>
                </div>
              </div>
              <div className="feed-viewport">
                {user?.isDemo ? (
                  <video 
                    key={isPaused ? "paused" : "playing"}
                    src="./demo_surveillance.mp4" 
                    autoPlay={!isPaused} 
                    loop 
                    muted 
                    className="feed-img" 
                    style={{ width: '100%', height: '100%', objectFit: 'cover' }} 
                  />
                ) : (
                  <img src={`${API}/video_feed?t=${streamTimestamp}`} alt="Analysis Feed" className="feed-img" />
                )}
              </div>
              <div className="analysis-stats">
                <div className="a-stat"><span>Tracks</span><strong>{stats.active_tracks}</strong></div>
                <div className="a-stat"><span>Alerts</span><strong className="text-red">{stats.total_alerts}</strong></div>
                <div className="a-stat"><span>FPS</span><strong>{stats.fps?.toFixed(1)}</strong></div>
              </div>
              <div className="analysis-actions" style={{ marginTop: '15px' }}>
                 <button className="btn-download" onClick={onDownload}><Download size={14} /> Download Detections Video</button>
              </div>
            </div>
          )}
        </div>
        <div className="upload-sidebar">
          <div className="sidebar-card">
            <h4 className="card-label">DETECTION CLASSES</h4>
            {toggles.map(t => (
              <div key={t.key} className="toggle-row" onClick={() => onFilter(t.key)}>
                <div className="toggle-info">
                  <div className="toggle-dot" style={{ background: t.color }} />
                  <div><div className="toggle-name">{t.label}</div><div className="toggle-desc">{t.desc}</div></div>
                </div>
                <div className={`toggle-switch ${filter === t.key ? 'on' : ''}`}><div className="toggle-knob" /></div>
              </div>
            ))}
          </div>
          <div className="sidebar-card">
            <h4 className="card-label">AI PIPELINE</h4>
            <div className="info-row"><span>Detection</span><span className="text-accent">YOLOv8s</span></div>
            <div className="info-row"><span>Tracker</span><span className="text-accent">DeepSORT</span></div>
            <div className="info-row"><span>Classifier</span><span className="text-accent">3-Class CNN</span></div>
          </div>
        </div>
      </div>
    </div>
  );
};

// ─── GRAPHS PAGE ────────────────────────────────────────────
const GraphsPage = ({ stats, alerts }) => {
  const threatCounts = { HIGH: 0, MEDIUM: 0, LOW: 0, CRITICAL: 0 };
  alerts.forEach(a => { if (a.threat_level && threatCounts[a.threat_level] !== undefined) threatCounts[a.threat_level]++; });
  const maxThreat = Math.max(...Object.values(threatCounts), 1);

  return (
    <div className="page-content animate-fade-in">
      <h2>Model Performance</h2>
      <p className="page-subtitle">Training metrics, detection accuracy & real-time session statistics</p>
      <div className="graphs-grid">
        <div className="stat-card"><div className="stat-icon" style={{ background: '#3b82f618', color: '#3b82f6' }}><Activity size={20} /></div><div className="stat-info"><span className="stat-val">{stats.active_tracks}</span><span className="stat-lbl">Active Tracks</span></div></div>
        <div className="stat-card"><div className="stat-icon" style={{ background: '#ef444418', color: '#ef4444' }}><AlertTriangle size={20} /></div><div className="stat-info"><span className="stat-val">{stats.total_alerts}</span><span className="stat-lbl">Total Alerts</span></div></div>
        <div className="stat-card"><div className="stat-icon" style={{ background: '#10b98118', color: '#10b981' }}><Zap size={20} /></div><div className="stat-info"><span className="stat-val">{stats.fps?.toFixed(1) || '0.0'}</span><span className="stat-lbl">Current FPS</span></div></div>
        <div className="stat-card"><div className="stat-icon" style={{ background: '#f59e0b18', color: '#f59e0b' }}><Eye size={20} /></div><div className="stat-info"><span className="stat-val">{stats.stats?.total_detections || 0}</span><span className="stat-lbl">Total Detections</span></div></div>
      </div>
      <div className="graphs-row">
        <div className="graph-card">
          <h4 className="card-label">ALERT DISTRIBUTION BY THREAT LEVEL</h4>
          <div className="bar-chart">
            {Object.entries(threatCounts).map(([level, count]) => {
              const colors = { CRITICAL: '#dc2626', HIGH: '#ef4444', MEDIUM: '#f59e0b', LOW: '#10b981' };
              return (
                <div key={level} className="bar-row">
                  <span className="bar-label">{level}</span>
                  <div className="bar-track"><div className="bar-fill" style={{ width: `${(count / maxThreat) * 100}%`, background: colors[level] }} /></div>
                  <span className="bar-count">{count}</span>
                </div>
              );
            })}
          </div>
        </div>
        <div className="graph-card">
          <h4 className="card-label">RECENT EVENTS LOG</h4>
          <div className="events-table">
            {alerts.length === 0 ? (
              <div className="empty-state">No events recorded in current session</div>
            ) : (
              alerts.slice(0, 10).map((a, i) => (
                <div key={i} className="event-row">
                  <span className="ev-time">{a.timestamp?.split(' ')[1] || '--'}</span>
                  <span className="ev-class">{a.class_name}</span>
                  <span className="ev-status">{a.status}</span>
                  <span className={`ev-badge level-${a.threat_level?.toLowerCase()}`}>{a.threat_level}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// ─── SETTINGS PAGE ──────────────────────────────────────────
const SettingsPage = ({ user, onStart, streamUrl, setStreamUrl }) => {
  const [config, setConfig] = useState(null);
  const [connecting, setConnecting] = useState(false);
  const [connectMsg, setConnectMsg] = useState('');

  useEffect(() => {
    if (user?.isDemo) {
      setConfig({
        detection: { model: 'YOLOv8x (Demo Sandbox)', confidence: 0.30, iou: 0.45, img_size: 640, filter_mode: 'both' },
        tracking: { max_age: 45, n_init: 3, max_cosine_distance: 0.2, nn_budget: 100 },
        classification: { classes: { 0: 'Authorized Personnel', 1: 'Unauthorized Intruder', 2: 'Suspicious Vehicle' }, confidence_threshold: 0.65 },
        alerts: { cooldown_seconds: 15, threat_levels: { CRITICAL: { min_confidence: 0.8 }, HIGH: { min_confidence: 0.6 }, MEDIUM: { min_confidence: 0.4 } } }
      });
      return;
    }
    axios.get(`${API}/config`).then(r => setConfig(r.data)).catch(() => {});
  }, [user]);

  const handleConnect = async () => {
    setConnecting(true); setConnectMsg('');
    if (user?.isDemo) {
      setTimeout(() => {
        setConnectMsg('Connected successfully (Simulated)');
        setConnecting(false);
      }, 1000);
      return;
    }
    try {
      const res = await axios.post(`${API}/pipeline/start?source=${encodeURIComponent(streamUrl)}`);
      setConnectMsg(res.data.status === 'success' ? 'Connected successfully' : res.data.message);
    } catch (err) {
      setConnectMsg('Connection failed');
    }
    setConnecting(false);
  };

  return (
    <div className="page-content animate-fade-in">
      <h2>System Configuration</h2>
      <p className="page-subtitle">AI pipeline configuration, tracking parameters & hardware setup</p>
      <div className="settings-layout">
        <div className="settings-main">
          <div className="settings-card">
            <h4 className="card-label accent">AERIAL CAMERA FEED</h4>
            <div className="setting-group">
              <label>Stream URL</label>
              <div className="url-input-row">
                <input className="hw-input" value={streamUrl} onChange={e => setStreamUrl(e.target.value)} placeholder="rtsp://..." />
                <button className="btn-connect" onClick={handleConnect} disabled={connecting}>
                  {connecting ? 'Connecting...' : 'Connect'}
                </button>
              </div>
              {connectMsg && <div className="connect-msg">{connectMsg}</div>}
              <p className="setting-hint">Streams via HTTP or RTSP to the ground station for AI processing</p>
            </div>
            <div className="setting-group">
              <label>Architecture</label>
              <div className="arch-text">Camera (Input) → HTTP/RTSP → Laptop (AI Models)</div>
              <p className="setting-hint">Aerial video captured by camera, streamed to ground-level laptop running YOLOv8 + DeepSORT</p>
            </div>
          </div>
          <div className="settings-card">
            <h4 className="card-label accent">AI DETECTION ENGINE</h4>
            <div className="setting-group">
              <label>Primary Model</label>
              <div className="arch-text">{config?.detection?.model || 'YOLOv8s'} (Ultralytics)</div>
              <p className="setting-hint">Real-time object detection for humans & objects — {config?.detection?.confidence || 0.30} confidence threshold</p>
            </div>
            <div className="settings-params">
              <div className="param"><span>Confidence</span><strong>{config?.detection?.confidence || '—'}</strong></div>
              <div className="param"><span>IOU Threshold</span><strong>{config?.detection?.iou || '—'}</strong></div>
              <div className="param"><span>Input Size</span><strong>{config?.detection?.img_size || '—'}px</strong></div>
              <div className="param"><span>Filter Mode</span><strong>{config?.detection?.filter_mode || '—'}</strong></div>
            </div>
          </div>
          <div className="settings-card">
            <h4 className="card-label accent">TRACKING ENGINE</h4>
            {config?.tracking && (
              <div className="settings-params">
                <div className="param"><span>Max Age</span><strong>{config.tracking.max_age} frames</strong></div>
                <div className="param"><span>Init Threshold</span><strong>{config.tracking.n_init} detections</strong></div>
                <div className="param"><span>Cosine Distance</span><strong>{config.tracking.max_cosine_distance}</strong></div>
                <div className="param"><span>NN Budget</span><strong>{config.tracking.nn_budget}</strong></div>
              </div>
            )}
          </div>
        </div>
        <div className="settings-sidebar">
          <div className="sidebar-card">
            <h4 className="card-label">CLASSIFICATION</h4>
            {config?.classification?.classes && Object.entries(config.classification.classes).map(([k, v]) => (
              <div key={k} className="info-row"><span>Class {k}</span><span>{v}</span></div>
            ))}
            <div className="info-row"><span>Threshold</span><span>{config?.classification?.confidence_threshold}</span></div>
          </div>
          <div className="sidebar-card">
            <h4 className="card-label">ALERT CONFIG</h4>
            <div className="info-row"><span>Cooldown</span><span>{config?.alerts?.cooldown_seconds}s</span></div>
            {config?.alerts?.threat_levels && Object.entries(config.alerts.threat_levels).map(([level, data]) => (
              <div key={level} className="info-row"><span>{level}</span><span>≥ {data.min_confidence}</span></div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

// ─── USERS PAGE ───────────────────────────────────────────────
const UsersPage = ({ user, onLogout }) => {
  const [updateData, setUpdateData] = useState({ currentUsername: user?.user || '', newUsername: user?.user || '', newPassword: '' });
  const [addData, setAddData] = useState({ newUsername: '', newPassword: '' });
  const [msg, setMsg] = useState({ type: '', text: '' });

  const handleUpdate = async (e) => {
    e.preventDefault();
    setMsg({ type: 'loading', text: 'Updating credentials...' });
    if (user?.isDemo) {
      setTimeout(() => {
        setMsg({ type: 'success', text: 'Credentials updated (Demo mode). Logging out.' });
        setTimeout(() => onLogout(), 2000);
      }, 1000);
      return;
    }
    try {
      const res = await axios.post(`${API}/users/update`, {
        current_username: user.user,
        new_username: updateData.newUsername,
        new_password: updateData.newPassword
      });
      setMsg({ type: 'success', text: 'Credentials updated. Please log in again.' });
      setTimeout(() => onLogout(), 2000);
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Update failed' });
    }
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    setMsg({ type: 'loading', text: 'Authorizing new user...' });
    if (user?.isDemo) {
      setTimeout(() => {
        setMsg({ type: 'success', text: 'User authorized successfully (Demo mode)' });
        setAddData({ newUsername: '', newPassword: '' });
      }, 1000);
      return;
    }
    try {
      const res = await axios.post(`${API}/users/add`, {
        current_username: user.user,
        new_username: addData.newUsername,
        new_password: addData.newPassword
      });
      setMsg({ type: 'success', text: res.data.message });
      setAddData({ newUsername: '', newPassword: '' });
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Add user failed' });
    }
  };

  return (
    <div className="page-content animate-fade-in">
      <h2>User Management</h2>
      <p className="page-subtitle">Manage your credentials and authorize new personnel</p>
      
      {msg.text && (
        <div className={`status-msg ${msg.type}`} style={{ padding: '12px', marginBottom: '20px', borderRadius: '6px', background: msg.type === 'error' ? '#ef444422' : '#10b98122', border: `1px solid ${msg.type === 'error' ? '#ef4444' : '#10b981'}`, color: msg.type === 'error' ? '#ef4444' : '#10b981' }}>
          {msg.text}
        </div>
      )}

      <div className="settings-layout" style={{ gridTemplateColumns: '1fr 1fr' }}>
        <div className="settings-card">
          <h4 className="card-label accent"><Shield size={16} style={{ display: 'inline', marginRight: '8px', verticalAlign: 'text-bottom' }} />UPDATE MY CREDENTIALS</h4>
          <form onSubmit={handleUpdate} className="user-form">
            <div className="setting-group">
              <label>Current Username</label>
              <input className="hw-input" value={updateData.currentUsername} disabled style={{ opacity: 0.5 }} />
            </div>
            <div className="setting-group">
              <label>New Username</label>
              <input className="hw-input" value={updateData.newUsername} onChange={e => setUpdateData({...updateData, newUsername: e.target.value})} required />
            </div>
            <div className="setting-group">
              <label>New Password</label>
              <input className="hw-input" type="password" value={updateData.newPassword} onChange={e => setUpdateData({...updateData, newPassword: e.target.value})} required minLength={4} />
            </div>
            <button type="submit" className="btn-connect" style={{ width: '100%', marginTop: '10px' }}>Update Credentials</button>
            <p className="setting-hint" style={{ marginTop: '10px' }}>You will be logged out automatically after updating your credentials.</p>
          </form>
        </div>

        <div className="settings-card">
          <h4 className="card-label accent"><Users size={16} style={{ display: 'inline', marginRight: '8px', verticalAlign: 'text-bottom' }} />AUTHORIZE NEW USER</h4>
          <form onSubmit={handleAdd} className="user-form">
            <div className="setting-group">
              <label>New User's Name</label>
              <input className="hw-input" value={addData.newUsername} onChange={e => setAddData({...addData, newUsername: e.target.value})} placeholder="e.g. agent_smith" required />
            </div>
            <div className="setting-group">
              <label>Initial Password</label>
              <input className="hw-input" type="password" value={addData.newPassword} onChange={e => setAddData({...addData, newPassword: e.target.value})} placeholder="Minimum 4 characters" required minLength={4} />
            </div>
            <button type="submit" className="btn-upload-action" style={{ width: '100%', marginTop: '10px' }}>Grant Access</button>
            <p className="setting-hint" style={{ marginTop: '10px' }}>Only currently logged-in administrators can authorize new members.</p>
          </form>
        </div>
      </div>
      <style>{`
        .user-form .setting-group { margin-bottom: 15px; }
        .user-form .hw-input { width: 100%; display: block; margin-top: 5px; box-sizing: border-box; }
      `}</style>
    </div>
  );
};

// ─── MAIN DASHBOARD ─────────────────────────────────────────
const Dashboard = ({ user, onLogout, theme, toggleTheme }) => {
  const [activePage, setActivePage] = useState('home');
  const [stats, setStats] = useState({ active_tracks: 0, total_alerts: 0, fps: 0, stats: {} });
  const [filter, setFilter] = useState('both');
  const [alerts, setAlerts] = useState([]);
  const [wsStatus, setWsStatus] = useState('connecting');
  const [isRunning, setIsRunning] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [streamUrl, setStreamUrl] = useState('rtsp://192.168.1.100:8554/drone');
  const [streamTimestamp, setStreamTimestamp] = useState(Date.now());
  const ws = useRef(null);

  useEffect(() => {
    fetchStatus();
    fetchAlerts();
    connectWS();
    return () => { if (ws.current) ws.current.close(); };
  }, []);

  // Demo Mode Simulation Engine
  useEffect(() => {
    if (!user?.isDemo || !isRunning || isPaused) return;

    const MOCK_ALERT_TEMPLATES = [
      { class_name: 'Unauthorized Personnel', threat_level: 'HIGH', message: 'Person detected in Zone B' },
      { class_name: 'Suspicious Vehicle', threat_level: 'MEDIUM', message: 'Vehicle loitering near perimeter gate' },
      { class_name: 'Fence-climbing Attempt', threat_level: 'CRITICAL', message: 'Postural threat: Intruder climbing fence' },
      { class_name: 'Suspicious Activity', threat_level: 'LOW', message: 'Unrecognized track moving near boundary' },
      { class_name: 'Weapon-carrying Person', threat_level: 'CRITICAL', message: 'Priority-1: Person carrying weapon detected' }
    ];

    const interval = setInterval(() => {
      const newActiveTracks = Math.floor(Math.random() * 5) + 3; // 3 to 7 tracks
      const fpsVal = 29.5 + Math.random();

      setStats(prev => {
        const nextAlerts = prev.total_alerts + (Math.random() > 0.85 ? 1 : 0);
        return {
          active_tracks: newActiveTracks,
          total_alerts: nextAlerts,
          fps: fpsVal,
          stats: {
            ...prev.stats,
            fps: fpsVal,
            uptime_seconds: (prev.stats?.uptime_seconds || 0) + 1,
            gpu_load: Math.floor(Math.random() * 20) + 60,
            vram_usage: 2.8 + Math.random() * 0.4
          }
        };
      });

      if (Math.random() > 0.85) {
        const template = MOCK_ALERT_TEMPLATES[Math.floor(Math.random() * MOCK_ALERT_TEMPLATES.length)];
        const newAlert = {
          ...template,
          id: Math.floor(Math.random() * 10000),
          timestamp: new Date().toLocaleTimeString(),
          gps: `16.2241° N, 80.4503° E`,
          zone_id: 'Zone B-Restricted'
        };
        setAlerts(prev => [newAlert, ...prev.slice(0, 19)]);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [user?.isDemo, isRunning, isPaused]);

  const connectWS = () => {
    if (user?.isDemo) {
      setWsStatus('connected');
      return;
    }
    if (ws.current && ws.current.readyState === WebSocket.OPEN) return;
    ws.current = new WebSocket(`${WS_BASE_URL}/ws`);
    ws.current.onopen = () => setWsStatus('connected');
    ws.current.onclose = () => { setWsStatus('disconnected'); setTimeout(connectWS, 3000); };
    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'state_update') {
        setStats({ active_tracks: data.active_tracks, total_alerts: data.total_alerts, fps: data.stats?.fps || 0, stats: data.stats || {} });
        setAlerts(data.recent_events || []);
        setFilter(data.filter_mode);
        setIsPaused(data.is_paused);
      } else if (data.type === 'alert') {
        setAlerts(prev => [data.event, ...prev.slice(0, 19)]);
      }
    };
  };

  const fetchStatus = async () => {
    if (user?.isDemo) {
      setFilter('both');
      setIsRunning(false);
      setIsPaused(false);
      return;
    }
    try {
      const res = await axios.get(`${API}/status`);
      setFilter(res.data.filter_mode);
      setIsRunning(res.data.is_running);
      setIsPaused(res.data.is_paused || false);
    } catch (err) { console.error(err); }
  };

  const fetchAlerts = async () => {
    if (user?.isDemo) {
      setAlerts([
        { id: 101, class_name: 'Authorized Personnel', threat_level: 'LOW', message: 'Staff member entered perimeter gate', timestamp: '21:30:12', gps: '16.2241° N, 80.4503° E', zone_id: 'Gate 1' },
        { id: 102, class_name: 'Authorized Personnel', threat_level: 'LOW', message: 'Staff member cleared security check', timestamp: '21:32:05', gps: '16.2241° N, 80.4503° E', zone_id: 'Zone A' }
      ]);
      return;
    }
    try {
      const res = await axios.get(`${API}/events?limit=20`);
      setAlerts(res.data.events.reverse());
    } catch (err) { console.error(err); }
  };

  const handleStart = async (source) => {
    if (user?.isDemo) {
      setIsRunning(true);
      setIsPaused(false);
      setAlerts([]);
      setStats({
        active_tracks: 4,
        total_alerts: 0,
        fps: 30.0,
        stats: { fps: 30.0, gpu_load: 65, vram_usage: 2.9, uptime_seconds: 0 }
      });
      return;
    }
    try {
      await axios.post(`${API}/pipeline/stop`);
      const res = await axios.post(`${API}/pipeline/start?source=${encodeURIComponent(source)}`);
      if (res.data?.status === 'success') {
        setIsRunning(true);
        setIsPaused(false);
        setAlerts([]);
        setStreamTimestamp(Date.now());
      } else {
        console.error('Failed to start pipeline:', res.data?.message);
      }
    } catch (err) { console.error(err); }
  };

  const handleStop = async () => {
    if (user?.isDemo) {
      setIsRunning(false);
      setIsPaused(false);
      return;
    }
    try {
      await axios.post(`${API}/pipeline/stop`);
      setIsRunning(false);
      setIsPaused(false);
    } catch (err) { console.error(err); }
  };

  const handlePause = async () => {
    if (user?.isDemo) {
      setIsPaused(true);
      return;
    }
    try {
      await axios.post(`${API}/pipeline/pause`);
      setIsPaused(true);
    } catch (err) { console.error(err); }
  };

  const handleResume = async () => {
    if (user?.isDemo) {
      setIsPaused(false);
      return;
    }
    try {
      await axios.post(`${API}/pipeline/resume`);
      setIsPaused(false);
    } catch (err) { console.error(err); }
  };

  const handleDownload = () => {
    if (user?.isDemo) {
      alert("Downloading Forensic PDF Report (Simulated Demo Template)");
      return;
    }
    window.open(`${API}/pipeline/download`, '_blank');
  };

  const handleFilter = async (mode) => {
    if (user?.isDemo) {
      setFilter(mode);
      return;
    }
    try {
      await axios.post(`${API}/settings/filter?mode=${mode}`);
      setFilter(mode);
    } catch (err) { console.error(err); }
  };

  const handleLogout = async () => {
    if (!user?.isDemo && isRunning) { 
      try { await axios.post(`${API}/pipeline/stop`); } catch {} 
    }
    onLogout();
  };

  const renderPage = () => {
    switch (activePage) {
      case 'home': return <HomePage setActivePage={setActivePage} />;
      case 'live': return <LivePage user={user} stats={stats} isRunning={isRunning} isPaused={isPaused} filter={filter} onStart={handleStart} onStop={handleStop} onPause={handlePause} onResume={handleResume} onFilter={handleFilter} alerts={alerts} wsStatus={wsStatus} streamUrl={streamUrl} setStreamUrl={setStreamUrl} streamTimestamp={streamTimestamp} />;
      case 'upload': return <UploadPage isRunning={isRunning} isPaused={isPaused} onStart={handleStart} onStop={handleStop} onPause={handlePause} onResume={handleResume} onDownload={handleDownload} filter={filter} onFilter={handleFilter} stats={stats} alerts={alerts} streamTimestamp={streamTimestamp} />;
      case 'graphs': return <GraphsPage stats={stats} alerts={alerts} />;
      case 'settings': return <SettingsPage user={user} onStart={handleStart} streamUrl={streamUrl} setStreamUrl={setStreamUrl} />;
      case 'users': return <UsersPage user={user} onLogout={handleLogout} />;
      default: return <HomePage setActivePage={setActivePage} />;
    }
  };

  return (
    <div className="app-shell">
      <NavBar activePage={activePage} setActivePage={setActivePage} user={user} onLogout={handleLogout} theme={theme} toggleTheme={toggleTheme} />
      <main className="app-main">{renderPage()}</main>
      <footer className="app-footer">
        <span className="footer-status">● SYSTEM ONLINE</span>
        <span>AI DRONE SURVEILLANCE v2.4 // YOLOv8 + DeepSORT</span>
      </footer>
    </div>
  );
};

export default Dashboard;
