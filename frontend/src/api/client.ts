import { localizeApiMessage, tr } from "../i18n/translate";
import type { components, paths } from "./schema";

const API_BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

type LoginRequest =
  paths["/users/login"]["post"]["requestBody"]["content"]["application/json"];

type LoginResponse =
  paths["/users/login"]["post"]["responses"][200]["content"]["application/json"];

type RegisterRequest =
  paths["/users/register"]["post"]["requestBody"]["content"]["application/json"];

type CurrentUser =
  paths["/users/me"]["get"]["responses"][200]["content"]["application/json"];

type CodeSent = components["schemas"]["CodeSent"];

type GoogleLoginRequest = components["schemas"]["GoogleLogin"];

type ResetPasswordRequest = components["schemas"]["ResetPassword"];

type Problem = components["schemas"]["ProblemOut"];

// The single problem also carries its statement in other languages.
type ProblemDetail = components["schemas"]["ProblemDetailOut"];

type Submission = components["schemas"]["SubmissionOut"];

type SubmissionCreate = components["schemas"]["SubmissionCreate"];

type SubmissionResult = components["schemas"]["SubmissionResultOut"];

type Run = components["schemas"]["RunOut"];

type RunCase = components["schemas"]["RunCaseOut"];

type RunCreate = components["schemas"]["RunCreate"];

type Sample = components["schemas"]["SampleOut"];

type ProblemHelp = components["schemas"]["ProblemHelpOut"];

type Hint = components["schemas"]["HintOut"];

type CpePaper = components["schemas"]["CpePaperOut"];

type MockExam = components["schemas"]["MockExamOut"];

type MockExamSummary = components["schemas"]["MockExamSummary"];

type ProblemInput = components["schemas"]["ProblemCreate"];

type ProblemStats = components["schemas"]["ProblemStats"];

type TestCaseAdmin = components["schemas"]["TestCaseAdminOut"];

type TestCaseInput = components["schemas"]["TestCaseCreate"];

type CpePaperInput = components["schemas"]["CpePaperCreate"];

type AdminUser = components["schemas"]["AdminUserOut"];

type AdminSubmission = components["schemas"]["AdminSubmissionOut"];

type AdminSubmissionPage = components["schemas"]["AdminSubmissionPage"];

type ChatMessage = components["schemas"]["MessageOut"];

type AdminChatMessage = components["schemas"]["AdminMessageOut"];

type AdminThreadSummary = components["schemas"]["AdminThreadSummary"];

type AdminThread = components["schemas"]["AdminThread"];

type UnreadCount = components["schemas"]["UnreadCount"];

type Inbox = components["schemas"]["Inbox"];

type MessageName = components["schemas"]["MessageName"];

export const SESSION_EXPIRED_EVENT = "yzu-judge:session-expired";

export class ApiError extends Error {
  public readonly status: number;
  // The server's "detail", which is sometimes an object with more than a message.
  public readonly detail: unknown;

  constructor(status: number, message: string, detail: unknown = undefined) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

// Login answers 403 with this when the password was right but the email is unverified.
export interface UnverifiedEmailDetail {
  code: "email_not_verified";
  message: string;
  email: string;
}

export function unverifiedEmail(error: unknown): UnverifiedEmailDetail | null {
  if (!(error instanceof ApiError) || error.status !== 403) return null;
  const detail = error.detail as Partial<UnverifiedEmailDetail> | null;
  return detail?.code === "email_not_verified" && typeof detail.email === "string"
    ? (detail as UnverifiedEmailDetail)
    : null;
}

function getDetail(payload: unknown): unknown {
  return typeof payload === "object" && payload !== null && "detail" in payload
    ? payload.detail
    : undefined;
}

function getErrorMessage(payload: unknown, fallback: string): string {
  const detail = getDetail(payload);

  if (typeof detail === "string") {
    return localizeApiMessage(detail);
  }

  if (typeof detail === "object" && detail !== null && "message" in detail && typeof detail.message === "string") {
    return localizeApiMessage(detail.message);
  }

  return fallback;
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");

  const token = localStorage.getItem("access_token");

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new ApiError(0, tr("Cannot connect to the server. Is the backend running?"));
  }

  const payload: unknown = await response.json().catch(() => null);

  // A rejected token means the session is over. Tell AuthContext so the app
  // signs out cleanly instead of failing request after request.
  if (response.status === 401 && token && path !== "/users/login") {
    window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      getErrorMessage(payload, tr("Request failed ({status})", { status: response.status })),
      getDetail(payload),
    );
  }

  return payload as T;
}

