import { useCallback, useState } from "react";

export default function App() {
  const [file, setFile] = useState(null);
  const [origUrl, setOrigUrl] = useState("");
  const [engine, setEngine] = useState("auto");
  const [status, setStatus] = useState("");
  const [meta, setMeta] = useState(null);
  const [spice, setSpice] = useState("");
  const [easyeda, setEasyeda] = useState("");
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);

  const onFile = useCallback((f) => {
    if (!f) return;
    setFile(f);
    setOrigUrl(URL.createObjectURL(f));
    setStatus(f.name);
    setMeta(null);
  }, []);

  const run = async () => {
    if (!file) return;
    setBusy(true);
    setStatus("Analyzing…");
    const fd = new FormData();
    fd.append("file", file);
    fd.append("engine", engine);
    try {
      const res = await fetch("/api/vision/analyze", { method: "POST", body: fd });
      const m = await res.json();
      if (!res.ok) throw new Error(m.error || res.statusText);
      setMeta(m);
      setStatus(
        `Done · engine=${m.engine} · conf=${(m.confidence || 0).toFixed(2)} · ${
          m.elapsed_s?.toFixed?.(2) || "?"
        }s`
      );
      const spiceTxt = await (await fetch(`/api/vision/result/${m.id}/download/spice`)).text();
      const easyTxt = await (await fetch(`/api/vision/result/${m.id}/download/easyeda`)).text();
      setSpice(spiceTxt);
      setEasyeda(easyTxt.slice(0, 4000) + (easyTxt.length > 4000 ? "\n…" : ""));
    } catch (e) {
      setStatus(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="wrap">
      <p className="nav">
        <a href="/vision">Vision workspace</a>
        <a href="/">Design UI</a>
      </p>
      <h1 className="brand">OpenForge</h1>
      <p className="lede">
        Drop a schematic image. Extract orthogonal wires, OCR labels, SPICE, and EasyEDA /
        JLCEDA Standard JSON for download.
      </p>

      <div
        className={`drop${drag ? " drag" : ""}`}
        onClick={() => document.getElementById("file").click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          onFile(e.dataTransfer.files[0]);
        }}
      >
        <strong>Drag schematic here</strong>
        <span>or click to choose PNG / JPG / WEBP</span>
        <input
          id="file"
          type="file"
          accept="image/*"
          hidden
          onChange={(e) => onFile(e.target.files[0])}
        />
      </div>

      <div className="row">
        <label>
          Engine{" "}
          <select value={engine} onChange={(e) => setEngine(e.target.value)}>
            <option value="auto">auto (hybrid)</option>
            <option value="hybrid">hybrid + gold</option>
            <option value="sina">sina_inspired</option>
            <option value="csi">csi / Hough</option>
            <option value="masala">masala</option>
            <option value="claude">claude</option>
          </select>
        </label>
        <button className="primary" disabled={!file || busy} onClick={run}>
          Convert to netlist
        </button>
      </div>
      <div className="status">{status}</div>

      <div className="grid">
        <div className="panel">
          <h2>Original</h2>
          {origUrl ? <img className="preview" src={origUrl} alt="original" /> : null}
        </div>
        <div className="panel">
          <h2>OCR / wire debug</h2>
          {meta ? (
            <img
              className="preview"
              src={`/api/vision/result/${meta.id}/download/debug?t=${Date.now()}`}
              alt="debug"
            />
          ) : null}
        </div>
      </div>

      {meta ? (
        <div className="dl">
          {[
            ["easyeda", "Download EasyEDA JSON"],
            ["spice", "Download SPICE"],
            ["pro", "Download Pro netlist"],
            ["debug", "Download debug PNG"],
          ].map(([fmt, label]) => (
            <a key={fmt} href={`/api/vision/result/${meta.id}/download/${fmt}`} download>
              {label}
            </a>
          ))}
        </div>
      ) : null}

      <div className="grid">
        <div className="panel">
          <h2>SPICE</h2>
          <pre>{spice}</pre>
        </div>
        <div className="panel">
          <h2>EasyEDA JSON</h2>
          <pre>{easyeda}</pre>
        </div>
      </div>

      <p className="hint">
        Import into EasyEDA / JLCEDA Standard: File → Open → circuit.easyeda.json. Formerly
        OpenAnalog.
      </p>
    </div>
  );
}
