import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import RequireAdmin from "./auth/RequireAdmin";
import RequireAuth from "./auth/RequireAuth";
import Account from "./pages/Account";
import ForgotPassword from "./pages/ForgotPassword";
import VerifyEmail from "./pages/VerifyEmail";
import GoogleCallback from "./pages/GoogleCallback";
import Landing from "./pages/Landing";
import Learn from "./pages/Learn";
import Legal from "./pages/Legal";
import Login from "./pages/Login";
import Messages from "./pages/Messages";
import MockHome from "./pages/MockHome";
import NotFound from "./pages/NotFound";
import Problems from "./pages/Problems";
import Register from "./pages/Register";
import Submissions from "./pages/Submissions";

// The editor and Markdown renderer are heavy, so load them only here.
const ProblemPage = lazy(() => import("./pages/ProblemPage"));
const Lesson = lazy(() => import("./pages/Lesson"));
const SubmissionDetail = lazy(() => import("./pages/SubmissionDetail"));
const MockExamPage = lazy(() => import("./pages/MockExamPage"));
const AdminProblems = lazy(() => import("./pages/admin/AdminProblems"));
const AdminProblemEdit = lazy(() => import("./pages/admin/AdminProblemEdit"));
const AdminPapers = lazy(() => import("./pages/admin/AdminPapers"));
const AdminPaperEdit = lazy(() => import("./pages/admin/AdminPaperEdit"));
const AdminUsers = lazy(() => import("./pages/admin/AdminUsers"));
const AdminSubmissions = lazy(() => import("./pages/admin/AdminSubmissions"));
const AdminMessages = lazy(() => import("./pages/admin/AdminMessages"));
const AdminMessageThread = lazy(() => import("./pages/admin/AdminMessageThread"));

const pageFallback = <div className="min-h-svh bg-ink-0" />;

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/auth/google" element={<GoogleCallback />} />
          <Route path="/verify-email" element={<VerifyEmail />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/problems" element={<Problems />} />
          <Route
            path="/problems/:id"
            element={
              <Suspense fallback={<div className="min-h-svh bg-ink-0" />}>
                <ProblemPage />
              </Suspense>
            }
          />
          <Route path="/learn" element={<Learn />} />
          <Route
            path="/learn/:slug"
            element={
              <Suspense fallback={pageFallback}>
                <Lesson />
              </Suspense>
            }
          />
          <Route path="/privacy" element={<Legal kind="privacy" />} />
          <Route path="/terms" element={<Legal kind="terms" />} />
          <Route element={<RequireAuth />}>
            <Route path="/account" element={<Account />} />
            <Route path="/submissions" element={<Submissions />} />
            <Route path="/messages" element={<Messages />} />
            <Route path="/mock" element={<MockHome />} />
            <Route
              path="/mock/:id"
              element={
                <Suspense fallback={<div className="min-h-svh bg-ink-0" />}>
                  <MockExamPage />
                </Suspense>
              }
            />
            <Route
              path="/submissions/:id"
              element={
                <Suspense fallback={<div className="min-h-svh bg-ink-0" />}>
                  <SubmissionDetail />
                </Suspense>
              }
            />
          </Route>
          <Route element={<RequireAdmin />}>
            <Route path="/admin" element={<Navigate to="/admin/problems" replace />} />
            <Route path="/admin/problems" element={<Suspense fallback={pageFallback}><AdminProblems /></Suspense>} />
            <Route path="/admin/problems/:id" element={<Suspense fallback={pageFallback}><AdminProblemEdit /></Suspense>} />
            <Route path="/admin/papers" element={<Suspense fallback={pageFallback}><AdminPapers /></Suspense>} />
            <Route path="/admin/papers/:id" element={<Suspense fallback={pageFallback}><AdminPaperEdit /></Suspense>} />
            <Route path="/admin/users" element={<Suspense fallback={pageFallback}><AdminUsers /></Suspense>} />
            <Route path="/admin/submissions" element={<Suspense fallback={pageFallback}><AdminSubmissions /></Suspense>} />
            <Route path="/admin/messages" element={<Suspense fallback={pageFallback}><AdminMessages /></Suspense>} />
            <Route path="/admin/messages/:userId" element={<Suspense fallback={pageFallback}><AdminMessageThread /></Suspense>} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
