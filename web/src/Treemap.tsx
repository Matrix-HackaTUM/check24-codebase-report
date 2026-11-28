import * as echarts from "echarts/core";
import { TreemapChart } from "echarts/charts";
import { TooltipComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useMemo, useRef } from "react";
import { FullscreenButton, useFullscreen } from "./Fullscreen";
import { Finding, RepoData } from "./data";
import { CYCLE, INK, heat } from "./heat";

echarts.use([TreemapChart, TooltipComponent, CanvasRenderer]);

type Props = { data: RepoData; finding: Finding | null };

export function Treemap({ data, finding }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const screen = useFullscreen<HTMLDivElement>();

  const option = useMemo(() => {
    const marked = new Set(finding?.level === "class" ? finding.nodes : []);
    const markedModules = new Set(finding?.level === "module" ? finding.nodes : []);
    const series = data.treemap.map((m) => ({
      name: m.module,
      value: m.loc,
      itemStyle: { color: heat(m.hotspot), borderColor: markedModules.has(m.module) ? CYCLE : "#F3F5F4", borderWidth: markedModules.has(m.module) ? 4 : 2 },
      children: m.children.map((c) => ({
        name: c.label,
        value: Math.max(c.loc, 1),
        file: c.file,
        churn: c.churn,
        itemStyle: {
          color: heat(c.hotspot),
          borderColor: marked.has(c.file) ? CYCLE : "#F3F5F4",
          borderWidth: marked.has(c.file) ? 3 : 1,
        },
      })),
    }));
    return {
      tooltip: {
        formatter: (info: { name: string; value: number; data: { file?: string; churn?: number } }) => {
          const d = info.data;
          const loc = `${info.value.toLocaleString("en")} lines`;
          return d.file ? `<strong>${info.name}</strong><br/>${d.file}<br/>${loc}, ${d.churn} commits last year` : `<strong>${info.name}</strong><br/>${loc}`;
        },
      },
      series: [
        {
          type: "treemap",
          data: series,
          roam: false,
          leafDepth: 1,
          nodeClick: "zoomToNode",
          width: "100%",
          height: "92%",
          top: 0,
          breadcrumb: { show: true, bottom: 4, itemStyle: { color: "#FFFFFF", borderColor: "#D3DAD7", textStyle: { color: INK } } },
          label: { show: true, color: INK, fontFamily: "Atkinson Hyperlegible Next, system-ui", fontSize: 12 },
          upperLabel: { show: true, height: 22, color: INK, fontFamily: "Atkinson Hyperlegible Next, system-ui", backgroundColor: "#E1E7E4" },
          levels: [
            { itemStyle: { gapWidth: 3, color: "#E6EAE8" } },
            { itemStyle: { gapWidth: 1 } },
          ],
        },
      ],
    };
  }, [data, finding]);

  useEffect(() => {
    if (!el.current) return;
    const chart = echarts.init(el.current);
    chart.setOption(option as echarts.EChartsCoreOption);
    chart.on("dblclick", (p) => {
      const file = (p.data as { file?: string } | undefined)?.file;
      const node = file ? data.graph.nodes.find((n) => n.id === file) : null;
      if (node && data.meta.permalink_base) {
        window.open(`${data.meta.permalink_base}${node.id}#L${node.start_line}-L${node.end_line}`, "_blank", "noreferrer");
      }
    });
    const sized = new ResizeObserver(() => chart.resize());
    sized.observe(el.current);
    return () => {
      sized.disconnect();
      chart.dispose();
    };
  }, [option, data]);

  return (
    <div className="treemap" ref={screen.ref}>
      <div className="treemap-bar">
        <p className="graph-hint muted">
          Area is lines of code, color is changes in the last year × size. Click a module to zoom in, double-click a
          file to open it on GitHub.
        </p>
        <FullscreenButton on={screen.on} toggle={screen.toggle} />
      </div>
      <div ref={el} className="treemap-chart" />
    </div>
  );
}
