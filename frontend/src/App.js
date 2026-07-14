import React from 'react';
import LogInteractionScreen from './components/LogInteractionScreen';

function App() {
  return (
    <div className="app-shell">
      <div className="app-header">
        <h1>HCP Interaction Log</h1>
        <p>AI-first CRM &mdash; log field visits via a structured form or a conversational agent.</p>
      </div>
      <LogInteractionScreen />
    </div>
  );
}

export default App;
