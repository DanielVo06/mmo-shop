import { useEffect, useState } from "react";
import { request } from "../api";

const AGENT_NAMES = {
  product_agent: "Product & Stock Intelligence",
  user_scanner_agent: "User Risk & Anomaly Scanner",
  assistant_agent: "Smart Shopping Assistant",
};

export default function AgentConsole() {
  const [status, setStatus] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [logs, setLogs] = useState([]);
  const [message, setMessage] = useState("");

  const load = async () => {
    try {
      const s = await request("/admin/agents/status");
      setStatus(s);
      setAlerts(s.alerts || []);
      setLogs(s.logs || []);
    } catch (e) { setMessage(e.message); }
  };
  useEffect(() => { load(); }, []);

  async function runAgent(name) {
    setMessage("");
    try { await request(`/admin/agents/${name}/run`, { method: "POST" }); await load(); }
    catch (e) { setMessage(e.message); }
  }

  async function toggle(name, agent) {
    try {
      await request(`/admin/agents/${name}/toggle`, {
        method: "POST",
        body: { enabled: !agent.enabled },
      });
      await load();
    } catch (e) { setMessage(e.message); }
  }

  return (
    <div className="space-y-4">
      {message && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{message}</p>}
      <section className="rounded-[24px] border border-slate-100 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-950">AI Agent Radar</h2>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {status?.agents.map((agent) => (
            <article key={agent.name} className="rounded-2xl border border-slate-200 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="font-bold">{AGENT_NAMES[agent.name] ?? agent.name}</h3>
                  <p className={`mt-1 text-xs font-bold ${agent.enabled ? "text-emerald-700" : "text-slate-400"}`}>{agent.enabled ? "ĐANG BẬT" : "ĐÃ TẮT"} · Chỉ đề xuất</p>
                </div>
                <button className="rounded-lg border px-3 py-1.5 text-xs font-semibold" onClick={() => toggle(agent.name, agent)}>{agent.enabled ? "Tạm dừng" : "Bật"}</button>
              </div>
              <p className="mt-3 text-xs text-slate-500">Lần chạy: {agent.last_run ? `${agent.last_run.status} · ${agent.last_run.scanned_count} bản ghi` : "Chưa chạy"}</p>
              <button className="mt-3 rounded-xl bg-slate-950 px-3 py-2 text-xs font-bold text-white" onClick={() => runAgent(agent.name)}>Chạy ngay</button>
            </article>
          ))}
        </div>
      </section>

      <section className="rounded-[24px] border border-slate-100 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold">Nhật ký chạy gần đây</h2>
        <div className="mt-3 divide-y divide-slate-100">
          {logs.slice(0, 15).map((log) => (
            <div key={log.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
              <div><b>{AGENT_NAMES[log.agent_name] ?? log.agent_name}</b><p className="mt-1 text-xs text-slate-500">{log.summary}</p></div>
              <div className="text-right"><span className={`font-bold ${log.status === "failed" ? "text-red-600" : "text-emerald-700"}`}>{log.status}</span><p className="numeric mt-1 text-xs text-slate-400">{log.scanned_count} bản ghi</p></div>
            </div>
          ))}
          {!logs.length && <p className="py-3 text-sm text-slate-500">Chưa có log. Bấm “Chạy quét ngay”.</p>}
        </div>
      </section>

      <section className="rounded-[24px] border border-slate-100 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold">Cảnh báo AI & tối ưu sản phẩm</h2>
          <p className="text-xs text-slate-500">{status?.ai_enabled ? `Chu kỳ ${status.scan_interval_seconds}s` : "Automation đang tắt"} · {status?.llm_configured ? "LLM đã cấu hình" : "Rule-based fallback"}</p>
        </div>
        <div className="mt-3 space-y-2">
          {alerts.filter((a) => a.agent_name === "product_agent").map((alert) => (
            <article key={alert.id} className="rounded-xl bg-slate-50 p-3">
              <div className="flex items-center justify-between gap-3">
                <p className="font-semibold">{alert.title}</p>
                <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${alert.severity === "high" ? "bg-red-100 text-red-700" : alert.severity === "medium" ? "bg-amber-100 text-amber-700" : "bg-sky-100 text-sky-700"}`}>{alert.severity}</span>
              </div>
              <p className="mt-1 text-sm text-slate-600">{alert.message}</p>
            </article>
          ))}
          {!alerts.some((a) => a.agent_name === "product_agent") && <p className="text-sm text-slate-500">Chưa có cảnh báo tồn kho hoặc tối ưu mô tả.</p>}
        </div>
      </section>

      <section className="rounded-[24px] border border-slate-100 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold">Risk Radar & giao dịch bất thường</h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead><tr><th className="p-2">Người dùng</th><th className="p-2">Điểm rủi ro</th><th className="p-2">Lý do</th><th className="p-2">Trạng thái</th></tr></thead>
            <tbody>{alerts.filter((a) => a.agent_name === "user_scanner_agent").map((item) => (
              <tr key={item.id} className="border-t">
                <td className="tech-value p-2">#{item.subject_id}</td>
                <td className="numeric p-2 font-bold text-red-600">{item.payload?.risk_score ?? "-"}</td>
                <td className="p-2 text-slate-600">{item.message}</td>
                <td className="p-2">{item.status}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
