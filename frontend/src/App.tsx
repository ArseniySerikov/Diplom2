import { NavLink, Route, Routes, Navigate } from "react-router-dom";
import { SearchPage } from "./pages/SearchPage";
import { DocumentsPage } from "./pages/DocumentsPage";

export default function App() {
  return (
    <div className="app-shell">
      <header>
        <h1>Семантичний пошук</h1>
        <p className="muted">
          Корпус документів, чанкінг, вектори в Qdrant, схожість (cosine).
        </p>
        <nav className="top">
          <NavLink
            to="/"
            className={({ isActive }) => (isActive ? "active" : undefined)}
            end
          >
            Пошук
          </NavLink>
          <NavLink
            to="/documents"
            className={({ isActive }) => (isActive ? "active" : undefined)}
          >
            Документи
          </NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
