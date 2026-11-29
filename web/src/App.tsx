import { useEffect, useState } from "react";
import { Overview } from "./Overview";
import { RepoPage } from "./RepoPage";

export type Route =
  | { page: "overview" }
  | { page: "repo"; repo: string; view: View; finding: string | null; module?: string | null };

export type View = "graph" | "3d" | "treemap" | "modules" | "report" | "bonus";
const VIEWS: View[] = ["graph", "3d", "treemap", "modules", "report", "bonus"];

export function parseRoute(hash: string): Route {
  const [path, query = ""] = hash.replace(/^#\/?/, "").split("?");
  const parts = path.split("/").filter(Boolean);
  if (parts[0] === "r" && parts[1]) {
    const params = new URLSearchParams(query);
    return {
      page: "repo",
      repo: parts[1],
      view: VIEWS.includes(parts[2] as View) ? (parts[2] as View) : "graph",
      finding: params.get("f"),
      module: params.get("m"),
    };
  }
  return { page: "overview" };
}

export function href(route: Route): string {
  if (route.page === "overview") return "#/";
  const params = new URLSearchParams();
  if (route.finding) params.set("f", route.finding);
  if (route.module) params.set("m", route.module);
  const query = params.toString();
  return `#/r/${route.repo}/${route.view}${query ? `?${query}` : ""}`;
}

export function navigate(route: Route) {
  window.location.hash = href(route);
}

export function App() {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));

  useEffect(() => {
    const onChange = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  return route.page === "repo" ? <RepoPage route={route} /> : <Overview />;
}
