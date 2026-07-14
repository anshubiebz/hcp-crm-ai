import React, { useState } from 'react';
import HCPSelector from './HCPSelector';
import StructuredForm from './StructuredForm';
import ChatInterface from './ChatInterface';
import InteractionHistory from './InteractionHistory';

export default function LogInteractionScreen() {
  const [mode, setMode] = useState('form'); // 'form' | 'chat'

  return (
    <div>
      <div className="card">
        <HCPSelector />
      </div>

      <div className="mode-toggle">
        <button className={mode === 'form' ? 'active' : ''} onClick={() => setMode('form')}>
          📝 Structured Form
        </button>
        <button className={mode === 'chat' ? 'active' : ''} onClick={() => setMode('chat')}>
          💬 Chat with Agent
        </button>
      </div>

      <div className="card">
        <div className="section-title">
          {mode === 'form' ? 'Log Interaction — Structured Form' : 'Log Interaction — Conversational Agent'}
        </div>
        {mode === 'form' ? <StructuredForm /> : <ChatInterface />}
      </div>

      <InteractionHistory />
    </div>
  );
}
