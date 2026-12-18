import { useQuery } from "@tanstack/react-query";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../api/client";
import { useTheme } from "../hooks/useTheme";
import { cx } from "./ui";

const NAV = [
  { to: "/", label: "Vagas", end: true },
  { to: "/manual", label: "Entrada manual" },
  { to: "/coleta", label: "Coleta" },
  { to: "/empresas", label: "Empresas" },
  { to: "/perfil", label: "Meu perfil" },
  { to: "/configuracoes", label: "Configurações" },
];

export function Layout() {
  const { dark, toggle } = useTheme();
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => api.get<{ gemini_key_configured: boolean; gemini_model: string }>("/api/health"),
    refetchInterval: 30000,
  });
  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 flex h-screen w-52 shrink-0 flex-col border-r border-slate-200 bg-white px-3 py-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-6 px-2">
          <div className="text-lg font-bold tracking-tight">job-matcher</div>
          <div className="text-xs text-slate-500">aderência de vagas</div>
        </div>
        <nav className="flex flex-col gap-0.5">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className={({ isActive }) =>
                cx(
                  "rounded-md px-2 py-1.5 text-sm font-medium",
                  isActive
                    ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800",
                )
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto space-y-2 px-2 text-xs text-slate-500">
          {health.isError && <div className="text-rose-600">Backend fora do ar</div>}
          {health.data && (
            <div title="Modelo usado para extração">
              {health.data.gemini_key_configured ? "🟢" : "🔴"} {health.data.gemini_model}
            </div>
          )}
          <button onClick={toggle} className="rounded-md px-2 py-1 ring-1 ring-slate-300 hover:bg-slate-100 dark:ring-slate-700 dark:hover:bg-slate-800">
            {dark ? "☀ Tema claro" : "☾ Tema escuro"}
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-6">
        {health.data && !health.data.gemini_key_configured && (
          <div className="mb-4 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100">
            Chave do Gemini não configurada: coloque <code>GEMINI_API_KEY</code> no arquivo <code>.env</code> na raiz do projeto.
            Sem ela, as vagas ficam pendentes e o perfil não é extraído.
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}
