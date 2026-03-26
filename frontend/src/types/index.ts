export interface User {
  id: number;
  name: string;
  email: string;
  role: "teacher" | "admin";
}

export interface Question {
  question: string;
  options: string[];
  answer: number;
  topic: string;
  explanation?: string | null;
  image_data?: string | null;
}

export interface PublicQuestion {
  question: string;
  options: string[];
  topic: string;
  explanation?: string | null;
  image_data?: string | null;
}

export interface TestItem {
  id: number;
  title: string;
  questions_json: Question[];
  duration_minutes: number;
  active_from: string;
  active_until: string;
  link_uuid: string;
  creator_id: number;
  creator_name?: string | null;
  group_id?: number | null;
  group_name?: string | null;
  result_count: number;
  question_count: number;
  is_active: boolean;
}

export interface PublicTest {
  id: number;
  title: string;
  questions_json: PublicQuestion[];
  duration_minutes: number;
  active_until: string;
  max_allowed_violations: number;
  group_name?: string | null;
  group_weekday?: number | null;
  group_timezone?: string | null;
  available_groups?: GroupOption[];
}

export interface ResultItem {
  id: number;
  test_id: number;
  student_name: string;
  student_group_id?: number | null;
  student_group_name?: string | null;
  score: number;
  violations: number;
  answers_json: Array<number | null>;
  status: string;
  submitted_at: string;
  test?: {
    id: number;
    title: string;
  };
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ImportedTestPreview {
  title: string;
  questions_json: Question[];
  detected_question_count: number;
}

export interface OverviewMetric {
  tests_count: number;
  active_tests_count: number;
  submissions_count: number;
  average_score: number;
  pass_rate: number;
}

export interface TopicPerformance {
  topic: string;
  attempts: number;
  correct: number;
  success_rate: number;
}

export interface StudentPerformance {
  student_name: string;
  exams_taken: number;
  average_score: number;
  latest_status: string;
  strengths: string[];
  weaknesses: string[];
  group_id?: number | null;
  group_name?: string | null;
}

export interface TestPerformance {
  test_id: number;
  title: string;
  attempts: number;
  average_score: number;
  pass_rate: number;
}

export interface GroupPerformance {
  group_id: number;
  group_name: string;
  attempts: number;
  average_score: number;
  pass_rate: number;
}

export interface GroupItem {
  id: number;
  name: string;
  class_weekday: number;
  weekday_name: string;
  starts_on: string;
  ends_on: string;
  timezone: string;
  creator_id: number;
  tests_count: number;
  is_active_today: boolean;
}

export interface GroupOption {
  id: number;
  name: string;
}

export interface GroupStudent {
  student_name: string;
  group_id?: number | null;
  group_name?: string | null;
  attempts: number;
  average_score: number;
  pass_count: number;
  fail_count: number;
  cheat_count: number;
  latest_submission?: string | null;
}

export interface StudentTopicInsight {
  topic: string;
  attempts: number;
  correct: number;
  success_rate: number;
}

export interface StudentDashboard {
  student_name: string;
  group_id?: number | null;
  group_name?: string | null;
  attempts: number;
  average_score: number;
  pass_count: number;
  fail_count: number;
  cheat_count: number;
  strengths: string[];
  weaknesses: string[];
  topic_performance: StudentTopicInsight[];
  recent_results: ResultItem[];
}

export interface TeacherAnalytics {
  overview: OverviewMetric;
  topic_performance: TopicPerformance[];
  student_performance: StudentPerformance[];
  test_performance: TestPerformance[];
  group_performance: GroupPerformance[];
  recent_results: ResultItem[];
}

export interface AdminCounts {
  users_count: number;
  teachers_count: number;
  admins_count: number;
  groups_count: number;
  tests_count: number;
  submissions_count: number;
}

export interface AdminUser {
  id: number;
  name: string;
  email: string;
  role: "teacher" | "admin";
  tests_count: number;
  submissions_count: number;
  average_score: number;
}

export interface AdminTeacher {
  teacher_id: number;
  teacher_name: string;
  email: string;
  tests_count: number;
  submissions_count: number;
  average_score: number;
  pass_rate: number;
}

export interface AdminStudent {
  student_name: string;
  attempts: number;
  average_score: number;
  most_recent_submission?: string | null;
}

export interface AdminOverview {
  counts: AdminCounts;
  users: AdminUser[];
  teachers: AdminTeacher[];
  students: AdminStudent[];
  recent_results: ResultItem[];
}

export interface CodingTestCase {
  input: string;
  expected_output: string;
  is_hidden: boolean;
}

export interface CodingChallenge {
  id: number;
  title: string;
  description: string;
  function_name: string;
  starter_code: string;
  language: string;
  duration_minutes: number;
  active_from: string;
  active_until: string;
  link_uuid: string;
  creator_id: number;
  group_id?: number | null;
  group_name?: string | null;
  submissions_count: number;
  is_active: boolean;
  test_cases_json: CodingTestCase[];
}

export interface PublicCodingTestCase {
  input: string;
  expected_output: string;
}

export interface PublicCodingChallenge {
  id: number;
  title: string;
  description: string;
  function_name: string;
  starter_code: string;
  language: string;
  duration_minutes: number;
  active_until: string;
  max_allowed_violations: number;
  group_name?: string | null;
  available_groups: GroupOption[];
  visible_test_cases: PublicCodingTestCase[];
}

export interface CodingCaseResult {
  input: string;
  expected_output: string;
  actual_output?: string | null;
  passed: boolean;
  error?: string | null;
  is_hidden: boolean;
}

export interface CodingExecution {
  passed_count: number;
  total_count: number;
  status: string;
  results_json: CodingCaseResult[];
}

export interface CodingSubmission {
  id: number;
  challenge_id: number;
  student_name: string;
  student_group_id?: number | null;
  student_group_name?: string | null;
  passed_count: number;
  total_count: number;
  violations: number;
  status: string;
  results_json: CodingCaseResult[];
  submitted_at: string;
}

export interface CodingStudentSummary {
  student_name: string;
  student_group_id?: number | null;
  student_group_name?: string | null;
  attempts: number;
  average_pass_rate: number;
  best_pass_rate: number;
  pass_count: number;
  fail_count: number;
  cheat_count: number;
  total_violations: number;
  latest_status: string;
  latest_submission?: string | null;
}

export interface CodingCasePerformance {
  label: string;
  input: string;
  expected_output: string;
  is_hidden: boolean;
  attempts: number;
  pass_count: number;
  pass_rate: number;
}

export interface CodingStudentDashboard {
  challenge_id: number;
  challenge_title: string;
  student_name: string;
  student_group_id?: number | null;
  student_group_name?: string | null;
  attempts: number;
  average_pass_rate: number;
  best_pass_rate: number;
  pass_count: number;
  fail_count: number;
  cheat_count: number;
  total_violations: number;
  latest_status: string;
  latest_submission?: string | null;
  case_performance: CodingCasePerformance[];
  recent_submissions: CodingSubmission[];
}
