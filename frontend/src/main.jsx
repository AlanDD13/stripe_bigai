import React from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/manrope';
import App from './App.jsx';
import Landing from './Landing.jsx';
import './styles.css';

const Screen = /^\/pitch\/?$/.test(window.location.pathname) ? Landing : App;
if (Screen === Landing) document.title = 'SpendLock AI · Agentic spending under control';

createRoot(document.getElementById('root')).render(<React.StrictMode><Screen /></React.StrictMode>);
