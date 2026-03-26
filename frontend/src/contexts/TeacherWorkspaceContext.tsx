import axios from "axios";
import {
  createContext,
  startTransition,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { api } from "../api/client";
import type {
  CodingChallenge,
  GroupItem,
  ResultItem,
  TeacherAnalytics,
  TestItem,
} from "../types";

interface TeacherWorkspaceContextValue {
  tests: TestItem[];
  results: ResultItem[];
  analytics: TeacherAnalytics | null;
  groups: GroupItem[];
  codingChallenges: CodingChallenge[];
  isLoading: boolean;
  error: string;
  refreshWorkspace: (options?: { showLoading?: boolean; silent?: boolean }) => Promise<void>;
  setError: (value: string) => void;
}

const TeacherWorkspaceContext = createContext<TeacherWorkspaceContextValue | undefined>(undefined);

export function TeacherWorkspaceProvider({ children }: { children: ReactNode }) {
  const [tests, setTests] = useState<TestItem[]>([]);
  const [results, setResults] = useState<ResultItem[]>([]);
  const [analytics, setAnalytics] = useState<TeacherAnalytics | null>(null);
  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [codingChallenges, setCodingChallenges] = useState<CodingChallenge[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  async function refreshWorkspace(options?: { showLoading?: boolean; silent?: boolean }) {
    const showLoading = options?.showLoading ?? true;
    const silent = options?.silent ?? false;

    if (showLoading) {
      setIsLoading(true);
    }
    if (!silent) {
      setError("");
    }

    try {
      const [testsResponse, resultsResponse, analyticsResponse, groupsResponse, codingResponse] =
        await Promise.all([
          api.get<TestItem[]>("/tests"),
          api.get<ResultItem[]>("/results"),
          api.get<TeacherAnalytics>("/results/analytics"),
          api.get<GroupItem[]>("/groups"),
          api.get<CodingChallenge[]>("/coding-challenges"),
        ]);

      startTransition(() => {
        setTests(testsResponse.data);
        setResults(resultsResponse.data);
        setAnalytics(analyticsResponse.data);
        setGroups(groupsResponse.data);
        setCodingChallenges(codingResponse.data);
      });
    } catch (loadError) {
      if (!silent) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Teacher workspace ma'lumotlarini yuklab bo'lmadi.");
        } else {
          setError("Teacher workspace ma'lumotlarini yuklab bo'lmadi.");
        }
      }
    } finally {
      if (showLoading) {
        setIsLoading(false);
      }
    }
  }

  useEffect(() => {
    void refreshWorkspace({ showLoading: true });
  }, []);

  useEffect(() => {
    const interval = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        void refreshWorkspace({ showLoading: false, silent: true });
      }
    }, 7000);

    return () => window.clearInterval(interval);
  }, []);

  return (
    <TeacherWorkspaceContext.Provider
      value={{
        tests,
        results,
        analytics,
        groups,
        codingChallenges,
        isLoading,
        error,
        refreshWorkspace,
        setError,
      }}
    >
      {children}
    </TeacherWorkspaceContext.Provider>
  );
}

export function useTeacherWorkspace() {
  const context = useContext(TeacherWorkspaceContext);
  if (!context) {
    throw new Error("useTeacherWorkspace must be used within TeacherWorkspaceProvider.");
  }
  return context;
}

