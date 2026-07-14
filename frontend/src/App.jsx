import LogInteractionScreen from "./pages/LogInteractionScreen";

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__brand">AI-First CRM</div>
        <div className="app-header__module">HCP Module · Log Interaction</div>
      </header>
      <main className="app-main">
        <LogInteractionScreen />
      </main>
    </div>
  );
}
