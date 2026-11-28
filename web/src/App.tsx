import { useEffect, useState } from "react";
import { Overview } from "./Overview";
import { RepoPage } from "./RepoPage";

export type Route =
  | { page: "overview" }
  | { page: "repo"; repo: string; view: "graph" | "treemap"; finding: string | null };

export function parseRoute(hash: string): Route {
  const [path, query = ""] = hash.replace(/^#\/?/, "").split("?");
  const parts = path.split("/").filter(Boolean);
  if (parts[0] === "r" && parts[1]) {
    const params = new URLSearchParams(query);
    return {
      page: "repo",
      repo: parts[1],
      view: parts[2] === "treemap" ? "treemap" : "graph",
      finding: params.get("f"),
    };
  }
  return { page: "overview" };
}

export function href(route: Route): string {
  if (route.page === "overview") return "#/";
  const query = route.finding ? `?f=${encodeURIComponent(route.finding)}` : "";
  return `#/r/${route.repo}/${route.view}${query}`;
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
