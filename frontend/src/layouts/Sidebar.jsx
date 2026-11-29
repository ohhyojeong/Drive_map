import { Activity, CarFront, ChartNoAxesCombined, Database, Eye, Search } from "lucide-react";

const links = [
  { id: "overview", label: "Overview", icon: Activity },
  { id: "datasets", label: "Datasets", icon: Database },
  { id: "viewer", label: "Image viewer", icon: Eye },
  { id: "runs", label: "Model runs", icon: CarFront },
  { id: "failures", label: "Failure analysis", icon: Search },
  { id: "compare", label: "Comparison", icon: ChartNoAxesCombined },
];

export default function Sidebar({ active, onNavigate }) {
  return (
    <aside className="sidebar">
      <a className="brand" href="#" onClick={(event) => { event.preventDefault(); onNavigate("overview"); }}>
        <span className="brand-mark"><CarFront size={20} /></span>
        <span>Drive<span className="brand-accent">Lab</span><small>AI DATA PLATFORM</small></span>
      </a>
      <p className="nav-caption">WORKSPACE</p>
      <nav className="nav-list" aria-label="Main navigation">
        {links.map(({ id, label, icon: Icon }) => (
          <button key={id} className={`nav-item ${active === id ? "active" : ""}`} onClick={() => onNavigate(id)}>
            <Icon size={17} strokeWidth={1.8} /><span>{label}</span>
          </button>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <div className="connection"><span className="status-dot" /> API connection <span className="connection-label">LOCAL</span></div>
        <p>PERSONAL WORKSPACE</p>
      </div>
    </aside>
  );
}
