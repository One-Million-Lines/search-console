import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./index.css";

import Dashboard from "./pages/Dashboard";
import Projects from "./pages/Projects";
import ProjectNew from "./pages/ProjectNew";
import ProjectDashboard from "./pages/ProjectDashboard";
import ProjectSettings from "./pages/ProjectSettings";
import Queries from "./pages/Queries";
import Opportunities from "./pages/Opportunities";
import Clusters from "./pages/Clusters";
import Briefs from "./pages/Briefs";
import BriefEditor from "./pages/BriefEditor";
import Articles from "./pages/Articles";
import ArticleEditor from "./pages/ArticleEditor";
import SettingsPage from "./pages/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/projects" element={<Projects />} />
          <Route path="/projects/new" element={<ProjectNew />} />
          <Route path="/projects/:id" element={<ProjectDashboard />} />
          <Route path="/projects/:id/settings" element={<ProjectSettings />} />
          <Route path="/projects/:id/queries" element={<Queries />} />
          <Route path="/projects/:id/opportunities" element={<Opportunities />} />
          <Route path="/projects/:id/clusters" element={<Clusters />} />
          <Route path="/projects/:id/briefs" element={<Briefs />} />
          <Route path="/projects/:id/briefs/:briefId" element={<BriefEditor />} />
          <Route path="/projects/:id/articles" element={<Articles />} />
          <Route path="/projects/:id/articles/:articleId" element={<ArticleEditor />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>
);
