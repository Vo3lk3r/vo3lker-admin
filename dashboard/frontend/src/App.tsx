import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Wallboard from './pages/Wallboard';
import Operator from './pages/Operator';
import Incident from './pages/Incident';
import Review from './pages/Review';
import Agents from './pages/Agents';
import Tasks from './pages/Tasks';
import Marketplace from './pages/Marketplace';
import Traces from './pages/Traces';
import MemoryExplorer from './pages/MemoryExplorer';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Wallboard />} />
          <Route path="operator" element={<Operator />} />
          <Route path="incident" element={<Incident />} />
          <Route path="review" element={<Review />} />
          <Route path="agents" element={<Agents />} />
          <Route path="tasks" element={<Tasks />} />
          <Route path="marketplace" element={<Marketplace />} />
          <Route path="traces" element={<Traces />} />
          <Route path="memory" element={<MemoryExplorer />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
