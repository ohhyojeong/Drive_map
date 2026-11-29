import { useState } from "react";
import { Bell, ChevronDown, Command } from "lucide-react";

import Sidebar from "./layouts/Sidebar.jsx";
import ComparePage from "./pages/ComparePage.jsx";
import DatasetsPage from "./pages/DatasetsPage.jsx";
import FailuresPage from "./pages/FailuresPage.jsx";
import OverviewPage from "./pages/OverviewPage.jsx";
import RunsPage from "./pages/RunsPage.jsx";
import ViewerPage from "./pages/ViewerPage.jsx";

const pageTitles = {
  overview: "Overview",
  datasets: "Datasets",
  viewer: "Image viewer",
  runs: "Model runs",
  failures: "Failure analysis",
  compare: "Comparison",
};

export default function App() {
  const [active, setActive] = useState("overview");
  const [viewerSelection, setViewerSelection] = useState({ dataset: "", image: "", run: "" });

  function openViewer(dataset, image, run = "") {
    setViewerSelection({ dataset: dataset || "", image: image || "", run });
    setActive("viewer");
  }

  return (
    <div className="app-shell">
      <Sidebar active={active} onNavigate={setActive} />
      <main className="main-area">
        <div className="topbar"><div className="breadcrumbs"><span>WORKSPACE</span><b>/</b>{pageTitles[active]}</div><div className="topbar-actions"><span className="topbar-chip"><span className="status-dot" /> Local development</span><button className="icon-button" aria-label="Notifications"><Bell size={17} /></button><div className="avatar">AD</div><ChevronDown size={14} className="chevron" /></div></div>
        <div className="page-content">
          {active === "overview" && <OverviewPage />}
          {active === "datasets" && <DatasetsPage onOpenViewer={openViewer} />}
          {active === "viewer" && <ViewerPage key={`${viewerSelection.dataset}-${viewerSelection.image}-${viewerSelection.run}`} initialDataset={viewerSelection.dataset} initialImage={viewerSelection.image} initialRun={viewerSelection.run} />}
          {active === "runs" && <RunsPage />}
          {active === "failures" && <FailuresPage onOpenViewer={(dataset, image, run) => openViewer(dataset, image, run)} />}
          {active === "compare" && <ComparePage />}
          <footer className="page-footer"><span>DRIVELAB · AUTONOMOUS DRIVING AI DATA PLATFORM</span><span><Command size={12} /> Personal research workspace</span></footer>
        </div>
      </main>
    </div>
  );
}
