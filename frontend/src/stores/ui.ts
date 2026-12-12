import { create } from "zustand";

export type Theme = "dark" | "light";
export type ScopeMode = "all" | "selected";

interface UiState {
  theme: Theme;
  sidebarOpen: boolean;
  scopeMode: ScopeMode;
  selectedDocumentIds: string[];
  setTheme: (theme: Theme) => void;
  toggleTheme: () => void;
  setSidebarOpen: (open: boolean) => void;
  setScopeMode: (mode: ScopeMode) => void;
  toggleDocument: (id: string) => void;
}

function initialTheme(): Theme {
  try {
    return localStorage.getItem("researchhub-theme") === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

export const useUiStore = create<UiState>((set, get) => ({
  theme: initialTheme(),
  sidebarOpen: false,
  scopeMode: "all",
  selectedDocumentIds: [],
  setTheme: (theme) => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    localStorage.setItem("researchhub-theme", theme);
    set({ theme });
  },
  toggleTheme: () => get().setTheme(get().theme === "dark" ? "light" : "dark"),
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
  setScopeMode: (scopeMode) => set({ scopeMode }),
  toggleDocument: (id) =>
    set((state) => ({
      selectedDocumentIds: state.selectedDocumentIds.includes(id)
        ? state.selectedDocumentIds.filter((item) => item !== id)
        : [...state.selectedDocumentIds, id],
    })),
}));