export const authApi = {
  login(data: LoginRequest): Promise<LoginResponse> {
    return request<LoginResponse>("/users/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  // Signs in with the code Google sent back; creates the account the first time.
  google(data: GoogleLoginRequest): Promise<LoginResponse> {
    return request<LoginResponse>("/users/google", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  // Creates an unverified account and emails it a code; verifyEmail signs in.
  register(data: RegisterRequest): Promise<CodeSent> {
    return request<CodeSent>("/users/register", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  verifyEmail(email: string, code: string): Promise<LoginResponse> {
    return request<LoginResponse>("/users/verify-email", {
      method: "POST",
      body: JSON.stringify({ email, code }),
    });
  },

  resendCode(email: string): Promise<CodeSent> {
    return request<CodeSent>("/users/resend-code", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  forgotPassword(email: string): Promise<CodeSent> {
    return request<CodeSent>("/users/password/forgot", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  resetPassword(data: ResetPasswordRequest): Promise<LoginResponse> {
    return request<LoginResponse>("/users/password/reset", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  me(): Promise<CurrentUser> {
    return request<CurrentUser>("/users/me");
  },

  changeUsername(username: string): Promise<CurrentUser> {
    return request<CurrentUser>("/users/me", {
      method: "PATCH",
      body: JSON.stringify({ username }),
    });
  },

  refresh(): Promise<LoginResponse> {
    return request<LoginResponse>("/users/refresh", { method: "POST" });
  },
};

export const problemsApi = {
  list(): Promise<Problem[]> {
    return request<Problem[]>("/problems/");
  },

  get(id: number): Promise<ProblemDetail> {
    return request<ProblemDetail>(`/problems/${id}`);
  },

  samples(id: number): Promise<Sample[]> {
    return request<Sample[]>(`/problems/${id}/samples`);
  },

  // lang picks translated hints and explanation; English needs no parameter.
  help(id: number, lang = "en"): Promise<ProblemHelp> {
    return request<ProblemHelp>(`/problems/${id}/help${lang === "en" ? "" : `?lang=${lang}`}`);
  },

  revealHint(id: number, number: number, lang = "en"): Promise<Hint> {
    return request<Hint>(`/problems/${id}/hints/${number}${lang === "en" ? "" : `?lang=${lang}`}`, { method: "POST" });
  },
};

export const submissionsApi = {
  // Only the signed in user's submissions; the backend filters by token.
  list(): Promise<Submission[]> {
    return request<Submission[]>("/submissions/");
  },

  create(data: SubmissionCreate): Promise<Submission> {
    return request<Submission>("/submissions/", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  get(id: number): Promise<Submission> {
    return request<Submission>(`/submissions/${id}`);
  },

  results(id: number): Promise<SubmissionResult[]> {
    return request<SubmissionResult[]>(`/submissions/${id}/results`);
  },
};

export const cpePapersApi = {
  list(): Promise<CpePaper[]> {
    return request<CpePaper[]>("/cpe-papers/");
  },
};

// Throwaway test runs from the editor: sample tests or one custom input.
export const runsApi = {
  create(data: RunCreate): Promise<Run> {
    return request<Run>("/runs/", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  get(id: number): Promise<Run> {
    return request<Run>(`/runs/${id}`);
  },
};

export const mockExamsApi = {
  start(paperId: number): Promise<MockExam> {
    return request<MockExam>("/mock-exams/", {
      method: "POST",
      body: JSON.stringify({ paper_id: paperId }),
    });
  },

  list(): Promise<MockExamSummary[]> {
    return request<MockExamSummary[]>("/mock-exams/");
  },

  active(): Promise<MockExam | null> {
    return request<MockExam | null>("/mock-exams/active");
  },

  get(id: number): Promise<MockExam> {
    return request<MockExam>(`/mock-exams/${id}`);
  },

  finish(id: number): Promise<MockExam> {
    return request<MockExam>(`/mock-exams/${id}/finish`, { method: "POST" });
  },
};

// The signed in student's one conversation with the YZU Judge team.
export const messagesApi = {
  list(): Promise<ChatMessage[]> {
    return request<ChatMessage[]>("/messages");
  },

  // open is false until the team writes first; students can only reply.
  unread(): Promise<Inbox> {
    return request<Inbox>("/messages/unread");
  },

  markRead(): Promise<unknown> {
    return request("/messages/read", { method: "POST" });
  },

  send(body: string): Promise<ChatMessage> {
    return request<ChatMessage>("/messages", { method: "POST", body: JSON.stringify({ body }) });
  },
};

// Everything here needs an admin token; the backend checks it.
export const adminApi = {
  threads(): Promise<AdminThreadSummary[]> {
    return request<AdminThreadSummary[]>("/admin/messages");
  },

  unreadMessages(): Promise<UnreadCount> {
    return request<UnreadCount>("/admin/messages/unread");
  },

  // The name students see on this admin's messages; null shows "YZU Judge team".
  messageName(): Promise<MessageName> {
    return request<MessageName>("/admin/messages/name");
  },

  setMessageName(displayName: string): Promise<MessageName> {
    return request<MessageName>("/admin/messages/name", {
      method: "PUT",
      body: JSON.stringify({ display_name: displayName }),
    });
  },

  thread(userId: number): Promise<AdminThread> {
    return request<AdminThread>(`/admin/messages/${userId}`);
  },

  markThreadRead(userId: number): Promise<unknown> {
    return request(`/admin/messages/${userId}/read`, { method: "POST" });
  },

  sendMessage(userId: number, body: string): Promise<AdminChatMessage> {
    return request<AdminChatMessage>(`/admin/messages/${userId}`, { method: "POST", body: JSON.stringify({ body }) });
  },

  users(): Promise<AdminUser[]> {
    return request<AdminUser[]>("/admin/users");
  },

  verifyUser(id: number): Promise<unknown> {
    return request(`/admin/users/${id}/verify`, { method: "POST" });
  },

  submissions(page: number, limit: number, userId?: number): Promise<AdminSubmissionPage> {
    const query = new URLSearchParams({ page: String(page), limit: String(limit) });
    if (userId != null) query.set("user_id", String(userId));
    return request<AdminSubmissionPage>(`/admin/submissions?${query}`);
  },

  createProblem(data: ProblemInput): Promise<Problem> {
    return request<Problem>("/problems/", { method: "POST", body: JSON.stringify(data) });
  },

  updateProblem(id: number, data: ProblemInput): Promise<Problem> {
    return request<Problem>(`/problems/${id}`, { method: "PUT", body: JSON.stringify(data) });
  },

  deleteProblem(id: number): Promise<unknown> {
    return request(`/problems/${id}`, { method: "DELETE" });
  },

  publish(id: number): Promise<Problem> {
    return request<Problem>(`/problems/${id}/publish`, { method: "POST" });
  },

  unpublish(id: number): Promise<Problem> {
    return request<Problem>(`/problems/${id}/unpublish`, { method: "POST" });
  },

  stats(): Promise<ProblemStats[]> {
    return request<ProblemStats[]>("/problems/admin/stats");
  },

  tests(problemId: number): Promise<TestCaseAdmin[]> {
    return request<TestCaseAdmin[]>(`/problems/${problemId}/testcases/admin`);
  },

  addTests(problemId: number, tests: TestCaseInput[]): Promise<TestCaseAdmin[]> {
    return request<TestCaseAdmin[]>(`/problems/${problemId}/testcases/bulk`, {
      method: "POST",
      body: JSON.stringify(tests),
    });
  },

  setSample(problemId: number, testId: number, isSample: boolean, order: number | null): Promise<TestCaseAdmin> {
    return request<TestCaseAdmin>(`/problems/${problemId}/testcases/${testId}`, {
      method: "PATCH",
      body: JSON.stringify({ is_sample: isSample, sample_order: order }),
    });
  },

  deleteTest(problemId: number, testId: number): Promise<unknown> {
    return request(`/problems/${problemId}/testcases/${testId}`, { method: "DELETE" });
  },

  createPaper(data: CpePaperInput): Promise<CpePaper> {
    return request<CpePaper>("/cpe-papers/", { method: "POST", body: JSON.stringify(data) });
  },

  updatePaper(id: number, data: CpePaperInput): Promise<CpePaper> {
    return request<CpePaper>(`/cpe-papers/${id}`, { method: "PUT", body: JSON.stringify(data) });
  },

  deletePaper(id: number): Promise<unknown> {
    return request(`/cpe-papers/${id}`, { method: "DELETE" });
  },
};

export type {
  AdminChatMessage,
  AdminSubmission,
  AdminSubmissionPage,
  AdminThread,
  AdminThreadSummary,
  ChatMessage,
  AdminUser,
  CpePaper,
  CpePaperInput,
  ProblemInput,
  ProblemStats,
  TestCaseAdmin,
  TestCaseInput,
  MockExam,
  MockExamSummary,
  CurrentUser,
  LoginRequest,
  RegisterRequest,
  LoginResponse,
  Problem,
  ProblemDetail,
  ProblemHelp,
  Run,
  RunCase,
  RunCreate,
  Sample,
  Submission,
  SubmissionResult,
};
