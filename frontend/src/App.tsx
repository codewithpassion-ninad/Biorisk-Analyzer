import { useState, useEffect } from 'react';
import Login from './components/Login';
import Register from './components/Register';
import Dashboard from './components/Dashboard';
import './App.css';

type View = 'login' | 'register' | 'dashboard';

function App() {
  // 1. Force the initial view to be 'dashboard' instead of 'login'
  const [view, setView] = useState<View>('dashboard');
  
  // 2. Provide a mock token so the Dashboard doesn't crash if it expects one
  const [token, setToken] = useState<string | null>('mock-testing-token');

  /* --- AUTHENTICATION LOGIC COMMENTED OUT FOR TESTING ---
  useEffect(() => {
    // Check if user is already logged in
    const savedToken = localStorage.getItem('token');
    if (savedToken) {
      setToken(savedToken);
      setView('dashboard');
    }
  }, []);

  const handleLoginSuccess = (newToken: string) => {
    setToken(newToken);
    setView('dashboard');
  };

  const handleRegisterSuccess = (newToken: string) => {
    setToken(newToken);
    setView('dashboard');
  };
  -------------------------------------------------------- */

  const handleLogout = () => {
    // Keeps logout working so you can return to the login screen if needed
    localStorage.removeItem('token');
    setToken(null);
    setView('login');
  };

  // 3. Removed the strict `&& token` check so the Dashboard renders immediately
  if (view === 'dashboard') {
    return <Dashboard token={token || 'mock'} onLogout={handleLogout} />;
  }

  if (view === 'register') {
    return (
      <Register
        onRegisterSuccess={(t) => { setToken(t); setView('dashboard') }}
        onSwitchToLogin={() => setView('login')}
      />
    );
  }

  return (
    <Login
      onLoginSuccess={(t) => { setToken(t); setView('dashboard') }}
      onSwitchToRegister={() => setView('register')}
    />
  );
}

export default App;