import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import { AdminShellSkeleton } from "./components/Widgets";
import Audit from "./pages/Audit";
import Commerce from "./pages/Commerce";
import CommerceSettings from "./pages/CommerceSettings";
import PaymentGateways from "./pages/PaymentGateways";
import Installations from "./pages/Installations";
import Plans from "./pages/Plans";
import Sales from "./pages/Sales";
import Staff from "./pages/Staff";
import Subscriptions from "./pages/Subscriptions";
import Dashboard from "./pages/Dashboard";
import Jobs from "./pages/Jobs";
import Logs from "./pages/Logs";
import Login from "./pages/Login";
import HelpArticleEditor from "./pages/HelpArticleEditor";
import HelpArticles from "./pages/HelpArticles";
import HelpCategories from "./pages/HelpCategories";
import HelpErrorCodes from "./pages/HelpErrorCodes";
import HelpMediaPage from "./pages/HelpMedia";
import JalaseNegarReleaseEditor from "./pages/JalaseNegarReleaseEditor";
import JalaseNegarDownloads from "./pages/JalaseNegarDownloads";
import JalaseAchievements from "./pages/JalaseAchievements";
import JalaseStoreSkus from "./pages/JalaseStoreSkus";
import JalaseCustomers from "./pages/JalaseCustomers";
import JalaseOutputTypes from "./pages/JalaseOutputTypes";
import JalasePush from "./pages/JalasePush";
import JalaseSedasanjIntro from "./pages/JalaseSedasanjIntro";
import JalaseNegarReleases from "./pages/JalaseNegarReleases";
import ModelReleases from "./pages/ModelReleases";
import ModuleFleet from "./pages/ModuleFleet";
import ModuleReleaseEditor from "./pages/ModuleReleaseEditor";
import ModuleReleases from "./pages/ModuleReleases";
import Packages from "./pages/Packages";
import TokenPackages from "./pages/TokenPackages";
import Settings from "./pages/Settings";
import PlatformBackups from "./pages/PlatformBackups";
import MessengerDefaultBots from "./pages/MessengerDefaultBots";
import MessengerSettings from "./pages/MessengerSettings";
import SitePages from "./pages/SitePages";
import TenantDetailPage from "./pages/TenantDetail";
import Tenants from "./pages/Tenants";
import Users from "./pages/Users";
import TenantDatabases from "./pages/TenantDatabases";

export default function App() {
  const { session, loading } = useAuth();

  if (loading) return <AdminShellSkeleton />;
  if (!session) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/tenants" element={<Tenants />} />
        <Route path="/users" element={<Users />} />
        <Route path="/tenants/:tenantId" element={<TenantDetailPage />} />
        <Route path="/tenant-databases" element={<TenantDatabases />} />
        <Route path="/jobs" element={<Jobs />} />
        <Route path="/logs" element={session.role === "super_admin" ? <Logs /> : <Navigate to="/" replace />} />
        <Route path="/packages" element={<Packages />} />
        <Route path="/token-packages" element={<TokenPackages />} />
        <Route path="/plans" element={<Plans />} />
        <Route path="/subscriptions" element={<Subscriptions />} />
        <Route path="/commerce" element={<Commerce />} />
        <Route path="/sales" element={<Sales />} />
        <Route path="/installations" element={<Installations />} />
        <Route path="/jalase-negar-push" element={session.role === "super_admin" ? <JalasePush /> : <Navigate to="/" replace />} />
        <Route path="/jalase-negar-customers" element={<JalaseCustomers />} />
        <Route path="/jalase-negar-store" element={session.role === "super_admin" ? <JalaseStoreSkus /> : <Navigate to="/" replace />} />
        <Route path="/jalase-negar-badges" element={session.role === "super_admin" ? <JalaseAchievements /> : <Navigate to="/" replace />} />
        <Route path="/jalase-negar-categories" element={session.role === "super_admin" ? <JalaseOutputTypes /> : <Navigate to="/" replace />} />
        <Route path="/jalase-negar-downloads" element={session.role === "super_admin" ? <JalaseNegarDownloads /> : <Navigate to="/" replace />} />
        <Route path="/jalase-negar-releases" element={<JalaseNegarReleases />} />
        <Route path="/model-releases" element={<ModelReleases />} />
        <Route path="/jalase-negar-releases/:releaseId" element={<JalaseNegarReleaseEditor />} />
        <Route path="/module-releases" element={<ModuleReleases />} />
        <Route path="/module-releases/:releaseId" element={<ModuleReleaseEditor />} />
        <Route path="/module-fleet" element={<ModuleFleet />} />
        <Route path="/help" element={<Navigate to="/help/articles" replace />} />
        <Route path="/help/articles" element={<HelpArticles />} />
        <Route path="/help/articles/:articleId" element={<HelpArticleEditor />} />
        <Route path="/help/error-codes" element={<HelpErrorCodes />} />
        <Route path="/help/categories" element={<HelpCategories />} />
        <Route path="/help/media" element={<HelpMediaPage />} />
        <Route path="/staff" element={<Staff />} />
        <Route path="/commerce-settings" element={<CommerceSettings />} />
        <Route path="/payment-gateways" element={<PaymentGateways />} />
        <Route path="/audit" element={<Audit />} />
        <Route path="/jalase-negar-intro" element={session.role === "super_admin" ? <JalaseSedasanjIntro /> : <Navigate to="/" replace />} />
        <Route path="/site-pages" element={<SitePages />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/settings/platform-backups" element={session.role === "super_admin" ? <PlatformBackups /> : <Navigate to="/settings" replace />} />
        <Route path="/messenger-settings" element={<MessengerSettings />} />
        <Route path="/messenger-default-bots" element={<MessengerDefaultBots />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
