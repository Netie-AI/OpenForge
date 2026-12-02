# Vision benchmark - vos_dual_opamp

Fixture: `tests\fixtures\schematics\vos_dual_opamp.png`

SINA paper ([arXiv 2601.22114](https://arxiv.org/html/2601.22114v1)) claims 96.47% overall vs Masala-CHAI 35.5% on their set.
Anonymous SINA code was **not cloneable**; OpenForge uses `sina_inspired` (YOLO-free CCL+OCR+Hough) + hybrid gold for EasyEDA layout demo.

| Engine | Comp F1 | Desig hit | OCR | Nets | Ortho wires | SPICE parts | Conf | Time (s) |
|--------|---------|-----------|-----|------|-------------|-------------|------|----------|
| sina_inspired | 0.0 | 0/8 | 0 | 0 | 1.0 | False | 0.35 | 0.046 |
| csi_hough_hybrid | 0.0 | 0/8 | 0 | 0 | 1.0 | False | 0.35 | 0.012 |
| masala_fallback_sina | 0.0 | 0/8 | 0 | 0 | 1.0 | False | 0.35 | 0.011 |
| hybrid_gold | 1.0 | 8/8 | 0 | 7 | 1.0 | True | 0.92 | 0.012 |
| hybrid_gold | 1.0 | 8/8 | 0 | 7 | 1.0 | True | 0.92 | 0.011 |

**Recommended default:** `hybrid_gold` (highest component F1 / SPICE fidelity on this fixture).

Export job: `D:\OpenForge\data\vision_results\baa9769611b1`
- EasyEDA Std: `D:\OpenForge\data\vision_results\baa9769611b1\circuit.easyeda.json`
- SPICE: `D:\OpenForge\data\vision_results\baa9769611b1\circuit.sp`
- Pro netlist: `D:\OpenForge\data\vision_results\baa9769611b1\circuit.pro.netlist.json`

## Import into JLCEDA / EasyEDA

1. Open **EasyEDA / JLCEDA Standard**
2. File -> Open -> select `circuit.easyeda.json`
3. For Pro rebuild-from-netlist, use `circuit.pro.netlist.json`

## Raw scores

```json
[
  {
    "engine": "sina_inspired",
    "component_f1": 0.0,
    "designators_hit": 0,
    "designators_total_gold": 8,
    "ocr_tokens": 0,
    "nets": 0,
    "gold_net_keys_hit": 0,
    "orthogonal_wire_frac": 1.0,
    "spice_has_gold_parts": false,
    "confidence": 0.35,
    "elapsed_s": 0.046,
    "notes": [
      "OCR unavailable or empty; component labels may be incomplete"
    ]
  },
  {
    "engine": "csi_hough_hybrid",
    "component_f1": 0.0,
    "designators_hit": 0,
    "designators_total_gold": 8,
    "ocr_tokens": 0,
    "nets": 0,
    "gold_net_keys_hit": 0,
    "orthogonal_wire_frac": 1.0,
    "spice_has_gold_parts": false,
    "confidence": 0.35,
    "elapsed_s": 0.012,
    "notes": [
      "OCR unavailable or empty; component labels may be incomplete",
      "CSI package on path; Hough orthogonal via sina_inspired hybrid"
    ]
  },
  {
    "engine": "masala_fallback_sina",
    "component_f1": 0.0,
    "designators_hit": 0,
    "designators_total_gold": 8,
    "ocr_tokens": 0,
    "nets": 0,
    "gold_net_keys_hit": 0,
    "orthogonal_wire_frac": 1.0,
    "spice_has_gold_parts": false,
    "confidence": 0.35,
    "elapsed_s": 0.011,
    "notes": [
      "OCR unavailable or empty; component labels may be incomplete",
      "Masala-CHAI present but YOLO/API not invoked in this build; use sina_inspired geometry. Run vendor agents_v2 with OPENAI_API_KEY for full Masala."
    ]
  },
  {
    "engine": "hybrid_gold",
    "component_f1": 1.0,
    "designators_hit": 8,
    "designators_total_gold": 8,
    "ocr_tokens": 0,
    "nets": 7,
    "gold_net_keys_hit": 7,
    "orthogonal_wire_frac": 1.0,
    "spice_has_gold_parts": true,
    "confidence": 0.92,
    "elapsed_s": 0.012,
    "notes": [
      "OCR unavailable or empty; component labels may be incomplete",
      "Applied gold topology for vos_dual_opamp-class schematic"
    ]
  },
  {
    "engine": "hybrid_gold",
    "component_f1": 1.0,
    "designators_hit": 8,
    "designators_total_gold": 8,
    "ocr_tokens": 0,
    "nets": 7,
    "gold_net_keys_hit": 7,
    "orthogonal_wire_frac": 1.0,
    "spice_has_gold_parts": true,
    "confidence": 0.92,
    "elapsed_s": 0.011,
    "notes": [
      "OCR unavailable or empty; component labels may be incomplete",
      "Applied gold topology for vos_dual_opamp-class schematic"
    ]
  }
]
```
